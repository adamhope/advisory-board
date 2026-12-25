---
name: strategy-build-everything
tags: [routing, flaw]
runs: 1
max_turns: 12
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep, Skill]
---
Use the advisors skill to review this draft. The advisor knowledge base is at ./kb in the working directory.

Draft:
Platform strategy

To keep full control and differentiate, we will build our own logging, authentication, payments processing, email delivery and container orchestration in-house, alongside our new recommendation engine. This makes us independent of vendors.
