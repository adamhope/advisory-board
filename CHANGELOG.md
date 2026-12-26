# Changelog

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
