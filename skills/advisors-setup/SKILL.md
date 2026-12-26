---
name: advisors-setup
description: Use when Adam wants to set up the advisor knowledge base on a machine — connect an existing KB (local path or git URL) or create a new, empty one from scratch — or when another advisors skill finds no KB configured.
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
     to the location Adam chooses (default `~/Workspaces/Personal/Advisors`).
     Then `$S connect <dir> --set-home`. It enables the hooks, creates
     `.denylist` from the example if missing, and validates.
   - **New KB.** Ask for the location and the owner's name (used in
     CONVENTIONS.md and the docs). Ask for client and employer names to
     block; they go only into the gitignored `.denylist`, never into a
     commit, doc, or reply. Then `$S new <dir> --owner '<name>' --deny
     '<term>' ... --set-home`. It copies the template, runs `git init`,
     enables the hooks, builds, validates, and makes the first commit.
3. If `.denylist` has no terms, ask for them and append them; an empty
   denylist only warns.
4. Offer a remote for a new KB (`gh repo create --private`, or a URL Adam
   gives); create or push only on a yes.
5. Report the KB path and validate result, then offer
   `/advisors-curate add <name>` to start adding advisors.

## Keeping the template current

The template's generic files (`kb.py`, hooks, `CONVENTIONS.md`,
`problem-types.yaml`) are copied from a working KB. After changing them
in the KB, run `$S sync --kb <KB>` and commit the plugin. `$S sync --kb
<KB> --check` exits 1 when the template is stale.
