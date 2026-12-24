# Security ratings of the curated skills

What the ratings the skills.sh installer prints mean for the skills in `third-party/skills.json`, assessed 2026-12-24 at the pins of that day.

> **Research notes, 2026-12-24.** The ratings are recomputed upstream and can change while the text they flagged stays. Read a report again when a rating is new or its reason is; the ones below are settled.

## Quick summary

- **Every skill stays.** The installer shows three scanners. No Snyk report found malicious intent, and Gen rates all 15 skills safe. Socket rates 14 safe and `security-audit` critical, without a reason (see below).
- **One rating pointed at a real gap:** `modern-web-guidance` runs an npm package at `@latest`, which the source's `commit` doesn't cover. My global agent rules hold it at a fixed version for Claude Code and Codex. Antigravity also has the skill but doesn't read those rules, so it still runs `@latest`.
- **A rating isn't a gate.** `domain-modeling` went from critical (22 December) to low (23 December) after upstream added an unrelated section. The instruction it was flagged for, deleting ADRs without asking, is still in the pinned text. Reading the diff before moving a pin ([ADR 0013](../adr/0013-pin-curated-skills-and-the-skills-cli.md)) is what protects.

## Critical and high

These are Snyk's ratings; the number is the score it gives the finding, from 0 to 1.

| Skill | Rating | Flagged for | Verdict |
|---|---|---|---|
| `modern-web-guidance` | Critical | Runs `npx -y modern-web-guidance@latest`, asks to allowlist it, and says not to inspect `legacy-scan.mjs` to force zero findings (0.30) | **Fixed version**, see below |
| `security-audit` | High | Reads hardcoded secrets and `.env` files (0.30) and PR diffs written by outsiders (0.30); edits agent configuration (0.10) | Accept: that's the audit |
| `diagnosing-bugs` | High | Captured output can hold auth headers, redacted only once seen (0.30); outside text (0.10) | Accept |
| `wizard` | High | Reads `.env` files (0.30); web docs (0.10); `gh secret set` (0.10) | Accept: it sets up secrets |
| `wrangler` | High | Credential handling (0.10); deploys and secret changes (0.10) | Accept |
| `workers-best-practices` | High | A "leaked key" (1.00); `wrangler secret put` (0.10) | False alarm: the report shows only a redacted marker, but the file holds the placeholder `sk-live-abc123...` in an example of what not to do |

## Socket on `security-audit`

Socket scanned it on 17 December, after the last upstream commit that the pin covers: critical, score 36 of 100, 0 alerts. The other 14 skills score 90. The installer's table shows only "0 alerts"; the rating is in the "Review before installing" list below it. Socket's public page says "Pass" and gives no reason.

**Accept.** A pattern search through the skill's scripts (not a full read) found no obfuscated code. What they do fits an audit tool: run git, start the review agents, and look packages up at the registries and osv.dev.

## Medium

Snyk's ratings, all accepted. None scores above 0.30.

| Skill | Flagged for |
|---|---|
| `cloudflare` | Follows the Flue guides on `flueframework.com`, not a Cloudflare domain (0.30); reads web pages (0.10); changes live resources (0.10) |
| `secure-github-actions` | Reads PR diffs written by outsiders (0.30); edits workflows (0.10) |
| `web-perf` | Reads the page it audits (0.10); can change the MCP setup (0.10) |
| `research`, `grilling` | Can read web pages (0.10) |

`codebase-design`, `domain-modeling`, `tdd` and `prune-tests` are rated low.

## The `modern-web-guidance` package

A hijacked release would run with everything the agent may do, and approving each run is no safeguard where agents run without prompts.

- **1.0.5 works in place of `@latest`:** `search` (with the skill's `--skill-version` flag) and `retrieve` both returned guides. The package has no dependencies and no install scripts, so the version fixes the code that `search`, `retrieve`, `list` and `legacy-scan` run. `install` and `update`, which the skill doesn't use, start an unversioned `skills` CLI.
- **The skill can't be edited**, since a sync overwrites it, so the version sits in the global agent rules. That's an instruction the agent has to follow, not a block.
- **Raise both together:** when the source's `commit` moves, read `npm diff` between the two package versions, limited to the readable code, and update the rule. `legacy-scan.mjs` is a 5 MB minified bundle that can't be reviewed that way.
- **It sends search queries to Google.** Each query goes out with its results, the OS and the agent's name, unless `DISABLE_TELEMETRY=1` is set, or `--telemetry=false` is passed (read in the code of 1.0.5, not captured).

## Reading a report

`https://skills.sh/<owner>/<repo>/<skill>/security/<scanner>`, with `snyk`, `socket` or `agent-trust-hub` (Gen) as the scanner, for example [the one for `modern-web-guidance`](https://skills.sh/GoogleChrome/modern-web-guidance/modern-web-guidance/security/snyk).
