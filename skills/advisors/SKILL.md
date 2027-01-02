---
name: advisors
description: Use when the user wants feedback on something they've written (an email, doc, deck, plan) from their advisors, asks what an advisor would say about a situation, or asks who their advisors are — answers grounded in the documented principles in their advisor knowledge base, not generic advice.
---

# Advisors

Read-only. Answers from the advisor knowledge base (KB); never writes to it.

## Locate the KB

`KB=${ADVISORS_HOME:-$(cat ~/.config/advisors/home)}`, unless the request names the KB path explicitly (as eval cases do). If neither is set,
run the `advisors-setup` skill first. Read
`$KB/manifest.yaml`; if `schema_version` isn't `1`, stop and say the
plugin and KB are out of step. If the KB is missing or unreadable, run
`advisors-setup` with `check`.

## Input

- `review [--deep] [advisor, ...]: <file path or pasted text>`
- `ask [--deep] [advisor, ...]: <question or situation>`
- `list [problem type]` — who the advisors are

No mode given: content to critique is a review, a question is an ask,
"who are my advisors" is a list.

## List

Answer from `manifest.yaml` alone; load no profiles. One table row per
problem type, in manifest order: its label, then its primary advisors,
then secondary ones marked as such. Start with the number of active
advisors; name any retired ones in a line below. With a problem type,
show only that row plus each advisor's principle names. Skip the
procedure below.

## Procedure

1. **Pick advisors from the manifest alone.** Named ones (match `name`,
   active only), else judge the problem type(s) from `problem_types` in
   the manifest and pick the 1-3 best-fit active advisors, preferring
   primary over secondary. Say who and why in one line so the user can
   redirect.
2. **Load each picked profile** (`$KB/<path>`). Nothing else by default.
3. **`--deep` only:** after choosing which principle IDs you will cite,
   load just the notes in `$KB/People/<Name>/sources/` whose
   `feeds_principles` include those IDs, or that the principle links
   (`[[<note>]]` resolves to `$KB/People/<Name>/sources/<note>.md`).
   Never load a whole folder. Gemini syntheses are secondhand: quote the
   advisor only where the note gives a timestamped verbatim quote, and
   skip notes marked `attribution: uncertain` for quotes.
4. **Write the answer, per advisor, in third person.**
   - Review: at least one concrete flaw judged against a named
     principle, pointing at the exact passage. Strengths only count when
     paired with what's still missing; an all-positive review has failed.
   - Ask: what the advisor's principles imply for this situation, and
     where they'd disagree with the obvious move.
   - Cite principles by name and ID, e.g. *Purple Cow (p01)*. Generic
     advice not tied to a principle doesn't belong.
5. **Several advisors: synthesise.** End with the top 2-3 changes,
   merging overlapping points into one item that names each advisor.
6. **Output in chat.** Save only if asked, next to the reviewed content,
   never inside `$KB`. Ask if the location isn't obvious.
