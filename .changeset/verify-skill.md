---
"simonsteiner-skills": minor
---

New skill `verify`: before a change to what the code does is committed, the agent runs the real program, site or script, tries to break it, and says what it saw. It finds the launch steps in the repo's `AGENTS.md` and `docs/setup.md`, and stays off live services. `pr-body` uses the result as evidence, `review-prs` runs it on PRs that change behaviour, and `address-review-findings` runs it before pushing fixes that do. In Claude Code it replaces the bundled `/verify`, and a personal copy hides a project's own `verify` skill, which it therefore reads first.
