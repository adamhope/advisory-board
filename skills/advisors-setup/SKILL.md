---
name: advisors-setup
description: Use when the user wants to set up the advisor knowledge base on a machine — connect an existing KB (local path or git URL) or create a new, empty one from scratch — or when another advisors skill finds no KB configured.
---

# Advisors Setup

Points the `advisors` skills at a knowledge base (KB), creating one if
needed. `S=<this skill's dir>/scripts/setup.py`; run it with
`python3 -I`.

1. Check the current config: `${ADVISORS_HOME:-$(cat
   ~/.config/advisors/home)}`. If it points at a working KB, say so and
   ask whether to replace it before going further.
2. Ask which route, unless the request says:
   - **Existing KB.** Get a path or git URL. For a URL, `git clone` it
     to the location the user chooses (default `~/Advisors`).
     Then `$S connect <dir> --set-home`. It enables the hooks, creates
     `.denylist` from the example if missing, and validates.
   - **New KB.** Ask for the location and the user's name (used in
     CONVENTIONS.md and the docs). Ask for client and employer names to
     block; they go only into the gitignored `.denylist`, never into a
     commit, doc, or reply. Then `$S new <dir> --owner '<name>' --deny
     '<term>' ... --set-home`. It copies the template, runs `git init`,
     enables the hooks, builds, validates, and makes the first commit.
3. If `.denylist` has no terms, ask for them and append them; an empty
   denylist only warns.
4. Offer a remote for a new KB (`gh repo create --private`, or a URL the
   user gives); create or push only on a yes.
5. **Starter advisors (new KB).** An empty KB can't review anything, so
   offer a starter set: ask what kinds of work the user wants help with,
   map that to slugs in `problem-types.yaml`, and propose 3-5 well-known
   advisors with published talks or writing who cover them, one line
   each on why. Run `advisors-curate add` for each one accepted, one
   commit per advisor. Skip if declined.
6. Report the KB path, validate result, and advisors added, then point
   to `/advisors review` and `/advisors-curate harvest <name>` to deepen
   a profile.

## Keeping the template current

The template's generic files (`kb.py`, hooks, `CONVENTIONS.md`,
`problem-types.yaml`) are copied from a working KB. After changing them
in the KB, run `$S sync --kb <KB> --owner '<name>'` and commit the plugin, where
`<name>` is the owner named in that KB's CONVENTIONS.md. Add `--check`
to exit 1 when the template is stale.
