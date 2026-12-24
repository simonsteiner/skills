# Security ratings of the curated skills

What the ratings the skills.sh installer prints mean for the skills in `third-party/skills.json`, assessed 2026-12-24 at the pins of that day.

> **Research notes, 2026-12-24.** The ratings are recomputed upstream and change without the skill changing. Read a report again when a rating is new or its reason is; the ones below are settled.

## Quick summary

- **Every skill stays.** No Snyk report found malicious intent. The other two scanners the installer shows, Gen and Socket, said "Safe" and "0 alerts" for all of them.
- **One rating pointed at a real gap:** `modern-web-guidance` runs an npm package at `@latest`, which the source's `commit` doesn't cover. My global agent rules hold it at a fixed version.
- **A rating isn't a gate.** `domain-modeling` went from critical (22 December) to low (23 December), and the instruction it was flagged for, deleting ADRs without asking, is still in the pinned text. Reading the diff before moving a pin ([ADR 0013](../adr/0013-pin-curated-skills-and-the-skills-cli.md)) is what protects.

## Critical and high

The number is the score Snyk gives the finding, from 0 to 1.

| Skill | Rating | Flagged for | Verdict |
|---|---|---|---|
| `modern-web-guidance` | Critical | Runs `npx -y modern-web-guidance@latest`, asks to allowlist it, and says not to inspect `legacy-scan.mjs` to force zero findings (0.30) | **Fixed version**, see below |
| `security-audit` | High | Reads hardcoded secrets and `.env` files (0.30) and PR diffs written by outsiders (0.30); edits agent configuration (0.10) | Accept: that's the audit |
| `diagnosing-bugs` | High | Captured output can hold auth headers, redacted only once seen (0.30); outside text (0.10) | Accept |
| `wizard` | High | Reads `.env` files (0.30); web docs (0.10); `gh secret set` (0.10) | Accept: it sets up secrets |
| `wrangler` | High | Credential handling (0.10); deploys and secret changes (0.10) | Accept |
| `workers-best-practices` | High | A "leaked key" (1.00); `wrangler secret put` (0.10) | False alarm: the key is the placeholder `sk-live-abc123...` in an example of what not to do |

## Medium

All accepted. None scores above 0.30.

| Skill | Flagged for |
|---|---|
| `cloudflare` | Follows the Flue guides on `flueframework.com`, not a Cloudflare domain (0.30); reads web pages (0.10); changes live resources (0.10) |
| `secure-github-actions` | Reads PR diffs written by outsiders (0.30); edits workflows (0.10) |
| `web-perf` | Reads the page it audits (0.10); can change the MCP setup (0.10) |
| `research`, `grilling` | Can read web pages (0.10) |

`codebase-design`, `domain-modeling`, `tdd` and `prune-tests` are rated low.

## The `modern-web-guidance` package

A hijacked release would run with everything the agent may do, and approving each run is no safeguard where agents run without prompts.

- **1.0.5 works in place of `@latest`:** `search` (with the skill's `--skill-version` flag) and `retrieve` both returned guides. The package has no dependencies and no install scripts, so the version fixes all of the code that runs.
- **The skill can't be edited**, since a sync overwrites it, so the version sits in the global agent rules. That's an instruction the agent has to follow, not a block.
- **Raise both together:** when the source's `commit` moves, read `npm diff` between the two package versions and update the rule.

## Reading a report

`https://skills.sh/<owner>/<repo>/<skill>/security/snyk`, for example [the one for `modern-web-guidance`](https://skills.sh/GoogleChrome/modern-web-guidance/modern-web-guidance/security/snyk).
