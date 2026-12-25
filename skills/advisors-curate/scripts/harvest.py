#!/usr/bin/env python3
"""Harvest an advisor's top YouTube talks into source notes via the Gemini API.

Subcommands:
  search  NAME [--limit N] [--out meta.json]   find candidate videos, write metadata
  synth   META.json --out DIR [--model M] [--concurrency N]   Gemini synthesis per video
  notes   ADVISOR-SLUG META.json DIR            write <KB>/People/<Slug>/sources/*.md + profile frontmatter
  run     NAME [--limit N]                      search + synth + notes
  prompt  URL [--start S --end E] [--who NAME]  print the synthesis prompt (Chrome route)
  paste   DIR VIDEO_ID [--part N]               save the clipboard as DIR/<id>.md, refusing
                                                stale or mismatched content (Chrome route)

Needs GEMINI_API_KEY. No third-party packages. <KB> is --repo, default
$ADVISORS_HOME, then ~/.config/advisors/home.
"""
import argparse, concurrent.futures, datetime, json, os, re, sys, time, urllib.request, urllib.error

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130 Safari/537.36"
YT_CTX = {"context": {"client": {"clientName": "WEB", "clientVersion": "2.20241001.00.00", "hl": "en", "gl": "US"}}}
OVER_20_MIN = "EgIYAg%3D%3D"
EXCLUDE_TITLE = re.compile(r"\b(reaction|reacts?|review|summary|summar|top \d+|lessons? from|explained by|audiobook|animated)\b", re.I)
TODAY = datetime.date.today().isoformat()


def kb_home():
    """Knowledge base root: $ADVISORS_HOME, else ~/.config/advisors/home, else cwd."""
    if os.environ.get("ADVISORS_HOME"):
        return os.environ["ADVISORS_HOME"]
    cfg = os.path.expanduser("~/.config/advisors/home")
    return open(cfg).read().strip() if os.path.exists(cfg) else "."


KB_HOME = kb_home()


def _post_json(url, body, timeout=60):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "User-Agent": UA})
    return json.load(urllib.request.urlopen(req, timeout=timeout))


def _walk(o, key, out):
    if isinstance(o, dict):
        if key in o:
            out.append(o[key])
        for v in o.values():
            _walk(v, key, out)
    elif isinstance(o, list):
        for v in o:
            _walk(v, key, out)
    return out


def _runs(x):
    return "".join(r.get("text", "") for r in x.get("runs", [])) if isinstance(x, dict) else ""


def yt_search(query, params=OVER_20_MIN):
    body = dict(YT_CTX, query=query)
    if params:
        body["params"] = params
    d = _post_json("https://www.youtube.com/youtubei/v1/search?prettyPrint=false", body)
    vids = _walk(d, "videoRenderer", [])
    out = []
    for v in vids:
        out.append({
            "id": v["videoId"],
            "title": _runs(v.get("title", {})),
            "channel": _runs(v.get("ownerText", {})),
            "length": v.get("lengthText", {}).get("simpleText", ""),
            "views": v.get("viewCountText", {}).get("simpleText", ""),
        })
    return out


def yt_player(video_id):
    d = _post_json("https://www.youtube.com/youtubei/v1/player?prettyPrint=false", dict(YT_CTX, videoId=video_id))
    vd = d.get("videoDetails", {})
    mf = d.get("microformat", {}).get("playerMicroformatRenderer", {})
    return {
        "id": video_id,
        "title": vd.get("title", ""),
        "channel": vd.get("author", ""),
        "secs": int(vd.get("lengthSeconds", 0) or 0),
        "published": (mf.get("publishDate") or mf.get("uploadDate") or "")[:10],
    }


def slugify(title, n=6):
    words = re.sub(r"[^a-z0-9 ]", " ", title.lower()).split()
    stop = {"the", "a", "an", "and", "or", "of", "to", "with", "on", "in", "for", "how", "why", "what", "is", "your", "you"}
    words = [w for w in words if w not in stop] or words
    return "-".join(words[:n])


def _norm(t):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", t.lower()).split())


def full_name(name):
    """'L. David Marquet' -> 'david marquet' (initials dropped)."""
    return " ".join(w for w in _norm(name).split() if len(w) > 1)


def known_ids(slug, repo):
    folder = os.path.join(repo or "", "People", slug, "sources")
    ids = set()
    if os.path.isdir(folder):
        for f in os.listdir(folder):
            m = re.search(r"^youtube_id: (\S+)", open(os.path.join(folder, f)).read(), re.M)
            if m:
                ids.add(m.group(1))
    return ids


