# Own one general `verify` skill, under the bundled skill's name

## Context

Agents proved a change with tests, lint and type checks, and almost never ran the program. Claude Code has a bundled `/verify` and `/run` for that, but neither was loaded once in 35 days of sessions ([research note](../research/claude-code-team-tips.md)).

Options:

1. **The bundled `/verify`, with a recipe per repo.** `/run-skill-generator` writes the launch steps into each repo's `.claude/skills/`. My repos already keep those steps in `AGENTS.md` and `docs/setup.md`, so a recipe would be a second home for them, and Codex has no bundled skill to read it.
2. **A `verify` skill written per repo**, as the Claude Code team does for its CLI. The same second home, times every repo.
3. **One general skill under a name of its own.** It hides nothing, but Claude Code's instruction to run a check before each commit looks for a skill named `verify` or `simplify`, and Codex, which by default lists skills by name only, would have to guess.
4. **One general skill named `verify`.**

## Decision

**Option 4: own `skills/engineering/verify/`, model-invoked.** It finds the launch steps in the repo's `AGENTS.md` and `docs/setup.md`, says what to run per kind of project, names the runs that prove nothing, and stays off live services. `pr-body`, `review-prs` and `address-review-findings` call it.

- **It reads a repo's own `verify` skill first**, because a personal skill hides a project's skill of the same name. In a review it reads the launch steps from the base branch, so a PR can't decide how it gets checked; steps the PR itself changes are reviewed first and then used.
- **No sub-agents to hunt for edge cases**, unlike the team's own skill: it runs before most commits, and that would cost too much.

## Consequences

- **The bundled `/verify` is gone** wherever this one is installed as a personal or project skill, and with it the recipe it records for itself. A plugin install is namespaced, so there both exist and Claude Code's instruction before commits doesn't apply.
- **A repo's launch steps have to be right in its docs.** Where they're missing, each session finds them again; `docs-refactor` is what puts them there.
- **Installing `pr-body` alone** leaves its call to the bundled skill, which may write a recipe into the repo.
- **Look again** if Claude Code stops keying its instruction to the name, or if the bundled skill reads `AGENTS.md` for the launch steps.
