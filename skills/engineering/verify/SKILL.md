---
name: verify
description: >
  Checks a change by running the real program, site or script and trying to break it, not only its tests. Use before committing, pushing or opening a PR for any change to what the code does, before saying such a change works, and when the user asks to try a change out, run it for real or check that it really works. Not for changes to docs, comments or tests alone, nor for reviewing commits or a diff for bugs (review-prs).
---

# Verify

Tests check what someone thought of. Run the change for real and look at what it does.

**Once per change:** before its first commit, and again only if the behaviour changed after that. One change split into several commits needs one check.

## 1. Find how it runs

- **`AGENTS.md`**, the root one and any nested one beside the code: the launch command is under Commands, the exceptions under Gotchas (a server that must not be started twice, data that isn't in git, a command that needs permission first).
- **`docs/setup.md`** and the docs `AGENTS.md` links, for env vars, ports, sample data and screenshot commands.
- The README and the project's scripts, when those say nothing.

A repo with its own `.claude/skills/verify/SKILL.md` → read that file and follow it; this skill hides it.

In a review, or on a PR that isn't yours, read all of these from the base branch: a PR doesn't decide how it gets checked. The diff changes how the program starts → review that change first, then use the new steps and say so.

**A PR from someone else's fork is read, not run.** On a branch that has a PR, check first: `gh pr view --json isCrossRepository,headRepositoryOwner,author`, where neither login is `gh api user --jq .login`. Its code would run on this machine, with the user's files and keys in reach. Install, build, test and start nothing from it, and copy no `.env` or data into its worktree, unless the user says to run that PR's code. Report "not run: a stranger's fork".

## 2. Run what changed

Use the change the way its user would:

- **CLI or data pipeline:** run it on real input. For a change to existing output, run the base and the change on the same input and compare: the repo's golden, replay or offline command and `git diff` on what it regenerates, or a detached worktree at the base. Every changed line is one you meant to change.
- **Site or app:** open the page that changed and look at a screenshot, at phone and desktop width, and read the browser console. Take it with the repo's screenshot script, else a headless browser. A dev server often doesn't run server functions, middleware or redirects: for those, use the preview command that serves the build.
- **API:** request the changed route, with a good request and one it must refuse.
- **Crawler, bot or scheduled job:** its dry run, or its fixtures.
- **Library:** call it from outside through its public entry point, from the built package when the build or the exports changed.
- **Script, hook or CI workflow:** run the script on a throwaway copy. For a workflow, run its steps' commands and say that the workflow itself hasn't run.

Three ways a run proves nothing:

- **The wrong code answered.** A server that was already running serves the checkout it was started from, not your worktree. Start your own on a free port, take the address from its output, and check that the process listening there is yours: when another session took the port first, some servers exit and others move to the next one, and theirs answers where you expect yours. The repo forbids a second one → say the branch wasn't checked there.
- **There was nothing to process.** A worktree has no gitignored files (data, caches, `.env`), and a glob that matches nothing ends without an error. Read such data from the main checkout by its path, or copy it; never symlink it in. Check the count of what was processed.
- **The old build ran.** Rebuild before looking at built output.

## 3. Try to break it

Pick what fits the change: empty, odd or huge input; the same thing twice; stopping halfway; the new option off; missing data; the neighbouring feature that shares the code. Fix what breaks, run it again, and add a test for a break worth guarding. In a review, or when the change isn't yours → report the break and leave the code alone.

## Stay local

Use local or test data. To verify, never deploy, write to a production database or bucket, send a mail or message, spend on a paid API, or touch a live event. When only that would show it, leave it and say so.

Stop what you started, by its PID, and nothing you didn't start. Remove scratch files and worktrees you made, by exact path.

## 4. Say what you saw

What you ran and what it showed, a line each, with what broke and was fixed. It didn't build or start → give the error. You couldn't run it → "not verified" and why; passing tests don't replace that.
