# Harvest

Finds an advisor's top YouTube talks, has Gemini synthesise each in full,
and writes one source note per video to
`$KB/People/<Name>/sources/` in the format CONVENTIONS.md specifies. It
also appends each video to the profile's `sources:` and bumps
`last_updated`. It never edits principles. Don't substitute web search
for Gemini on either route.

## Setup

The profile `People/<Name>.md` must exist (else `add` first). `search`
skips videos that already have a note and any listed in
`$KB/harvest-exclude.yaml`.

## API route (default)

`scripts/harvest.py` beside this skill does search, synthesis, and notes
with no browser. Needs `GEMINI_API_KEY` with billing credit; the KB path
comes from `$ADVISORS_HOME` or `~/.config/advisors/home`.

```
python3 -I <skill-dir>/scripts/harvest.py run "Chris Voss" [--limit N]
```

To let the user veto candidates before spending credit:
`search NAME --out meta.json`, then `synth meta.json --who NAME --out
raw/`, then `notes <Slug> meta.json raw/`. Videos over two hours are
synthesised in hour-long segments. Review `search` output before
`synth`; add rejects to `harvest-exclude.yaml`. `HARVEST_MEDIA_RES=low` cuts cost.
HTTP 402 means credit is depleted: stop and say so; don't switch to the
browser without asking.

## Chrome route (fallback)

macOS only for now: it reads the clipboard with `pbpaste` (see
BACKLOG.md in the plugin repo). Uses the Gemini subscription instead of
API credit. Needs `/chrome` run
in the session (not just the extension signed in) and Chrome signed in
to Google. `H=<skill-dir>/scripts/harvest.py`.

1. **Find candidates** with `python3 -I $H search "<Name>" --out
   meta.json`. It needs no API key. It requires the advisor's full name
   (initials dropped) in the title or channel, skips videos already
   harvested or listed in `$KB/harvest-exclude.yaml`, drops reuploads
   (similar title, or near-identical duration and similar title), and
   reads metadata from YouTube, never Gemini. `--loose` also accepts
   surname-only matches; review those by hand. Drop anything where the
   advisor isn't a speaker, and add wrong-person or reupload ids to
   `harvest-exclude.yaml` with a `# why` comment so they never return.
   Zero found: report it, create no folder.
2. **Prove the loop on one video first.** Run steps 4-7 end to end on a
   single video and check the saved file before starting a queue. Screen
   scale changes between sessions, so locate the Copy button with `find`
   (or confirm its position with one screenshot) rather than reusing old
   coordinates.
3. **One Gemini chat per video, one tab total.** Start each chat with
   the in-app sidebar "New chat" link (real click). Parallel tabs or
   reloading gemini.google.com trigger a reCAPTCHA only the user can tick,
   and once flagged any reload retriggers it.
4. **Prompt:** `python3 -I $H prompt <URL> --who "<Name>"` prints the
   exact text, the same one the API route uses. Insert it with
   `document.execCommand('insertText')` on the contenteditable, then a
   real Return keypress.
   - **Videos over about 90 minutes:** the Gemini app's YouTube tool
     only sees a sampled transcript, so long podcasts come back partial,
     and asking for one hour at a time makes it worse, not better
     (tested). Synthesise long videos with the API route instead, which
     reads the video itself in hour-long segments.
5. **Wait** until the response stops changing and no Stop button shows;
   keep each JS call under ~40 s. If Gemini offers two responses to
   compare, pick the longer one with a real click.
6. **Save:** real click on the response's Copy button (programmatic
   `.click()` doesn't reach the clipboard, and JS output truncates near
   1k chars), then immediately `python3 -I $H paste raw/ <video_id>
`. It refuses an unchanged or too-short clipboard (anything
   else on the machine can overwrite it), flags text that lacks the
   video id or admits partial access, and reports the `ATTRIBUTION`
   line. On a refusal, reopen that chat from the sidebar and copy again.
7. **Inaccessible video:** retry once in a new chat. Still failing: list
   its id under `--failed` in step 8.
8. **Write notes:** `python3 -I $H notes <Slug> meta.json raw/
   [--failed id,id]`. It strips the `ATTRIBUTION` line into the note's
   `attribution` field, marks thin syntheses `gemini-partial`, writes
   failed ones frontmatter-only, and appends sources inside the
   profile's frontmatter. Then `kb.py build` and `validate`. Close the
   tab you opened.

## Article route (blogs and essays)

For an advisor's own published writing (blog posts, essays), fetch each
text and write a `synthesis: claude` note per CONVENTIONS.md: `type:
article`, the post's real title, URL and publish date, `attribution:
clear` when the advisor is the sole author, a structured synthesis
(argument, claims, a few exact short quotes, examples), never the full
text. Skip posts already noted and posts mostly by someone else. Append
each to the profile's `sources:`; then `update` as usual.

## Notes on attribution

Every synthesis ends with `ATTRIBUTION: clear|uncertain`; `notes` turns
it into the `attribution` field. `update` skips `uncertain` notes, so
prefer solo talks and well-labelled interviews when choosing candidates.

## Report

Videos kept vs. skipped (and why), failed, partial or
attribution-uncertain syntheses, the folder path. Suggest `update
<name>` next.
