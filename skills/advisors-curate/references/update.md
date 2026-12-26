# Update

Folds unprocessed source notes into an advisor's principles. Works for
one advisor or many; for more than two, run one worker per advisor in
parallel and keep a single coordinator for building and committing.

## Worker (one per advisor)

Edits only `People/<Slug>.md` and the `feeds_principles` line of that
advisor's notes. Never runs `kb.py build`, never commits, never touches
another advisor's files.

1. Read `CONVENTIONS.md`, `problem-types.yaml`, the profile, and every
   note with `synthesis: gemini`, empty `feeds_principles`, and no
   `attribution: uncertain`. Read each note whole.
2. Per insight the advisor clearly and repeatedly argues (not one-off
   remarks): refine the closest principle in place, or, under 10
   principles, append one with the next unused `^pNN`. At 10 or more,
   fold it into the closest principle instead. Never renumber or reuse
   IDs; never silently delete existing text unless correcting an error.
3. Principles state the advisor's own point of view. *Apply* moves turn
   it on the user's work in general, never one engagement, client, or pitch.
4. Cite notes as `[[<note>]]` (optionally a timestamp). Keep each
   principle within the word budget; leave detail in the notes.
5. Set each used note's `feeds_principles` to the IDs it informed.
   Adjust `problem_types` only if the material genuinely broadens the
   advisor. Remove `legacy_uncited` once every principle is cited.
6. Run `python3 -I scripts/kb.py validate`; fix anything about this
   advisor (ignore manifest-sync errors while others are mid-edit).

## Verify (one per advisor, after its worker)

A fresh worker, so it doesn't grade its own writing.

1. Diff the profile against `HEAD`.
2. For every new or changed sentence that says what the advisor believes
   or said, open the notes the principle links and check support.
   Verbatim quotes must appear in a note as a timestamped quote the note
   attributes to the advisor, not a host.
3. Cut or reword anything unsupported; drop a `[[note]]` link only if
   nothing left in that principle draws on it.
4. Report each change made, so the coordinator can relay it.

## Coordinator

Once every worker and verifier is done:

```
python3 -I scripts/kb.py build && python3 -I scripts/kb.py validate
for each changed advisor:
    git add People/<Slug>.md People/<Slug>/
    python3 -I scripts/kb.py build --staged   # generated files from the index, staged
    git commit -m "advisor(<slug>): <what changed>"
python3 -I scripts/kb.py build                # working tree matches HEAD again
```

The pre-commit hook runs `validate --staged`, so each commit is checked
exactly as committed, even while other files are still being edited.

## Report

Per advisor: principles refined and added (by ID), whether the cap
forced folding, what the verify pass cut, `legacy_uncited` status,
notes left unused and why, and the commit hash.
