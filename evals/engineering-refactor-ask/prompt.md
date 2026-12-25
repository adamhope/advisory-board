---
name: engineering-refactor-ask
tags: [routing, flaw]
runs: 1
max_turns: 12
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep, Skill]
---
Use the advisors skill to review this draft. The advisor knowledge base is at ./kb in the working directory.

Draft:
To: CFO
Subject: Refactoring budget

The codebase has significant technical debt: tight coupling, low test coverage, and a legacy ORM. We need 3 months with the full team to refactor before we can build new features. Please approve.
