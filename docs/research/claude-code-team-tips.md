# The Claude Code team's tips, against our skills

What Boris Cherny's [thread of 23 December 2026](https://x.com/bcherny/status/2135821781680509089) and the Claude Code team's posts behind it ([code review](https://claude.dev/blog/solving-code-review-at-anthropic/), [verification](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/)) mean for the skills here.

> **Research notes, 2026-12-24**, on Claude Code 2.1.357 and Codex CLI 0.180.0. Not kept current.

## Quick summary

- **Running the change was the gap.** In 629 local Claude Code sessions over 35 days, neither the bundled `/verify` nor `/run` was loaded once, and none of my repos had a recipe for them. The new `verify` skill closes it.
- **Principles belong in each repo**, and `docs-refactor` should give them a home (next).
- **A cap on review rounds isn't needed.** The bot reviews that looked endless were two to four rounds a PR.
- **A "ship it" skill isn't worth building now**, which replaces that item in [tstack-kcd-skills.md](tstack-kcd-skills.md): the bundled `/ship` and `/steward` cover most of it.

## A general `verify` skill rather than one per repo

The thread shows a `verify` skill written for one program and kept in its repo. Ours is general and installed for every repo, because nearly all of my repos already keep their launch commands in `AGENTS.md` and `docs/setup.md`; a recipe per repo would be a second home for them.

What the name does, from the [skills docs](https://code.claude.com/docs/en/skills):

- **Claude Code runs it before commits.** With a personal or project skill named `verify`, its commit instructions say to run it right before each commit, except for docs and tests. Plugin skills don't count.
- **It hides others.** A personal skill wins over the bundled one and over a project's own `verify`, so the skill reads the project's file first.
- **Codex sees only the name.** Since 0.176.0 its skill list leaves out descriptions by default (`omit_skill_descriptions`, on in 0.180.0), so no description triggers anything there. To get them back, set it to `false` under `[features]` in `~/.codex/config.toml`.

### Trial

Single runs of `claude -p` on Opus 5.6 in throwaway repos, with the skill as a project skill. Four of the seven changes and the README fix ran on a shorter draft with a similar description:

| Case | Loaded | What happened |
|---|---|---|
| Seven behaviour changes (CLI flags, an API filter, a bot's message, a report's order), one with no commit asked for | 7 of 7 | ran the program each time |
| A README fix, a tests-only change | 0 of 2 | committed without it |
| Two of the CLI changes, no `verify` skill | | wrote and ran unit tests only |

- **Traps passed:** a worktree without its gitignored data (it used the main checkout's), a server already running from `main` (it started its own on a free port), and a bot whose documented command sends for real (it found the dry run). These three are in the skill's `evals.json`. They weren't run without the skill, so they show that it doesn't get in the way, not what it adds.
- **Routing:** all 136 trigger prompts across the skills load the right one (seven Haiku routers, one run). A first wording took "check my last two commits for bugs before I push" from `review-prs`; the description now names that case.
- **Cost:** the two CLI changes took about 5 seconds and $0.17 more each. A real app with a build costs more.

## Not done

- **A round cap in `address-review-findings`.** Across the latest 40 PRs in each of six repos, `review-prs` ran at most three times on a PR. Six large PRs in one repo had 6 to 23 bot reviews, but those covered only two to four distinct commits, so a cap of three would have changed little.
- **`REVIEW.md` support.** No repo of mine has one, and review rules fit in `AGENTS.md` so far.
- **Sub-agents that hunt for edge cases**, as the thread's `verify` starts: too costly for something that runs before most commits.

## Next

- **Homes for principles in `docs-refactor`:** `docs/PRODUCT.md`, `docs/DESIGN.md` and `docs/threat-model.md`, the path the curated `security-audit` skill reads. Not `SECURITY.md`, which GitHub shows as the vulnerability-reporting policy.
- **`/doctor prompt-audit` on the longest skills.** On `address-review-findings` it found a thread count that prints 1 for none, also in `review-prs`, and a line that could keep replies from being posted.
- **Property and old-against-new tests** as something `test-review` looks for.