def excluded_ids(slug, repo):
    path = os.path.join(repo or "", "harvest-exclude.yaml")
    if not os.path.exists(path):
        return set()
    ids, cur = set(), None
    for line in open(path):  # tiny YAML subset: "Slug:" then "  - id  # why"
        if re.match(r"^[A-Za-z0-9-]+:\s*$", line):
            cur = line.strip()[:-1]
        elif cur == slug and line.strip().startswith("- "):
            ids.add(line.strip()[2:].split("#")[0].strip().strip("'\""))
    return ids


def is_reupload(m, kept):
    import difflib
    t = _norm(m["title"])
    for k in kept:
        sim = difflib.SequenceMatcher(None, t, _norm(k["title"])).ratio()
        close = k["secs"] and abs(m["secs"] - k["secs"]) <= max(30, 0.02 * k["secs"])
        if sim > 0.85 or (close and sim > 0.5):
            return k["id"]
    return None


def search(name, limit=10, min_secs=15 * 60, repo=None, loose=False):
    slug = re.sub(r"[^A-Za-z0-9]+", "-", name).strip("-")
    skip_ids = known_ids(slug, repo) | excluded_ids(slug, repo)
    fname = full_name(name)
    seen, ordered = set(), []
    for q in (f"{name} interview", f"{name} talk", f"{name} keynote", f"{name} podcast"):
        try:
            for v in yt_search(q):
                if v["id"] in seen:
                    continue
                seen.add(v["id"])
                ordered.append(v)
        except Exception as e:  # noqa: BLE001
            print(f"  search '{q}' failed: {e}", file=sys.stderr)
    # Rank: prefer videos whose title names the advisor, then by first appearance.
    surname = name.split()[-1].lower()
    ordered.sort(key=lambda v: (surname not in v["title"].lower() and surname not in v["channel"].lower(),))
    picked, skipped = [], []
    for v in ordered:
        if len(picked) >= limit:
            break
        if EXCLUDE_TITLE.search(v["title"]):
            skipped.append((v, "title looks like commentary about the advisor"))
            continue
        if v["id"] in skip_ids:
            skipped.append((v, "already harvested or in harvest-exclude.yaml"))
            continue
        named = fname in _norm(v["title"]) or fname in _norm(v["channel"])
        if not named and not (loose and (surname in v["title"].lower() or surname in v["channel"].lower())):
            skipped.append((v, "advisor's full name not in title or channel" + ("" if loose else " (try --loose)")))
            continue
        try:
            m = yt_player(v["id"])
        except Exception as e:  # noqa: BLE001
            skipped.append((v, f"player lookup failed: {e}"))
            continue
        if m["secs"] < min_secs:
            skipped.append((v, f"too short ({m['secs']//60}m)"))
            continue
        dup = is_reupload(m, picked)
        if dup:
            skipped.append((v, f"looks like a reupload of {dup}"))
            continue
        m["slug"] = slugify(m["title"])
        m["speakers"] = [name] + ([m["channel"]] if name.lower() not in m["channel"].lower() else [])
        m["views"] = v["views"]
        picked.append(m)
    return picked, skipped


PROMPT = (
    "Watch this YouTube video and produce a full structured synthesis, not a summary. "
    "Include, in this order, with markdown headings: (1) Who is speaking. If it is an interview, panel, or coaching "
    "session, name the host, guests, or client and make clear throughout who said what; never attribute a host's or "
    "client's opinion to {who}. (2) A section-by-section walkthrough of the argument as it unfolds, with approximate "
    "timestamps. (3) Every distinct claim, principle, model, or rule of thumb {who} states, each as its own bullet, with "
    "a timestamp. (4) Direct quotes worth keeping, verbatim, with timestamps. (5) Stories, examples, and case studies "
    "used, and what each was illustrating. (6) Anything that refines, qualifies, or contradicts the speaker's published "
    "work or well-known positions. No word limit. Do not compress.{segment} "
    "Finish with one final line, exactly 'ATTRIBUTION: clear' if every claim above is reliably attributed to the "
    "right speaker, or 'ATTRIBUTION: uncertain' if you could not reliably tell the speakers apart."
)
SEGMENT_SECS = 60 * 60  # videos longer than ~2h are synthesised in hour-long segments


