# Changelog

## 1.2.0 — 2027-01-02

- PyYAML is bundled with the knowledge base, so setup needs only git and
  Python 3. Existing knowledge bases: copy `scripts/` from
  `skills/advisors-setup/template/` and commit it.
- `advisors-setup check`: a health check covering the configured path,
  format version, validation, git hooks, denylist and sync with the
  remote, with a fix for each problem. `connect` now ends with it.
- `setup.py connect` takes `--deny`, so one command finishes the setup.
- `advisors list`: who your advisors are, by problem type.

## 1.1.0 — 2026-12-26

- Renamed from `advisor-skills` to `advisory-board`. Install with
  `/plugin marketplace add adamhope/advisory-board` and
  `/plugin install advisory-board@advisory-board`; skill names are
  unchanged. Existing installs: remove the `advisor-skills` marketplace
  and plugin, then install under the new name.

## 1.0.0 — 2026-12-26

First shared release.

- `advisors`: review drafts or ask questions, grounded in cited advisor
  principles; `--deep` reads the source notes behind them.
- `advisors-curate`: `add`, `update` (one advisor, several, or `all`,
  with a verify pass), `harvest` (Gemini API, or Gemini in Chrome on
  macOS), `retire`.
- `advisors-setup`: connect an existing knowledge base or create a new
  one from the bundled template, optionally seeded with starter advisors.
- Template knowledge base with `kb.py` build/validate, git hooks, a
  denylist for client and employer names, and a problem-type taxonomy.
- Tests and CI for the template, `kb.py` rules and `setup.py`.
