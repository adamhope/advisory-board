# Evals for the `advisors` skill

Maintainer tooling. The cases route against the maintainer's own
knowledge base (21 advisors); on another knowledge base the routing
graders will fail. The unit tests in `tests/` are the checks for
everyone.

Eight drafts, each with one known flaw that a specific problem type should
catch. Each case checks that the skill fired, that it routed to an advisor
whose primary problem type fits (regex on the answer), that it names the
known flaw against a principle (LLM judge), and that it wrote nothing.

Each case's `scaffold.sh` copies the configured knowledge base
(`$ADVISORS_HOME`, else `~/.config/advisors/home` in your real home) (without git
history or `.denylist`) into the run workspace as `./kb`, because eval runs
get a fresh HOME and can't read outside their workspace. Scaffolds only run
with `--scaffold`. Re-run after changing profiles, routing, or the skill.

```
claude plugin eval . --scaffold --ablation none --threshold 0.8
claude plugin eval . --scaffold --case 'planning-*' --runs 3
```

Writing graders: keep each `names-flaw` criterion to the single core flaw
in one plain sentence, in the grader file's body (not frontmatter).
Judges fail answers that miss any part of a multi-part criterion, even
good ones. `positioning-hours` still gets split judge votes on a correct
review; treat one failing vote there as noise and read the answer.

`--ablation none` skips the no-plugin baseline arm, halving cost. Results
land in `evals/results/` (gitignored). If routing changes on purpose (new
advisor, new problem type), update that case's `routes-advisor.md`.
