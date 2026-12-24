---
"simonsteiner-skills": patch
---

`review-prs` counts only a PR's own commits as changed since its last review, so merging `main` or a lower PR's fixes, or a plain rebase, no longer triggers a re-review. A spec you name now counts alongside the PR's description and wins where they disagree, and in T3 Code pending CI is followed with its PR watch. `arch-review` and `test-review` now review each PR on the strongest model, unless the diff is small, low-risk or tests only, as most of `test-review`'s are: a missed bug can't be recovered later, but these runs get more expensive. Their sub-agents also see when a test, lint or type check failed, which trimming the output used to hide. In a fork checkout, `address-review-findings` fetches a PR from the repo it's on and pushes to the repo its branch is in, where it could fetch another PR with the same number or push a new branch to your fork.
