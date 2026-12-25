---
name: advisors-curate
description: Use when Adam wants to change his advisor knowledge base — add a new advisor, update or refine an existing one from new material, harvest an advisor's talks into source notes, or retire/remove one.
---

# Advisors Curate

Changes the advisor knowledge base (KB) under its own rules. This skill
holds the procedure; the rules live in the KB.

## Every run

1. `KB=${ADVISORS_HOME:-$(cat ~/.config/advisors/home)}`; if unset, ask
   Adam and write the path to `~/.config/advisors/home`.
2. Read `$KB/manifest.yaml` (stop unless `schema_version: 1`) and
   `$KB/CONVENTIONS.md`. Follow CONVENTIONS.md for every format,
   sourcing, cap, and privacy rule; don't restate or override it.
3. After editing: `python3 -I $KB/scripts/kb.py build`, then
   `python3 -I $KB/scripts/kb.py validate`. Fix every error. Show Adam
   the diff, then commit straight to `main`, one advisor per commit,
   message per CONVENTIONS.md. The pre-commit hook validates the staged
   tree; for several advisors at once, follow the commit loop in
   `references/update.md`. Never `--no-verify`.

## Operations

**`add <name> [source]`**
- Duplicate check against manifest `name`s and `$KB/Advisors.md`;
  existing advisor → switch to `update`.
- Research: the given source first, else WebSearch/WebFetch for the
  advisor's own words (talks, interviews, writing).
- Before writing, re-read CONVENTIONS.md's Privacy section and Profile
  body rules: principles in the advisor's own point of view, *Apply*
  moves for Adam's work in general, never one engagement or client.
- Write the profile per CONVENTIONS.md: 4-6 principles, `^p01` upward,
  every principle cited, each within the word budget.
- Run the verify pass from `references/update.md` on the new profile
  before committing. Pick problem types from `problem-types.yaml`;
  add a new type there only if nothing fits.
- Remove the name from `Advisors.md` if listed.
- Offer `harvest` then `update` to deepen the profile.

**`update <name...|all> [source]`**
Read `references/update.md` beside this file and follow it: it covers
one advisor or many in parallel, the verify pass, and the commit loop.
In short:
- Material, in order: the given source; notes with empty
  `feeds_principles` (skip `failed`, `gemini-partial`, and
  `attribution: uncertain`); else research material newer than
  `last_updated`.
- Per insight: refine the closest principle in place with a new
  citation, or, under the soft cap, append a new principle with the next
  unused ID. At or past the soft cap, fold it into the closest
  principle's *Apply* line instead.
- Append new sources to frontmatter, bump `last_updated`, set each used
  note's `feeds_principles` to the IDs it informed. Adjust problem types
  only if the material genuinely broadens the advisor.
- Cite notes by link, `[[<note>]]`, and keep each principle within the
  word budget; detail stays in the notes.
- If the profile has `legacy_uncited: true` and the material supports an
  uncited principle, add the citation; drop the flag once all are cited.
- Finish with the verify pass: every new or changed sentence checked
  against the notes it cites; cut what they don't support.

**`harvest <name> [--limit N] [urls...]`**
Read `references/harvest.md` beside this file and follow it. Gathers
only; never edits principles. Suggest `update` afterwards.

**`retire <name>`**
Set `status: retired`. Hard delete (profile plus `sources/` folder) only
when Adam explicitly asks for deletion; confirm first.

## Report

What changed (principles added/refined by ID, sources, whether the cap
forced a merge), validate warnings left, and the commit hash.
