# Azure DevOps

**Untested:** this guide has not yet been run against a real Azure DevOps organization. When a command errors or returns something this page doesn't describe, stop and report it rather than guess a fix.

The commands review-prs runs when `forge.sh` prints `azure-devops <org> <project> <repo>`: `origin` is on `dev.azure.com`, `ssh.dev.azure.com` or `*.visualstudio.com`. No script is bundled for this forge's API yet: build each call from this page and check its output.

## Contents

- Setup
- List PRs
- Read a PR
- Outside findings
- Post the review
- Record fixes
- Fix and resolve
- Ready to merge

## Setup

Needs the `az` CLI with the `azure-devops` extension (`az extension show --name azure-devops`), signed in with `az login` or `AZURE_DEVOPS_EXT_PAT`. Check both before listing anything.

Take organization, project and repository from `forge.sh`'s line, already URL-decoded; its fields are tab-separated, since a project or repo name can hold spaces. Pass them on every call; never `az devops configure --defaults`, which changes the user's global config.

Terms in SKILL.md are GitHub's: here a PR's head is its source branch and newest iteration, its base the target branch.

Below, `<scope>` means `--org https://dev.azure.com/<org> --project "<project>"`, and `<thread-route>` means `--org https://dev.azure.com/<org> --area git --api-version 7.1 --route-parameters project="<project>" repositoryId="<repo>" pullRequestId=<id>`. `az devops invoke` returns `{"value": [...]}` for lists. Where it rejects `7.1`, use `7.0`.

## List PRs

```bash
az repos pr list --org https://dev.azure.com/<org> --project "<project>" --repository "<repo>" --status active --top 100 -o json
```

From it: `pullRequestId`, `title`, `createdBy.uniqueName`, `sourceRefName`, `targetRefName` (both `refs/heads/…`), `isDraft`, `reviewers[].vote`, `forkSource` (set on a PR from a fork). The open PR for one branch: add `--source-branch <branch>`. `--top 100` is the listing cap from SKILL.md Step 1.

Threads and iterations per PR:

```bash
az devops invoke <thread-route> --resource pullRequestThreads -o json
az devops invoke <thread-route> --resource pullRequestIterations -o json
```

**The head** (`<head-oid>`) is the newest iteration's `sourceRefCommit.commitId`. Not `lastMergeSourceCommit`: that is the source tip of the last merge calculation and lags a push until the merge is recalculated.

- **Real review**: any of: a non-zero `vote` from a human reviewer; an inline human thread (`threadContext` set, first comment `commentType` `text`, not `isDeleted`) by someone other than the PR's author (a general comment doesn't count); or a review-prs summary (`Range: …`). A human is an author that isn't a bot or service account (CodeRabbit posts under whatever account it was installed with, usually named for it).
- **Reviewed commit**: a review-prs summary names its range (`Range: <base>..<head>`); use that head. Otherwise take the time of the newest real review, meaning the inline thread's `publishedDate`, or for a vote the `system` thread Azure DevOps adds when the vote is cast (`properties.CodeReviewThreadType.$value` `VoteUpdate`; property values come wrapped as `{"$type", "$value"}`), and the iteration that was newest then: its `sourceRefCommit.commitId`. No baseline found → review the whole PR.
- **Changed since**: fetch the head (*Read a PR*), then run `<skill-dir>/scripts/changed-since.sh <reviewed-oid> <head-oid> <target branch>`; in a stack, add the bottom layer's target. It prints the PR's own commits since with the lines each changed, or its patch with `-p`, which is what a re-review reads. It leaves out what a merge brought in from the target. After a rebase, an amend or a force-push it compares the commits then and now instead: `!` is a changed one, `<` a dropped one, `>` a new one, and a plain rebase prints nothing. For the count, leave out the commits the summary's `Fixed:` line lists, also as a `>` with the same subject; a `!` that changes only the commit message; and in a stack, a lower layer's commits. Exit 3 → it can't compare the two: review the whole PR.

