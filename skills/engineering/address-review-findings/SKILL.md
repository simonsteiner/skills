---
name: address-review-findings
compatibility: Requires git, jq and an authenticated gh CLI.
description: >
  Works through the review feedback on GitHub pull requests (one PR, several, or a stack), pulling the unresolved threads, fixing what's real, then replying and resolving. Use when the user wants to address review comments or PR feedback, respond to a reviewer, resolve review threads or conversations, asks what's left on the PR(s), or says the review came back.
---

# Address Review Findings

Turn a PR's review threads into fixes, replies, and resolutions: one decision per thread, none of them silent.

**Run the whole loop hands-off** (read, triage, fix, commit, push, reply, resolve) and report at the end. Nothing here waits for the user. What keeps that safe is what the run refuses to do, not a checkpoint: a thread is only ever resolved when it was actually addressed, and a thread that needs a human keeps itself open by staying open.

**Only asked what's left** ("what's left on PR 41?", "anything still open?") → do Steps 0 to 2 and report the verdicts as Step 5 says, with what you'd do for each. Add what Step 1 skips because it was already answered but is still open: the question or disagreement in it, and who it waits for. Edit, commit, push, reply and resolve nothing; end by offering the run.

The feedback lives on GitHub, so `gh` must be authenticated (`gh auth status`). The thread queries and the push are bundled as scripts; run them from the repo under review by their path in this skill's directory (`<skill-dir>/scripts/…`). Findings a review skill reported in this session without posting them to a PR have no thread: act on those directly. Ones it posted, such as `review-prs` comments, are threads like any other and get their reply.

---

## Step 0: Which PRs

**Pick the repo first.** In a fork checkout, bare `gh` resolves to the upstream repo, and a PR can live there or on the fork. Run `<skill-dir>/scripts/pick-repo.sh` with the PR numbers named, or `--head <the checkout's branch>` when none is: it prints `<n><TAB><repo><TAB><remote>` per PR. Fetch the PR from that `<remote>`: `origin` can be the fork, whose `pull/<n>/head` is another PR or none. Exit 3 (ambiguous, with the candidate URLs) or 4 (not found) names each PR it couldn't place: leave it out and ask in the report which was meant. Exit 1 is a failed `gh` call (a login, the network): fix that and rerun; don't ask which PR was meant. For "the open PRs" or "the stack", run it bare, which prints `<repo><TAB><remote>` lines, and run the mapping below once per repo with `--repo <repo>`. A caller passed a `GH_REPO` → put it in front of the script. Then put `GH_REPO=<repo>` in front of every `gh` command and script call for that PR, and before fixing it check that `gh pr view <n> --json url` names that repo.

No PR named → the one for the current branch. "The open PRs", a list of numbers, or "the stack" → several. Map them first:

```bash
gh pr list --state open --author @me --limit 100 --json number,title,headRefName,headRefOid,baseRefName,isDraft,isCrossRepository
```

Without `--limit`, `gh` stops at 30 without saying so. A list of exactly 100 is probably cut off, so open the report with "100+ open PRs; only the 100 newest were considered".

A PR whose base is another PR's head branch is **stacked** on it. Order the set bottom-up (base first) and run Steps 1-4 once per PR in that order. A fix made low in the stack is still missing from every PR above it until Step 4 carries it up.

Never switch the main checkout: another session may be using it. When the current checkout is already on the PR's branch and clean, work there. Otherwise give the PR a detached worktree at its head, which works even when the branch is checked out in someone else's worktree:

```bash
git fetch --quiet --prune origin && git fetch --quiet <remote> "pull/<n>/head"   # brings a fork's head too
tmp="$(mktemp -d)"; git -c core.hooksPath=/dev/null worktree add --quiet --detach "$tmp/pr-<n>" <headRefOid> && echo "$tmp/pr-<n>"
```

Shell variables don't survive between tool calls, so write the printed path into every later command literally, never `$wt`: an empty variable makes `cd "$wt"` a silent no-op, and the push that follows sends the main checkout's HEAD. Run every command for that PR from that path, and push with `push-once.sh` below to the PR's `<push-remote>`, the repo its head branch is in: `<remote>`, or for a fork's PR (`isCrossRepository`) the remote for that fork, else its URL, SSH or HTTPS like `origin`'s (someone else's fork needs "allow edits by maintainers"). A rejected push (exit 3) means the branch moved: `git fetch <push-remote> <headRefName> && git merge --no-edit FETCH_HEAD`, rerun the checks, and run `push-once.sh` again with the count it names, one higher for that merge. Any other failed push exits 4 (a login, a URL, a hook, a protected branch): fix that and rerun with the same count, without merging. Once the stack's fixes are carried up, `git worktree remove --force <path> && rmdir <its parent>`.

