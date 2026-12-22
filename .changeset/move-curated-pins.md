---
"simonsteiner-skills": minor
---

Move the pins of five curated sources to their December 2026 commits, after reading the diffs. `security-audit` now audits by unit review instead of the six-phase workflow, and writes a differently shaped `findings.json`; ask for the "six-phase audit" to get the old one. `domain-modeling` now deletes an ADR it replaces and any ADR that fails its bar, so a repo that keeps its ADRs should say so in its `AGENTS.md`; `arch-review` lets it delete only the one it replaces. The Cloudflare skills now also advise migrating existing Wrangler projects to the `cf` CLI, after asking.