A PR whose `targetRefName` is another open PR's `sourceRefName` is stacked on it.

## Read a PR

```bash
git fetch --prune origin
az repos pr show --org https://dev.azure.com/<org> --id <id> -o json            # description, refs, head, mergeStatus
az repos pr work-item list --org https://dev.azure.com/<org> --id <id> -o json  # linked work items: the spec
git diff origin/<target branch>...<head-oid>
tmp="$(mktemp -d)"; git -c core.hooksPath=/dev/null worktree add --quiet --detach "$tmp/pr-<id>" <head-oid> && echo "$tmp/pr-<id>"
```

`az repos pr …` commands that take an `--id` want `--org` only, not `--project`. A PR from a fork (`forkSource` set) that someone else opened is read, not run (SKILL.md, *Gotchas*): compare `createdBy.uniqueName` with `az account show --query user.name -o tsv`, and when that prints nothing, as with a PAT, treat the PR as someone else's. A fork's PR has its head in the fork: `git fetch "<forkSource.repository.remoteUrl>" <head-oid>`. Not the second parent of `refs/pull/<id>/merge`, which is the source tip of the last merge calculation and lags a push. Read a work item with `az boards work-item show --org … --id <n>`. Attachments in the description need auth to download: list them in the summary as not checked.

## Outside findings

- **Policies**: `az repos pr policy list --org … --id <id> -o json`: each evaluation's `status` (`approved`, `rejected`, `running`, `queued`) and `configuration.type.displayName` (Build, Status, Minimum number of reviewers). A `rejected` Build or Status is a failed check.
- **Build issues**: the ADO analogue of check annotations. The PR's builds: `az pipelines runs list <scope> --branch "refs/pull/<id>/merge" --top 5 -o json`. Their errors and warnings, with `data.sourcepath` and `data.linenumber` when the task gave them:

  ```bash
  az devops invoke --org https://dev.azure.com/<org> --area build --resource timeline --api-version 7.1 \
    --route-parameters project="<project>" buildId=<build-id> -o json \
    --query "records[].issues[] | [?type=='error' || type=='warning']"
  ```

- **Bot threads**: from `pullRequestThreads`: threads whose first comment's author is a bot (CodeRabbit, a scanner's service account), `status` `active` or `pending`, with `threadContext.filePath` and `rightFileStart.line`.
- **Sonar**: the PR's key for `pullRequest` is its `pullRequestId`.

## Post the review

ADO has no batched review: each inline comment is its own thread, and nothing is atomic. So:

1. Check every comment's line against `git diff -U0 origin/<target branch>...<head-oid> -- <path>` first; a line outside every hunk goes in the summary instead. ADO would accept it, but the rule holds on every forge.
2. Re-read the head (`pullRequestIterations`) right before posting; a head that moved since the review means the lines may not match, so re-check the new commits before posting.
3. Post each thread from a `mktemp` file, then delete that exact path:

   ```json
   {"comments": [{"parentCommentId": 0, "commentType": 1, "content": "**Bug**: `rows` is undefined when …"}],
    "status": "active",
    "threadContext": {"filePath": "/src/export.ts",
                      "rightFileStart": {"line": 40, "offset": 1}, "rightFileEnd": {"line": 40, "offset": 1}}}
   ```

   ```bash
   az devops invoke <thread-route> --resource pullRequestThreads --http-method POST --in-file <file> -o json
   ```

   `filePath` starts with `/`. A deleted line uses `leftFileStart`/`leftFileEnd` with old-file numbers; a range sets start and end lines.
4. Post the summary last, as a thread with no `threadContext` and `"status": "closed"`; it asks for no action, so it mustn't hold a "resolve all comments" policy open. Its body names `Range: <base-oid>..<head-oid>` so a re-run finds the reviewed commit. Keep the `id` the POST returns: *Record fixes* writes the fix commits into this thread.

