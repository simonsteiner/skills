---
"simonsteiner-skills": minor
---

New skill `verify`: before a change to what the code does is committed, the agent runs the real program, site or script, tries to break it, and says what it saw. It finds the launch steps in the repo's `AGENTS.md` and `docs/setup.md`, and stays off live services. `pr-body` uses the result as evidence, `review-prs` runs it on PRs that change behaviour, and `address-review-findings` runs it before pushing fixes that do. Installed as a personal or project skill, it replaces Claude Code's bundled `/verify` and runs before commits; a personal copy also hides a project's own `verify` skill, so it reads that one first. A plugin install does neither. Code from a PR that comes from someone else's fork is no longer run: `verify`, `review-prs` and `address-review-findings` read it and report, unless you say to run it.
