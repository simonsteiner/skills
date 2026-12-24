---
name: review-prs
compatibility: Requires git and jq (and curl for the public SonarCloud fallback), plus an authenticated gh CLI for GitHub or the az CLI with the azure-devops extension for Azure DevOps.
description: >
  Code-reviews pull requests on GitHub or Azure DevOps, then comments the findings inline, fixes them and resolves the threads. Covers open PRs that no human has reviewed yet or that changed a lot since their last review, a PR or stack the user names, and a local diff since a commit, branch or tag. Use when the user wants PRs, a branch or a stack reviewed, says nothing has reviewed their PRs (a bot review such as CodeRabbit or Copilot doesn't count), asks to "review since" a ref, or wants findings commented and fixed in one pass. Not for working through comments a reviewer already left (address-review-findings).
---

# Review PRs

Review what nobody has looked at, leave the findings where the author will see them, then fix what's real. Two modes share one review:

- **PR mode** (default): PRs on the repo's forge: find, review, comment, fix, resolve.
- **Local mode**: a fixed point is given ("review since `main`", or another skill passes one) and no PR is involved: review `git diff <fixed-point>...HEAD`, fix directly, skip Steps 0, 1 and 3. No forge needed.

**Run hands-off** and report at the end. What keeps that safe: comments only go on lines the diff touches, only findings verified against the code are posted, and a thread resolves only when a fix landed for it, or when it's a bot's that is deferred or stale, with the reason in a reply.

## Step 0: Pick the forge (PR mode)

The workflow below is the same on every forge; the commands differ. Run [scripts/forge.sh](scripts/forge.sh) from the repo under review. It reads `origin` only (never `GH_REPO` or an `upstream` remote) and prints one tab-separated line whose first word picks the forge guide:

- `github <owner>/<repo>` → read [forges/github.md](forges/github.md): `gh`, with the bundled [scripts/post-review.sh](scripts/post-review.sh), [scripts/outside-findings.sh](scripts/outside-findings.sh), [scripts/review-threads.sh](scripts/review-threads.sh), [scripts/note-fixes.sh](scripts/note-fixes.sh) and [scripts/changed-since.sh](scripts/changed-since.sh).
- `azure-devops <org> <project> <repo>` → read [forges/azure-devops.md](forges/azure-devops.md): `az repos` and `az devops invoke`; of the scripts, only `changed-since.sh` and `sonar-issues.sh`, and not yet run against a real organization.
- `unsupported <host>` (GitLab, Bitbucket, Gitea), or an error for a missing `origin` → PR mode isn't supported: say so, offer Local mode against the PR's target branch, and stop.

Read the guide before Step 1 and take every command from it; "(forge guide)" below points at one of its sections. Do its *Setup* first. Terms below are GitHub's.

## Gotchas

- **A bot's review is not a review.** CodeRabbit, Copilot, Sonar's bot, and any other automated reviewer leave input for Step 2, never a reason to skip a PR: they don't run the repo's checks, read the spec, or follow callers outside the hunk. A review that only reports its own failure ("Copilot encountered an error…", a rate-limit notice) is input of nothing. A reply in an existing thread isn't a review either, even where the forge files it as one. Only a human's review counts as real; an empty human approval counts too (*List PRs*, forge guide).
- **The review posts under the user's account**, so it only ever comments: never approve, request changes, or vote.
- A stack layer's diff is against its **base branch**, not the default branch; otherwise every layer repeats the ones below it.
- The main checkout may be switched by another session mid-run, so never switch it: read a PR from its diff, `git show <head-oid>:<path>`, or a worktree you created (Step 2).
- Shell variables don't survive between tool calls. Write a path `mktemp` printed into every later command literally, never `$wt`: an empty `$wt` makes `cd "$wt"` a silent no-op in the main checkout.
- Delete only exact paths you created (a worktree and the `mktemp -d` folder around it, `mktemp` scratch files). Never by pattern (not `/tmp/tmp.*`, not a loop over `git worktree list` matching a prefix): parallel reviewers and other sessions keep theirs there.
- A fresh worktree has no gitignored inputs (`.env`, `node_modules`, data) and a running dev server serves the main checkout. Install or copy what a check needs, never symlink it in, or name the check as not run. Never `git stash` to compare before and after: the stash is shared by every worktree.
- Don't pipe a command whose exit status matters (`git`, `gh`, `az`, this skill's scripts) into `| tail`, `| head` or `| wc -l`: the pipe reports the last command's status, so a failure reads as success or as "0 threads". Capture first, then trim or count: `out="$(<command>)" && printf '%s' "$out" | awk 'END { print NR }'`, which prints 0 for empty output where `printf '%s\n' | wc -l` prints 1.
- When a PR under review changes this skill, the installed skill may be a link into that repo, so its text and scripts change as fixes land mid-run. Read this skill's files at the start and run its scripts from a copy, using the path it prints: `d="$(mktemp -d)" && cp -r <skill-dir>/scripts "$d" && echo "$d/scripts"`.
- **A PR from someone else's fork is read, not run** (*Read a PR*, forge guide, says how to tell). Its code would run on this machine, with the user's files and keys in reach. A checkout alone can do it: a `post-checkout` hook the PR adds runs when `core.hooksPath` is a tracked folder, which is why the commands that check out a PR switch hooks off; keep that. No install, build, checks, hooks or "verify", and nothing gitignored copied into its worktree, unless the user says to run that PR's code; being asked to review it isn't that. Take test results from its CI, say in the summary that the change wasn't run, post the findings and skip Step 4 for it: a fix would run its tests and hooks.
- A command a guard or sandbox refuses stays refused. Don't re-run it through a script file or another wrapper; split it as the error asks, or skip it and say so in the report.

