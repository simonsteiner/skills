# A cap on review rounds in `address-review-findings`

Proposed after the Claude Code team's [post on code review](https://claude.dev/blog/solving-code-review-at-anthropic/), which stops after three rounds and has the author reconsider the approach.

## Why this is out of scope

Reviews here already converge. Across the latest 40 PRs in each of six repos (December 2026), `review-prs` ran at most three times on a PR, nearly always once. Six large PRs in one repo had 6 to 23 bot reviews, but those with comments covered only two to four distinct commits, and a cap of three would have cut the last round of two of them. The skill's weighing rule, which defers findings that are real but not this PR's job, is what ends the rounds.

Look again when PRs regularly pass three rounds, counted as distinct commits that drew comments, not as reviews.

## Prior requests

- The [research note](../docs/research/claude-code-team-tips.md) of 24 December 2026.