A fresh worktree has no gitignored inputs (`.env`, `node_modules`, data). Install or copy what a check needs (never symlink it in, or the link gets committed) or name the check as not run. A running dev server serves the main checkout, not the worktree.

- **A PR from someone else's fork is read, not run** (`isCrossRepository`, and neither `headRepositoryOwner.login` nor `author.login` is `gh api user --jq .login`). Fixing it runs its tests and hooks on this machine, with the user's files and keys in reach; the checkout above switches hooks off for the same reason. Triage it by reading, change and post nothing, and report the verdicts, unless the user says to run that PR's code. In a stack, the carry-up (Step 4) stops below it; say so in the report.
- **Never `git stash`.** The stash is shared by every worktree; a pop can take another session's work.
- **Delete only exact paths you created** (`mktemp` for scratch files too). Never by pattern: not `rm -rf /tmp/tmp.*`, not a loop over `git worktree list` matching a prefix.
- **Don't pipe a command whose exit status matters (`git`, `gh`, this skill's scripts) into `| tail`, `| head` or `| wc -l`.** The pipe reports the last command's status, so a failure reads as success or as "0 threads". Capture first, then trim or count: `out="$(<command>)" && printf '%s' "$out" | awk 'END { print NR }'`, which prints 0 for empty output where `printf '%s\n' | wc -l` prints 1.
- **Commits run the repo's hooks**, and tests a hook runs inherit `GIT_DIR` and `GIT_INDEX_FILE`; a test that runs `git` can then act on this repo instead of its fixture. Never skip hooks with `--no-verify`.
- **Push each PR once per run**, after its last commit. A bot reviewer such as CodeRabbit reviews every push, and each push it reviews brings back a new round of threads, so two pushes a minute apart cost two bot reviews. Commits never push; once the last one is made, push with [scripts/push-once.sh](scripts/push-once.sh) alone. Before pushing anything, it refuses a bare repo, uncommitted changes to tracked files, an unfinished merge, cherry-pick or revert, a `<start>` that isn't an ancestor of HEAD, and a commit count that's off, listing the commits it found. It names untracked files without refusing: one may be a new file the round forgot to add, so read the list before replying "Fixed in …":

  ```bash
  <skill-dir>/scripts/push-once.sh <start> <commits you made> <headRefName> <push-remote>
  ```

  `<start>` is the PR's head before your work, `<headRefOid>`. `<commits you made>` counts your commits on the PR's branch since then. A carry-up merge (Step 4) counts as one, and the lower layer's commits it brings in don't. A rejected push is the one exception to pushing once (Step 0).
- **When a PR under fix changes this skill**, the installed skill may be a link into that repo, so its scripts change as fixes land. Copy them first and run them from the printed path: `d="$(mktemp -d)" && cp -r <skill-dir>/scripts "$d" && echo "$d/scripts"`; delete that folder with the worktrees.
- **Never rewrite pushed history** (reviewers lose their place), even to remove commits a run pushed by mistake: undo them with `git revert`, or stop and report what landed. Force-push only when the user asks for it, then fix every reply that cites a dropped SHA.

---

## Step 1: Pull the PR and its unresolved threads

```bash
gh pr view <n> --json number,title,url,headRefName,headRefOid,baseRefName,state,reviewDecision,isDraft,isCrossRepository,headRepository,headRepositoryOwner,author
gh pr view <n> --comments   # review summaries and issue comments: the prose around the threads
```

Always pass `<n>`: a detached worktree has no current branch for `gh` to find the PR from.

Inline threads need GraphQL: the REST endpoint doesn't say whether a thread is resolved. Run this skill's script, which pages through every thread and prints the unresolved ones as one JSON object per line:

```bash
<skill-dir>/scripts/unresolved-threads.sh <n>
```

