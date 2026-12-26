# advisor-skills

Claude Code plugin for a personal advisor knowledge base. The skills stay
small and portable; the knowledge, and the rules governing it
(`CONVENTIONS.md`), live in the KB repo.

- `advisors` — review content or ask a question, grounded in advisors'
  documented principles. Read-only.
- `advisors-curate` — `add`, `update`, `harvest`, `retire`. Every change
  is rebuilt and validated by the KB's `scripts/kb.py` before commit.
- `advisors-setup` — connect an existing KB or create a new one from
  the bundled template, then point the skills at it.

## Install

In Claude Code:

```
/plugin marketplace add /path/to/advisor-skills
/plugin install advisor-skills@advisor-skills
```

Then run `/advisors-setup` to connect or create a KB (or write its path
to `~/.config/advisors/home`, or export `ADVISORS_HOME`).

After changing `kb.py`, the hooks, `CONVENTIONS.md` or
`problem-types.yaml` in the KB, run `python3 -I
skills/advisors-setup/scripts/setup.py sync --kb <KB> --owner '<name>'` so new KBs get
them.

After changing the skills: bump `version` in `.claude-plugin/plugin.json`,
commit, then `/plugin marketplace update advisor-skills`.

## Compatibility

Skills expect KB `manifest.yaml` `schema_version: 1`.
