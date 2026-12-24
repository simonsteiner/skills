# Carry fixes up a stack

Read in Step 4 when the PRs are stacked. Steps are the ones in [SKILL.md](SKILL.md).

Do this before moving to the next PR. Merge each branch into the one stacked on it, bottom-up: merge, not rebase, so reviewers of the upper PRs don't lose their place. Don't push the merge on its own: the upper PR's own fixes go on top of it, and its Step 4 pushes the merge and those fixes together. A merge pushed alone is one more bot review of code the lower PR's review already covered. An upper PR with nothing of its own to fix still pushes the merge, with `push-once.sh` and a count of 1, so the PR above it can merge it as pushed. Each layer pushes once:

```bash
cd <upper PR's worktree path> && git fetch origin && git merge --no-edit "origin/<lower-head>"
```

The upper PR has no worktree yet on its first carry: create it with the Step 0 recipe and reuse it for that PR's own Steps 1-4. Merge the lower layer as pushed (`origin/…`, or `FETCH_HEAD` after `git fetch origin "pull/<lower-n>/head"` when it's a fork's PR), not a local branch another worktree may hold at an older commit.

A conflict here is the upper PR's code meeting the fix: resolve it on the upper branch by editing the conflicted files, keeping both intents (never `git checkout <rev> -- <path>`, which silently drops one side), commit the merge on its own, and run the checks again.

## Merging a stack

Only when the user asked to merge. Retarget the next PR to the default branch (`gh pr edit <next> --base <default>`) **before** merging its base with `--delete-branch`, or GitHub closes the next PR instead of retargeting it.