- `bot` says whether a bot opened the thread. Go by it, not by the login: CodeRabbit's is a plain `coderabbitai`. Your own `review-prs` threads count as a person's.
- `id` is the thread ID; it's what replies and resolutions attach to. Keep it with each finding.
- **`line` is null on outdated threads.** Use `originalLine` and `diffHunk` to locate what the reviewer was looking at; the code has moved since.
- Read every comment in a thread, not just the first. A reviewer often answers themselves further down.
- **A finding can sit in a review's body**, with no thread: a line outside the diff can't get one, so `review-prs` and CodeRabbit list it there. Triage it like a thread, and answer it as Step 4 says. Leave out:
  - one that has a thread too, resolved or not (`gh api repos/{owner}/{repo}/pulls/<n>/comments --paginate --jq '.[] | select(.in_reply_to_id == null) | {path, line, body}'` lists every thread's first comment)
  - one the review disagreed with, deferred, didn't check or says isn't for this PR
  - one already answered, by a later comment of yours or by a commit on a `Fixed:` line whose diff fixes it (`git show <sha>`); the line alone doesn't say which finding a commit answered
- If nothing is unresolved, in a thread or a body, say so and move to the next PR (or stop). A stack layer that got a carry-up merge pushes it first (Step 4).
- `commentCount` above the length of `comments` means the thread outgrew one page; open its `url` and read the rest there.
- **`awaitingReviewer: true`** means you already replied last in a thread someone else started; an earlier run left it open on purpose. Skip it unless the reviewer has written since; replying again just stacks duplicates. Threads from your own `review-prs` run are never flagged: skip one whose last comment is already your verdict on it.
- **No real review is not a clean review.** A stacked layer can arrive with zero threads because no reviewer looked at it, and an automated reviewer that failed ("Copilot encountered an error…", a rate-limit notice) looked at nothing either. A bot's review (CodeRabbit, Copilot) is input, not a review: work through its threads like any other, but all of them resolved still isn't a reviewed PR. The script warns on stderr when a PR has no real review, naming the bots when only they reviewed; say so in the report rather than counting the PR as done, and suggest running `review-prs` on it.

---

## Step 2: Triage each thread against the code

Open the file at the referenced line **before** deciding. The comment is a claim about the code, not a fact.

A thread that points at a screenshot or recording (`github.com/user-attachments/…`) is part of the claim: call the Skill tool with "download-media" and look at it before deciding.

| Verdict | Meaning | What follows |
|---------|---------|--------------|
| fix | the reviewer is right | change the code |
| already fixed | a later commit resolved it | verify it really did, then reply with the commit |
| stale | the code is gone and the problem went with it; if the problem moved, triage it where it is now | reply explaining what replaced it; a bot's thread is resolved, a human's stays open |
| needs a decision | a trade-off or a scope question that isn't yours to settle | reply with the question, leave the thread open, keep going |
| deferred | the reviewer is right, but the weighing below says not in this PR | reply with what it fails; a bot's thread is resolved, a human's stays open |
| disagree | the suggestion is wrong or would break something | reply with the reasoning, leave the thread open |

Never convert "disagree" into a silent resolve. An unconvinced reviewer with a closed thread is worse than an open one.

**Disagree with evidence.** A *disagree* cites something the reviewer can open: a file and symbol, a test, a spec line, a recorded decision. "This was intentional" isn't evidence; when the reason lives only in someone's head (a team convention, a call made in a meeting), the verdict is *needs a decision*, not *disagree*. Three more rules:

- **A misreading is a finding.** When the reviewer misread what the code does, their bug claim can be wrong while the code is still unclear: the next reader will misread it the same way. Disagree with the claim, and fix the clarity (a name, a comment, a smaller function) in the same reply.
- **Don't re-grade quietly.** Fix a finding as raised or disagree with it out loud. A fix that only covers a smaller version of the finding, without saying so, is a silent downgrade.
- **The author's wish isn't evidence.** You (or the thread you're in) wrote the code under review. Wanting the reviewer to be wrong doesn't make them wrong; re-read the code as if someone else wrote it.

**Weigh a correct finding before fixing it.** "The reviewer is right" means the trigger is real, not that this PR must handle it. Bots, CodeRabbit above all, review every push, and each fix adds lines for the next round to pick at. Fixing everything therefore never converges: each round's findings get more hypothetical and land more on the last fix. Weigh three things together, with no threshold on any one of them:

- **Reach**: does a real user of this code, in a setup it claims to support, get into the triggering state? The code's docs, compatibility line and spec draw that line, not your guess. That someone could construct the state isn't enough.
- **Consequence**: what happens then? A silent wrong result, lost data or a leaked credential matters even when it's rare. A loud failure that says what to do is acceptable in a rare setup.
- **Fix**: does the fix close a defect, or make the code handle a case it never claimed to handle (another host form, input shape or mode)? The second is a feature, outside the PR's scope.

All three say fix → **fix**. A rare setup with a loud failure, or a fix that's a new feature → **deferred**. A severe consequence on a narrow reach is the user's call → **needs a decision**. A finding on lines the last fix round wrote gets one extra question: is it a defect in that fix (→ fix), or a request to extend it (→ usually deferred)?

A *deferred* reply names the trigger and what it fails, so the reviewer can push back: "Real, but only with a port-443 SSH config, and it stops with `unsupported` rather than acting on the wrong repo. Deferred, not this PR's scope." A bot's thread gets resolved, so the next run doesn't take it up again. A human's thread stays open, since agreeing to defer is theirs to do.

**Write the fixes straight away** and report the verdicts alongside them in Step 5. A verdict is cheaper to overrule from the diff than from a table of intentions. A *needs a decision* thread doesn't stall the run either: put the question in the thread, leave it open, and carry on with the rest.

---

## Step 3: Apply the fixes

- Fix **what the comment is about**, not only the line it hangs on. A comment on one duplicated block usually implicates the others.
- Group into the smallest coherent commits: one concern each, not one commit per thread and not one commit for everything.
- When the PR's fixes change what the code does, call the Skill tool with "verify" once, after the last of them and before the push.
- Then run whatever the repo runs (tests, linters, type checks). A review fix that breaks the build is a worse finding than the one it closed.
- Call the Skill tool with "conventional-commit" to commit, without pushing: Step 4 pushes the PR's commits together. Say what changed and why, referencing the reviewer's point, never a bare "address feedback".
- Stay inside the review's scope: don't refactor what nobody commented on.

---

## Step 4: Push, reply, resolve

These post to a PR other people are watching, and a reply can't be unsent, so write each one as if the reviewer reads it without you there to explain. Then send it; no confirmation step.

Push all of the PR's commits at once (Step 0), then per thread:

```bash
<skill-dir>/scripts/reply-resolve.sh <thread-id> [--resolve] <<'BODY'
Fixed in abc1234: the export now …
BODY
```

`--resolve` only when the thread was actually addressed, or for a bot's *deferred* or *stale* one. The script refuses an empty body, so nothing gets resolved silently.

A reply says what changed and where (the commit SHA or the new symbol name), not "done". Resolve only threads you fixed or proved already fixed, plus a bot's *deferred* or *stale* thread with its reason in the reply. Threads left open are the record of what still needs the reviewer.

**Findings from a review's body** have nothing to reply to or resolve. After the push, answer the ones you triaged in one PR comment, a line each with the verdict and the commit or the reason (`gh pr comment <n> --body-file -`), and give each its line in the report like a thread.

**In a stack, carry the fixes up** before moving to the next PR: merge each branch into the one stacked on it, as [STACKS.md](STACKS.md) says. Read it before pushing the first layer; the upper PR's merge and its own fixes go out in one push.

---

## Step 5: Report

The report is the whole of the user's involvement, so it carries what a checkpoint would have: per PR, one line per thread (reviewer, file, verdict, and the commit or the reason it's still open), then what was left unaddressed and why, and what "verify" couldn't run. List the *deferred* findings together as follow-ups, one line each with the trigger and its thread, so the user can file an issue or overrule the call. Link the pushed commits so any verdict can be overruled from the diff. Name any PR that had no review at all. Before reporting, `git worktree list` shows none of the worktrees you created.

**Every *needs a decision* and *disagree* thread gets spelled out in the report**, not just pointed at; the user should be able to decide without opening GitHub:

> **PR #12 · `src/export.ts:40`: needs a decision**
> The reviewer wants PDF links to expire after 24h; today they never expire.
>
> - **A.** Expire after 24h: matches the reviewer; breaks links already sent by email.
> - **B.** Keep permanent links: current behaviour; the thread stays open.
> - **Recommended: A**, with a one-off note to existing users. [thread](https://github.com/acme/app/pull/12#discussion_r1)

A line like "one thread is waiting on your decision" with no question in it is the report failing at its one job.

Merging is not part of this skill. If the user asked to merge as well, finish the report first, then merge only PRs with no open threads and green checks; for a stack, read *Merging a stack* in [STACKS.md](STACKS.md) first.

---

## Rules of thumb

- One thread, one decision. Never bulk-resolve.
- The reviewer's diagnosis can be wrong while the symptom is real; fix the cause you find, and say so in the reply.
- Two comments that contradict each other are a question for the thread, not a coin flip; ask it there and leave the thread open.