---

## Step 1: Find what needs a review (PR mode)

**PRs the user names (`#12 #15`, "the stack") are reviewed, whatever their review state**: being called on a PR is the request. A recent real review only narrows a named PR to a re-review of what changed since (Step 2); with nothing changed since, review the whole PR again. Otherwise the set depends on where the call sits in the thread:

- **First message of the thread**: the call opens the thread, and the thread hasn't created or pushed to a PR yet → all open PRs: list them and filter as below, whatever branch the thread is on and whatever PRs are linked to it. Link each PR you review to the thread (`link_pull_request`, when it takes the PR's URL), so a later call in this thread finds them as its own work.
- ***continue* after a run the cap cut short** → the PRs that run's report listed as waiting, filtered and capped like a listing, not the thread's linked PRs.
- **Partway through a thread**: anything else, including a first message that opened a PR before calling this skill → the thread's own work only: its open linked PRs, else its branch's open PR, else its branch's commits in Local mode, else nothing. Read [THREADS.md](THREADS.md) (*The thread's own work*) for how to find them and the line that opens the report.

From the listing, a PR **needs a review** when either holds:

- **No real review**: no human review or human inline comment (Gotchas); bot threads don't count, however many.
- **Enough changed since the last real one**: count what the PR itself changed after the reviewed commit, which is the head of the `Range:` line in the newest review-prs summary, else the newest real review's commit (*List PRs*, forge guide). About 30+ changed lines of code (not docs, lockfiles, formatting), or a new file, counts. Typo fixes and no-op rebases don't. Commits the summary's `Fixed:` line lists don't count toward it (they answer that review), but when a re-review runs, its range still starts at the reviewed commit, so the fixes get reviewed with the rest. What a merge brought in from the PR's base (`main`, or the fixes carried up from a lower layer) isn't this PR's change: leave it out of the count and the re-review.

The set is one PR or many. A PR whose base is another open PR's head branch is **stacked** on it: order each stack base first. Independent PRs have no order. Skip drafts unless asked. Nothing needs a review → say so and stop.

**Two caps keep a run inside the session's budget:**

- **The listing stops at 100.** A listing that returns exactly 100 PRs probably cut some off: open the report with "100+ open PRs; only the 100 newest were considered".
- **A run reviews at most 10 PRs** found by the listing, the oldest first, as they've waited longest. Every layer of a stack counts, a stack ranks by its oldest layer, and it's never split: a stack that would take the run past 10 waits for the next run, unless it's first in line. A PR based on a branch that isn't the default and isn't in the listing may have a parent the listing cut off: look for an open PR from that branch (*List PRs*, forge guide). One found → treat the two as one stack; a draft parent defers the whole stack unless drafts were asked for. None found (a `release` or `develop` target) → the PR is independent. The rest wait for the next run. PRs the user named aren't capped.

Once the set is settled, a generic thread title (one naming no PR and no topic, like "Review Open Pull Requests") gets renamed after it: *Thread title* in [THREADS.md](THREADS.md).

