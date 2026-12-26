---
name: negotiation-defensive-reply
tags: [routing, flaw]
runs: 1
max_turns: 12
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep, Skill]
---
Use the advisors skill to review this draft. The advisor knowledge base is at ./kb in the working directory.

Draft:
Hi Sam,

I don't understand why you're pushing back on the timeline again. We agreed on March in the last meeting. Why is this suddenly a problem? Our team has done everything we committed to. Please confirm by Friday that we're proceeding as planned.

Alex