Never cast a vote (approve, reject, wait for author): the review runs under the user's account, and a vote is theirs.

A post that fails partway leaves the threads before it posted. Don't re-post them; post the rest and say so in the report.

## Record fixes

Write the fix commits into the summary thread: the one this run posted, by the `id` the POST in step 4 of posting returned (an earlier review's summary also has no `threadContext` and a `Range:` line, so don't look it up by those). Read its first comment's `content`, add or extend a `Fixed: <sha> …` line after the `Range:` line, and send it back:

```bash
# {"content": "<the whole summary, with the Fixed: line>"}
az devops invoke <thread-route> threadId=<summary-thread-id> commentId=1 --resource pullRequestThreadComments --http-method PATCH --in-file <file> -o json
```

## Fix and resolve

address-review-findings works only on GitHub, so do its loop here yourself, with the steps below. Per PR, stacks bottom-up:

1. Remove the review worktree and fix in a fresh one at `<head-oid>`, made as in *Read a PR*: running the change may have left regenerated files in the old one. A layer that already got its fresh worktree from step 5 keeps it: the carried-up merge exists only there. A delegate's worktree and branch go now too: T3 doesn't remove them (THREADS.md, *Worktree*). Each posted finding and each bot thread you confirmed gets a fix, after the weighing in LENSES.md (*Weigh and disagree*), except a finding you posted as the user's call, which waits for their answer. When the fixes change what the code does, call the Skill tool with "verify" once, after the last of them. Then run the repo's checks again.
2. Call the Skill tool with "conventional-commit" to commit. Then push once with `git push origin HEAD:<source branch>`, after the PR's last commit: each push starts another bot review. A PR from a fork (`forkSource` set) pushes to `forkSource.repository.remoteUrl` instead; when that isn't writable, say so, leave its threads open, and stop fixing that PR.
3. Per thread (yours and the bots' you confirmed, deferred or disagree with), reply, and resolve only when a fix landed or for a bot's deferred or stale thread (*stale*: the code is gone and the problem went with it), with the reason in the reply:

   ```bash
   # reply: {"parentCommentId": 1, "commentType": 1, "content": "Fixed in abc1234: …"}
   az devops invoke <thread-route> threadId=<thread-id> --resource pullRequestThreadComments --http-method POST --in-file <file> -o json
   # resolve: {"status": "fixed"} when a fix landed, {"status": "closed"} for a bot's deferred or stale thread
   az devops invoke <thread-route> threadId=<thread-id> --resource pullRequestThreads --http-method PATCH --in-file <file> -o json
   ```

   (`threadId=` joins the other `--route-parameters`.) A thread you disagree with gets a reply and stays `active`, and so do a human's deferred or stale thread and a finding left as the user's call.
4. Record the fix commits (*Record fixes*).
5. In a stack, carry the fixes up before the next layer starts: make the next layer's fresh worktree as in step 1, and merge the layer as pushed into it; merge, not rebase. The carry-up stops below a PR from someone else's fork; say so in the report. Don't push the merge yet: it goes out in that layer's own step 2 push, with its fixes. A layer with nothing to fix pushes the merge alone.
6. Remove the worktree once the PR's fixes are pushed and carried up: `git worktree remove --force <path> && rmdir <its parent>`.

A fix that changed what the PR describes → the "pr-body" skill, then `az repos pr update --org … --id <id> --description "<body>"` and `--title`.

## Ready to merge

`az repos pr show`'s `mergeStatus` is `succeeded` (`conflicts` or `failure` → not ready; `queued` → report as pending), every blocking policy evaluation (`configuration.isBlocking`) `approved` or `notApplicable` (`running`/`queued` → report as pending; a non-blocking one that's `rejected` is worth naming but doesn't block), no `active` or `pending` threads, and the target branch isn't another open PR's source branch. A release or develop branch is a fine target.