## Step 2: Review each PR

Per PR (stacks bottom-up, independent PRs one at a time), read its diff against its base, and check out its head in a worktree of its own for reading whole files and running checks (*Read a PR*, forge guide). Work in the printed path until the review is posted; *Fix and resolve* (forge guide) says when to remove it.

Local mode: pin `git diff <fixed-point>...HEAD`, confirm the ref resolves and the diff isn't empty before anything else. A generic title gets renamed (*Thread title*, [THREADS.md](THREADS.md)).

Read the changed files whole, run the repo's checks (tests, lint, type check, what CI runs; none of it, nor the change, for someone else's fork: *Gotchas*) and read the PR's checks on the forge (*Read a PR*, forge guide; a failure the diff caused, local or in CI, is a finding in this review, not a follow-up), then read [LENSES.md](LENSES.md) and review on three axes: **Correctness**, **Standards**, **Spec**. On a re-review, review only the PR's own changes in `<reviewed-oid>..<head>` (*List PRs*, forge guide) and read the existing human threads first so you don't repeat one.

**Run the change.** When the diff changes what the code does, call the Skill tool with "verify" in the PR's worktree; in Local mode, in a detached worktree at `HEAD`, so nothing it regenerates lands in the checkout. It only reports here: what breaks is a finding to weigh like any other, and what couldn't be run goes in the summary as not checked. The launch steps come from the base; ones the diff changes are reviewed as part of the diff before the run uses them. Keep the run to a sample: don't regenerate every committed artifact or re-run a whole data pipeline to check outputs; a claim only a re-run could verify goes in the summary as not checked.

**Outside findings (PR mode).** What other tools already flagged on the PR gets fixed in the same pass, so collect it yourself, not through a sub-agent, and only **after** your own review, so it can't anchor it:

Each source's commands are in *Outside findings* (forge guide).

