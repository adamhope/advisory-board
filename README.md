# advisor-skills

Claude Code plugin for Adam's advisor knowledge base. The skills stay
small and portable; the knowledge, and the rules governing it
(`CONVENTIONS.md`), live in the KB repo.

- `advisors` — review content or ask a question, grounded in advisors'
  documented principles. Read-only.
- `advisors-curate` — `add`, `update`, `harvest`, `retire`. Every change
  is rebuilt and validated by the KB's `scripts/kb.py` before commit.

## Install

```
mkdir -p ~/.config/advisors
echo /path/to/Advisors > ~/.config/advisors/home   # or export ADVISORS_HOME
```

In Claude Code:

```
/plugin marketplace add /path/to/advisor-skills
/plugin install advisor-skills@advisor-skills
```

After changing the skills: bump `version` in `.claude-plugin/plugin.json`,
commit, then `/plugin marketplace update advisor-skills`.

## Compatibility

Skills expect KB `manifest.yaml` `schema_version: 1`.
