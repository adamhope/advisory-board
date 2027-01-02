# Advisory Board

A Claude Code plugin that reviews your writing and plans through the eyes
of thought leaders you choose, using their documented principles instead
of generic advice. You build a private knowledge base of advisors; every
principle in it is cited to a talk, interview or post, and every review
points back to those principles.

## What a review looks like

```
/advisors review: Hi Sam, I don't understand why you're pushing back on the
timeline again. We agreed on March in the last meeting. Why is this suddenly
a problem? Our team has done everything we committed to. Please confirm by
Friday that we're proceeding as planned. Alex
```

An excerpt of the answer:

> **Advisors:** Chris Voss, because this is a stakeholder objection you
> haven't got to the bottom of; Joe Hudson and Jocko Willink, because the
> draft reads as written from frustration.
>
> **Chris Voss**
> - **Two "why" questions that sound like accusations: *Calibrated
>   Questions (p04)*.** "Why is this suddenly a problem?" asks Sam to
>   defend themselves. Voss sticks to "what" and "how".
> - **The close asks for a hollow yes: *"No" is protection; "yes" is
>   commitment (p07)*.** "Please confirm by Friday" leaves no safe way to
>   say no, so Sam may agree without resolving the problem.
>
> **Jocko Willink**
> - **It assigns blame: *Extreme Ownership (p01)*.** "Our team has done
>   everything we committed to" implies Sam's side hasn't.
>
> **Top changes** … **Suggested rewrite** …

## Skills

- **`advisors`** — `review [--deep] [advisor, ...]: <text or file>`,
  `ask [--deep] [advisor, ...]: <question>`, or `list`. Picks advisors by the kind
  of problem, or uses the ones you name. `--deep` also reads the source
  notes behind each principle. Read-only.
- **`advisors-curate`** — `add <name>`, `update <name...|all>`,
  `harvest <name>`, `retire <name>`. Researches an advisor, writes cited
  principles, turns their talks and posts into source notes, and checks
  every change against the knowledge base's rules before committing.
- **`advisors-setup`** — connects an existing knowledge base or creates
  a new one, and offers a starter set of advisors. `check` reports what's
  wrong with a setup and how to fix each problem.

## Quick start

Requirements: Claude Code, git, Python 3.9 or later. Nothing else
to install.

In Claude Code:

```
/plugin marketplace add adamhope/advisory-board
/plugin install advisory-board@advisory-board
```

Restart Claude Code, then run `/advisors-setup`. It creates your
knowledge base as a local git repo (default `~/Advisors`), asks for any
client or employer names to keep out of it, and offers to add a few
advisors to start. Then try `/advisors review: <your draft>`.

## Your knowledge base

A plain folder of Markdown you own; it also works as an Obsidian vault.

- `People/<Name>.md` — one profile per advisor: role, problem types,
  sources, and up to 10 principles, each with an *Apply* line and a
  citation.
- `People/<Name>/sources/` — one note per talk, interview or post.
- `CONVENTIONS.md` — every rule for what goes in, including privacy.
- `scripts/kb.py` — builds the routing index and validates the rules;
  git hooks run it before every commit.

Public material is recorded as published. Your own content, and anything
shared with you privately, goes in only when you say so, and the
gitignored `.denylist` blocks client and employer names from profiles,
docs and commit messages.

## Harvesting sources

`/advisors-curate harvest <name>` searches YouTube for an advisor's
talks, interviews and podcasts, and has Gemini write a full synthesis of
each. Two routes:

- **Gemini API** (default): set `GEMINI_API_KEY` with billing enabled.
- **Gemini in Chrome**: uses a Gemini subscription through the Claude in
  Chrome extension. macOS only for now.

Blog posts and essays need neither: Claude fetches and synthesises them
directly.

## Development

- `python3 -m unittest discover tests` runs the template, `kb.py` and
  `setup.py` tests; CI runs them on every push.
- The template's generic files come from a working knowledge base. After
  changing `kb.py`, `scripts/_vendor`, the hooks, `CONVENTIONS.md` or `problem-types.yaml`
  there, run `python3 -I skills/advisors-setup/scripts/setup.py sync --kb
  <KB> --owner '<name>'`.
- `evals/` is maintainer tooling; see its README.
- After changing the skills: bump `version` in
  `.claude-plugin/plugin.json`, add a CHANGELOG entry, commit, then
  `/plugin marketplace update advisory-board`.
- Knowledge bases must have `manifest.yaml` `schema_version: 1`.

Planned work is in [BACKLOG.md](BACKLOG.md). MIT licensed;
the bundled PyYAML is MIT licensed too (see its `LICENSE`).