def _hms(s):
    return f"{s//3600}:{(s%3600)//60:02d}:{s%60:02d}"


MEDIA_RES = os.environ.get("HARVEST_MEDIA_RES", "default")  # default | low


def gemini(model, who, url, start=None, end=None, retries=4):
    key = os.environ["GEMINI_API_KEY"]
    seg = ""
    fd = {"file_uri": url}
    if start is not None:
        seg = f" Cover ONLY the portion from {_hms(start)} to {_hms(end)}; timestamps must be absolute to the full video."
        fd = {"file_data": fd, "video_metadata": {"start_offset": f"{start}s", "end_offset": f"{end}s"}}
    else:
        fd = {"file_data": fd}
    body = {"contents": [{"parts": [fd, {"text": PROMPT.format(who=who, segment=seg)}]}],
            "generationConfig": {"temperature": 0.3}}
    if MEDIA_RES == "low":
        body["generationConfig"]["mediaResolution"] = "MEDIA_RESOLUTION_LOW"
    for attempt in range(retries):
        try:
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            r = json.load(urllib.request.urlopen(req, timeout=900))
            parts = r.get("candidates", [{}])[0].get("content", {}).get("parts", [])
            txt = "".join(p.get("text", "") for p in parts)
            if not txt.strip():
                raise RuntimeError(f"empty response: {json.dumps(r)[:300]}")
            return txt, r.get("usageMetadata", {})
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if e.code in (402, 401, 403):
                raise RuntimeError(f"HTTP {e.code}: {msg}") from None
            if attempt == retries - 1:
                raise RuntimeError(f"HTTP {e.code}: {msg}") from None
            time.sleep(15 * (attempt + 1))
        except Exception:  # noqa: BLE001
            if attempt == retries - 1:
                raise
            time.sleep(10 * (attempt + 1))


def synth_one(model, who, m, out_dir):
    url = f"https://www.youtube.com/watch?v={m['id']}"
    path = os.path.join(out_dir, f"{m['id']}.md")
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return m["id"], "cached", os.path.getsize(path)
    t0 = time.time()
    if m["secs"] > 2 * SEGMENT_SECS:
        chunks = []
        for s in range(0, m["secs"], SEGMENT_SECS):
            e = min(s + SEGMENT_SECS, m["secs"])
            txt, _ = gemini(model, who, url, s, e)
            chunks.append(f"\n\n---\n\n## Segment {_hms(s)} to {_hms(e)}\n\n{txt}")
        txt = f"*Synthesised in {len(chunks)} hour-long segments because the video runs {_hms(m['secs'])}.*" + "".join(chunks)
    else:
        txt, _ = gemini(model, who, url)
    with open(path, "w") as f:
        f.write(txt)
    return m["id"], f"{int(time.time()-t0)}s", len(txt)


def synth(meta, who, out_dir, model, concurrency):
    os.makedirs(out_dir, exist_ok=True)
    results = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
        futs = {ex.submit(synth_one, model, who, m, out_dir): m for m in meta}
        for fut in concurrent.futures.as_completed(futs):
            m = futs[fut]
            try:
                vid, how, n = fut.result()
                results[vid] = ("ok", n)
                print(f"  ok   {vid} {how} {n} chars  {m['title'][:60]}")
            except Exception as e:  # noqa: BLE001
                results[m["id"]] = ("failed", str(e))
                print(f"  FAIL {vid if False else m['id']} {e}  {m['title'][:60]}")
                if "HTTP 402" in str(e) or "HTTP 401" in str(e) or "HTTP 403" in str(e):
                    print("  billing/auth error — stopping", file=sys.stderr)
                    for f in futs:
                        f.cancel()
                    break
    return results


def q(s):
    return "'" + str(s).replace("'", "''") + "'"