- **CI annotations**: linters, type checkers, CodeQL, anything CI reports inline.
- **Bot reviews**: CodeRabbit, Copilot and the like: their inline threads, and what they put only in a review body or summary comment (CodeRabbit's nitpicks and "outside diff range" comments). A bot's unresolved thread you confirm isn't posted again: name it in the summary ("Confirms CodeRabbit on `src/export.ts:40`", with your severity if it differs) and Step 4 fixes it in its own thread. One you can't ground also goes in the summary, with why, so Step 4 replies rather than fixes. A real one from a review body, or from a thread someone resolved without fixing it, on a diff line becomes your own comment, so Step 4 has an open thread to answer and resolve.
- **SonarQube / SonarCloud**: when the PR's checks or a comment show a Sonar analysis, list its open issues for this PR: the SonarQube MCP tool (`search_sonar_issues_in_projects` with the `pullRequest` key from `list_pull_requests`; the forge guide names that key), else the `sonar` CLI, else, for a public SonarCloud project, `<skill-dir>/scripts/sonar-issues.sh <key> <pr-key>` ([scripts/sonar-issues.sh](scripts/sonar-issues.sh) reads every page, up to the API's 10,000-issue limit, and warns on stderr when it stops short). The project key is in `sonar-project.properties` or the CI config. None reachable → name Sonar as not checked in the summary.
- **Other failed checks** with a reason but no annotation (a coverage gate, a security scanner's comment).

Each one is a candidate finding like your own: verify it, keep it only if the PR introduced it, weigh it as below, and give it the severity it deserves rather than the tool's. One on a line the diff doesn't touch goes in the summary, marked "not for this PR", and isn't fixed here. Don't change an issue's status in SonarQube or dismiss an alert; a fix that lands closes it on the next analysis, and a wrong one is the user's call to dismiss.

**Called partway through a thread** (Step 1) → each PR, or in Local mode the local diff, is reviewed by a fresh sub-agent, even a single one: that thread already knows what the code was *meant* to do and reads the intent into the diff. When verifying its findings, check only that each trigger holds in the code; never drop one because the thread knows what was intended, since code that doesn't do what was intended is the finding. No sub-agent tool → review it yourself, writing the Spec paraphrase from the code before rereading anything the thread said, and say in the report that the review ran in the thread's context. A thread opened for the review reviews in its own context. Several PRs may also be reviewed in parallel by sub-agents. Brief, model and wait for every review sub-agent as *Review sub-agents* in [THREADS.md](THREADS.md) says.

Spec source: the PR's linked issues or work items and its body (Local mode: the commit messages), plus the spec the user or the calling skill named, else a file under `docs/`, `specs/` or `.scratch/` matching the branch. Where they disagree, the named spec wins. None says what the change should do → skip the Spec axis and say so in the summary.

**Verify before you keep a finding.** Open the code and name the input or state that triggers it. Drop what you can't ground, and style opinions the repo doesn't enforce. Then weigh what's left: reach, consequence, and whether the fix closes a defect or adds a feature (*Weigh and disagree*, [LENSES.md](LENSES.md)), for your own findings and outside ones alike. One that's real but deferred goes in the summary as a follow-up, not as a comment to fix, and a bot thread you defer is resolved in Step 4 with the reason. Zero findings is a result; say what you checked. In a stack, a finding goes on the **lowest PR that introduces it**.

## Step 3: Comment (PR mode)

One review per PR, with a summary and inline comments: post the review (forge guide). Each comment is one finding: bold severity (**Bug**, **Security**, **Perf**, **Test**, **Standards**, **Spec**, **Smell**, **Nit**), the problem, the trigger, the fix. A **Security** finding adds its rating in brackets (*Security*, [LENSES.md](LENSES.md)): ``**Security** (high): …``. An outside finding names its source and rule after the severity, behind any rating: ``**Bug** (SonarQube `java:S2259`): …``, ``**Standards** (eslint `no-unused-vars`): …``, ``**Bug** (CodeRabbit nitpick): …``.

The summary leads with the count by severity, then the axes (Spec matched or which source was missing), the checks run, outside findings confirmed or disagreed with, what wasn't checked, and, on a line of its own, the range reviewed (`Range: <base-oid>..<head-oid>`), which *Record fixes* and the next run read. A comment whose line falls outside the diff moves into the summary. Post one PR at a time, after the payload is final.

No findings → still post the summary, so the PR stops reading as unreviewed. Comments are public and can't be unsent; post only what you'd stand behind.

## Step 4: Fix and resolve

**PR mode:** fix every posted finding and every bot thread you confirmed, and reply to the ones you deferred or disagree with: fix and resolve (forge guide). A finding you posted as the user's call (*Weigh and disagree*, [LENSES.md](LENSES.md)) waits for their answer, its thread open. A stack is fixed one layer at a time, bottom-up, each layer's fixes carried up before the next starts; never in parallel. Expect the verdict **fix** nearly every time for what survived Step 2's weighing; if re-reading shows a finding was wrong, reply saying so with evidence a reader can check (*Weigh and disagree*). A thread you disagree with, your own or a bot's, gets a reply with the reason and stays open for the user to close. Once a PR's fixes are pushed, record them in your review summary: a `Fixed: <sha> …` line after its `Range:` line, listing the fix commits (*Record fixes*, forge guide). Then re-read the PR's title and body: a fix that changed what they describe → call the Skill tool with "pr-body" and update both.

**Local mode:** fix each real finding. When the fixes change what the code does, call the Skill tool with "verify" once, after the last of them. Run the repo's checks last, then call the Skill tool with "conventional-commit" to commit.

## Step 5: Report

Per PR: link, the range reviewed (`<base-oid>..<head-oid>`, or `<reviewed-oid>..<head-oid>` on a re-review), findings by severity, bot findings confirmed or disagreed with, what was fixed (commit), what's still open and why. Include the per-thread lines from Step 4; they are the record of what each fix answered. Then a **ready to merge** verdict per PR and per stack: open threads, conflicts, a layer still based on an unmerged branch, and CI read from the forge now (*Ready to merge*, forge guide); never a status you didn't just read. Checks still pending → watch them in the background and report when they finish, or report them as pending; never wait with `sleep`. Before reporting, `git worktree list` shows none of the worktrees you or your delegates created, and the scripts copy's folder is deleted. Name every PR skipped because its review was recent enough. When the cap left PRs unreviewed, end with them and an offer to go on: "14 more PRs need a review: #41, #44, … Say *continue* to review the next 10." A *continue* runs this skill again on those PRs, under the same cap (Step 1). Local mode: findings per axis (a **Security** one with its rating), fixed or not, what wasn't checked with the fact that would settle it, checks run.

Merging is not part of this skill. Don't rewrite history on a branch under review; fixes are new commits.
