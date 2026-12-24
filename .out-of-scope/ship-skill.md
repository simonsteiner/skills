# A "ship it" skill

Proposed in the [tstack note](../docs/research/tstack-kcd-skills.md) of October 2026: one skill that chains `pr-body`, `review-prs` and watching the PR until it can merge, adapted from `full-send` / `full-stop`.

## Why this is out of scope

Claude Code now bundles `/ship` (commit, push, open the PR, review it, follow CI and comments) and `/steward`, and doesn't load a skill of ours named `ship` or `steward` where `/ship` is available. An owned one would re-implement a platform feature and drift from it.

What the bundled ones don't do: they write their own PR text and use `/code-review`, not `pr-body` and `review-prs`, and they don't watch a PR in bypass-permissions mode. Asking for those steps in one sentence covers the first, since each skill is model-invoked, and the harness's own PR watch covers the second.

## Prior requests

- The tstack note's *Next* list, item 3.