def dur(s):
    h, m = divmod(s // 60, 60)
    return f"{h}h{m:02d}m" if h else f"{m}m"


def read_raw(raw_dir, vid):
    """<id>.md, or <id>.part1.md, <id>.part2.md ... merged as segments (Chrome route)."""
    whole = os.path.join(raw_dir, f"{vid}.md")
    if os.path.exists(whole):
        return open(whole).read().strip()
    parts = sorted((int(m.group(1)), f) for f in os.listdir(raw_dir)
                   if (m := re.fullmatch(re.escape(vid) + r"\.part(\d+)\.md", f)))
    if not parts:
        return None
    chunks = [f"\n\n---\n\n## Segment {n}\n\n" + open(os.path.join(raw_dir, f)).read().strip() for n, f in parts]
    return f"*Synthesised in {len(parts)} segments.*" + "".join(chunks)


def attribution(body):
    """Strip every 'ATTRIBUTION: x' line; uncertain if any segment said so."""
    found = re.findall(r"^\W*ATTRIBUTION:\s*(clear|uncertain)\W*$", body, re.M | re.I)
    body = re.sub(r"^\W*ATTRIBUTION:\s*(clear|uncertain)\W*$\n?", "", body, flags=re.M | re.I).strip()
    label = "uncertain" if any(f.lower() == "uncertain" for f in found) else ("clear" if found else None)
    return body, label


def add_sources(prof, entries):
    """Append source entries at the end of the frontmatter `sources:` list."""
    if not entries:
        return prof
    block = "".join(entries)
    if "sources: []\n" in prof:
        return prof.replace("sources: []\n", "sources:\n" + block, 1)
    end = prof.index("\n---", 4)
    i = prof.rfind("    date_added:", 0, end)
    j = prof.index("\n", i) + 1
    return prof[:j] + block + prof[j:]


def notes(advisor_slug, meta, raw_dir, repo=".", failed=()):
    src_dir = os.path.join(repo, "People", advisor_slug, "sources")
    os.makedirs(src_dir, exist_ok=True)
    profile = os.path.join(repo, "People", f"{advisor_slug}.md")
    prof = open(profile).read()
    existing_urls = set(re.findall(r"url: '([^']+)'", prof))
    entries, written = [], []
    for m in meta:
        url = f"https://www.youtube.com/watch?v={m['id']}"
        if m["id"] in failed:
            body, attr, synthesis = "", None, "failed"
        else:
            body = read_raw(raw_dir, m["id"])
            if body is None:
                continue
            body, attr = attribution(body)
            thin = len(body) < 4000 or "Segment" not in body and m["secs"] > 2 * SEGMENT_SECS and len(body) < 8000
            synthesis = "gemini-partial" if thin else "gemini"
        note = f"""---
type: video
title: {q(m['title'])}
url: {q(url)}
youtube_id: {m['id']}
channel: {q(m['channel'])}
speakers: [{', '.join(q(s) for s in m['speakers'])}]
published: {m['published']}
duration: {dur(m['secs'])}
retrieved: {TODAY}
synthesis: {synthesis}
{f"attribution: {attr}" + chr(10) if attr else ""}transcript: unknown
feeds_principles: []
tags: [advisor-source]
---
""" + ("" if synthesis == "failed" else f"""
# {m['title']}

{body}
""")
        path = os.path.join(src_dir, f"{m['published']}-{m['slug']}.md")
        if os.path.exists(path):  # re-harvest: keep which principles this note already feeds
            old = re.search(r"^feeds_principles: (\[.*\])$", open(path).read(), re.M)
            if old:
                note = note.replace("feeds_principles: []", f"feeds_principles: {old.group(1)}", 1)
        open(path, "w").write(note)
        written.append(path)
        if url not in existing_urls:
            entries.append(f"  - type: video\n    title: {q(m['title'])}\n    url: {q(url)}\n    date_added: {TODAY}\n")
    prof = add_sources(prof, entries)
    prof = re.sub(r"last_updated: \d{4}-\d{2}-\d{2}", f"last_updated: {TODAY}", prof, count=1)
    open(profile, "w").write(prof)
    return written


def paste(raw_dir, vid, part=None):
    """Save the clipboard as a raw synthesis, refusing stale or mismatched content."""
    import hashlib, subprocess
    os.makedirs(raw_dir, exist_ok=True)
    text = subprocess.run(["pbpaste"], capture_output=True, text=True).stdout
    digest = hashlib.sha1(text.encode()).hexdigest()
    state = os.path.join(raw_dir, ".last-paste")
    if os.path.exists(state) and open(state).read() == digest:
        print("STALE: clipboard unchanged since the last paste; click Copy again"); return 1
    if len(text) < 1500:
        print(f"SHORT: clipboard holds {len(text)} chars, not a synthesis: {text[:120]!r}"); return 1
    name = f"{vid}.part{part}.md" if part else f"{vid}.md"
    open(os.path.join(raw_dir, name), "w").write(text)
    open(state, "w").write(digest)
    _, attr = attribution(text)
    flags = [] if vid in text else ["video id not in text: check it is the right chat"]
    if re.search(r"partial|truncat|incomplete|unable to|cannot (watch|access)", text[:1500], re.I):
        flags.append("synthesis mentions partial access near the top")
    if re.search(r"different (person|speaker|individual)|not the (same|tech|author|well-known)|another person (named|called)", text, re.I):
        flags.append("synthesis doubts the speaker is the advisor: check, and add to harvest-exclude.yaml if not")
    print(f"saved {name}: {len(text)} chars, attribution {attr or 'missing'}" + "".join(f"; FLAG {f}" for f in flags))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("search"); s.add_argument("name"); s.add_argument("--limit", type=int, default=10); s.add_argument("--out")
    s.add_argument("--repo", default=KB_HOME); s.add_argument("--loose", action="store_true", help="accept surname-only matches")
    pr = sub.add_parser("prompt"); pr.add_argument("url"); pr.add_argument("--who", default="the speaker")
    pr.add_argument("--start", type=int); pr.add_argument("--end", type=int)
    pa = sub.add_parser("paste"); pa.add_argument("dir"); pa.add_argument("video_id"); pa.add_argument("--part", type=int)
    y = sub.add_parser("synth"); y.add_argument("meta"); y.add_argument("--who", required=True); y.add_argument("--out", required=True)
    y.add_argument("--model", default="gemini-2.5-pro"); y.add_argument("--concurrency", type=int, default=5)
    n = sub.add_parser("notes"); n.add_argument("slug"); n.add_argument("meta"); n.add_argument("raw_dir"); n.add_argument("--repo", default=KB_HOME)
    n.add_argument("--failed", default="", help="comma-separated video ids to write as synthesis: failed")
    r = sub.add_parser("run"); r.add_argument("name"); r.add_argument("--limit", type=int, default=10)
    r.add_argument("--model", default="gemini-2.5-pro"); r.add_argument("--concurrency", type=int, default=5)
    r.add_argument("--work", default="/tmp/harvest"); r.add_argument("--repo", default=KB_HOME)
    a = ap.parse_args()

    if a.cmd == "search":
        picked, skipped = search(a.name, a.limit, repo=a.repo, loose=a.loose)
        for m in picked:
            print(f"KEEP {m['id']} {dur(m['secs']):>7} {m['published']} {m['views']:>12} | {m['channel'][:28]:28} | {m['title'][:70]}")
        for v, why in skipped[:15]:
            print(f"skip {v['id']} {v['length']:>7} | {v['channel'][:28]:28} | {v['title'][:50]} — {why}")
        if a.out:
            json.dump(picked, open(a.out, "w"), indent=1)
    elif a.cmd == "synth":
        meta = json.load(open(a.meta))
        synth(meta, a.who, a.out, a.model, a.concurrency)
    elif a.cmd == "notes":
        meta = json.load(open(a.meta))
        for p in notes(a.slug, meta, a.raw_dir, a.repo, failed=set(filter(None, a.failed.split(",")))):
            print(p)
    elif a.cmd == "prompt":
        seg = ""
        if a.start is not None and a.end is not None:
            seg = f" Cover ONLY the portion from {_hms(a.start)} to {_hms(a.end)}; timestamps must be absolute to the full video."
        print(f"Video: {a.url} . " + PROMPT.format(who=a.who, segment=seg))
    elif a.cmd == "paste":
        sys.exit(paste(a.dir, a.video_id, a.part))
    elif a.cmd == "run":
        slug = a.name.replace(" ", "-").replace(".", "")
        work = os.path.join(a.work, slug); os.makedirs(work, exist_ok=True)
        meta_path = os.path.join(work, "meta.json")
        if os.path.exists(meta_path):
            meta = json.load(open(meta_path))
        else:
            meta, skipped = search(a.name, a.limit, repo=a.repo)
            json.dump(meta, open(meta_path, "w"), indent=1)
        print(f"{a.name}: {len(meta)} videos")
        if not meta:
            print(f"no videos found for {a.name}"); return
        res = synth(meta, a.name, os.path.join(work, "raw"), a.model, a.concurrency)
        if any(v[0] == "failed" and "HTTP 40" in v[1] for v in res.values()):
            sys.exit(2)
        for p in notes(slug, meta, os.path.join(work, "raw"), a.repo):
            print("wrote", p)


if __name__ == "__main__":
    main()
