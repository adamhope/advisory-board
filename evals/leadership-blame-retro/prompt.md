---
name: leadership-blame-retro
tags: [routing, flaw]
runs: 1
max_turns: 12
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep, Skill]
---
Use the advisors skill to review this draft. The advisor knowledge base is at ./kb in the working directory.

Draft:
Subject: Outage retro

Last week's outage happened because the infrastructure team changed the config without telling us. Our team followed the process correctly. Going forward, infrastructure needs to communicate changes. We consider this closed from our side.
