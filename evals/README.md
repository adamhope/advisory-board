# Evals for the `advisors` skill

Eight drafts, each with one known flaw that a specific problem type should
catch. Each case checks that the skill fired, that it routed to an advisor
whose primary problem type fits (regex on the answer), that it names the
known flaw against a principle (LLM judge), and that it wrote nothing.

Each case's `scaffold.sh` copies the live knowledge base (without git
history or `.denylist`) into the run workspace as `./kb`, because eval runs
get a fresh HOME and can't read outside their workspace. Scaffolds only run
with `--scaffold`. Re-run after changing profiles, routing, or the skill.

```
claude plugin eval ~/Workspaces/Personal/advisor-skills --scaffold --ablation none --threshold 0.8
claude plugin eval ~/Workspaces/Personal/advisor-skills --scaffold --case 'planning-*' --runs 3
```

`--ablation none` skips the no-plugin baseline arm, halving cost. Results
land in `evals/results/` (gitignored). If routing changes on purpose (new
advisor, new problem type), update that case's `routes-advisor.md`.
