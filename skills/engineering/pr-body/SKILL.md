---
name: pr-body
description: >
  Writes a pull request's title and body, shaped by the kind of change: a fix shows before → after, a feature shows it working, a refactor shows nothing changed, a chore stays a few lines. Use before every `gh pr create`, even for a PR that seems too small to need it, when the user says "open a PR", "commit and open a PR", "push and open a PR" or "open it as a stacked PR", when opening a PR is the last step of a bigger ask, and when another workflow reaches its open-a-PR step. Also use when writing, rewriting or updating a PR description. Not for reading, reviewing or merging an existing PR.
compatibility: Requires an authenticated gh CLI; updating a body also needs jq.
---

# PR Body

The kind of change decides what the body proves. One skeleton, with the Evidence section swapped per kind, and no sections the change doesn't need.

Skip preambles beyond the context line, keep prose brief, and use the domain language from `GLOSSARY.md` when the repo has one.

---

## Before writing

- **Read the diff, not the conversation.** `git diff origin/<base>...HEAD --stat` after a fetch, plus `git diff --cached --stat` when the work is staged but not committed; then the diff itself: the Summary describes what the branch changes, and the conversation only supplies the why. A file in the diff that nobody discussed this session may be leftover work; name it to the user and ask whether it belongs, before writing around it.
- **Never invent the why.** It comes from a linked card or issue, or from what the user said. When neither says why, ask one question rather than infer a motive from the diff.
- **Nobody to ask?** When a calling workflow runs hands-off, its brief or card stands in for the discussion: list a file it doesn't cover under `## Not done` as possibly unrelated, and leave out a why it doesn't give, instead of stopping to ask.
- **Public repo?** `gh repo view --json visibility --jq .visibility`. On `PUBLIC`, the title, body, branch name and commit messages are readable by anyone and stay cached after a force-push or a closed PR. Keep out internal URLs (dashboards, wikis, private trackers), internal names and codenames, and customer names or IDs; say it in terms an outside contributor would follow. If a commit message or the branch name already carries one, tell the user; once it's pushed, rewriting it is their call.

---

## Pick the kind

From the PR's Conventional Commit type, or what dominates the diff when commits mix:

| Kind | Types | Evidence proves |
|---|---|---|
| **Fix** | `fix`, `perf` | the same input goes from wrong to right |
| **Feature** | `feat` | it works, on a real run |
| **Refactor** | `refactor` | nothing changed that shouldn't have |
| **Small** | `docs`, `chore`, `build`, `ci`, `style`, `test`, deps bumps | none |

A refactor that also fixes a bug is a refactor with a before → after for that bug. A feature that also fixes one is a feature with a before → after line for it.

---

## Small: no template

Two to five lines: what changed and why, a diff sketch if the change is a value (a version, a description, a config key), and the one check that applies. No headings, no Merge Danger.

````markdown
Aligns the PyPI summary with the GitHub description; takes effect with the next release.

```diff
-description = "Python implementation of XCTrack's task format"
+description = "Python library & CLI for XCTrack .xctsk competition tasks: …"
```

`tomllib` reads the new value on this branch.
````

---

## Fix, feature, refactor

```markdown
<Context line, only what applies: Implements [card](…) / closes #N. Stacked on #N; retarget to X once it merges.>
<Why, 1-2 sentences; only when no linked card or issue already says it.>

## Summary

<diagram, diff sketch, or tree; each decision's reason next to it>

## Evidence

<per kind, below>

**Checks:** <one line: suite count, lint, types, build>

## Merge Danger

<one line, or the two bullets below>

<optional sections, only when they apply>
```

### Summary

Pick the smallest view that makes the change clear, and put each decision's reason right next to it ("150 m: 99.9 % of flying fixes read above 89 m under the ground"). Thresholds, constants and rejected options are explained here, not in Evidence.

- **Call tree** for runtime control flow, **file tree** for a new module or a broad move, **component tree** for UI structure, **pseudocode** for an algorithm, **Mermaid** for interaction between parts.
- **`diff`** when the point is what changes and the surrounding shape already exists. Match the diff to the topic (a call tree, a file tree, a signature, a state machine) not just the source code.
- **A whole block** when most of it is new or the reader needs a copyable target shape.
- Keep only the calls, files, states and boundaries the reader needs. Usually one view, sometimes two; rarely more.

**Fix:** a bug with a story may use story headings in place of `## Summary`: the symptom as observed (`## Day 3, 19:12: a walk read as a 4 min flight`), then `## Fix: <the rule>`. Evidence and Merge Danger follow as usual.

**Feature:** after the view, the key decisions as bullets, each with its reason. Name the alternative not taken when a reviewer would ask about it ("a second backend rather than a flag, because …").

### Evidence

Screenshots for visual changes, when the environment can take them; call the Skill tool with "attach-media" to embed local captures. Otherwise execution: commands, outputs, tests, measurements. Never a vague "tested locally".

For a fix, feature or refactor, use what running the change showed in this session. It hasn't been run since the behaviour last changed → call the Skill tool with "verify" first, but only when the checkout is at the PR's head: anywhere else it would check other code. A break it finds is fixed and committed before the body is written when the change is yours, else reported to the user. Rewriting the body of an existing PR → start no new run unless asked: keep the evidence that still holds, replace what a run in this session showed differently, and mark what later commits outdated as not verified. What wasn't run goes in as not verified, with the reason.

**Fix: before → after**, the same input both times:

```markdown
- **Before** (on <base>): <exact input> → <wrong output, error, or failing test>
  **After:** <same input> → <right output>
- **Effect on real data:** <what else moved when re-run, with numbers; "nothing else changed" is evidence too>
- **New test:** `<name>`, fails on the base.
```

**Feature: shown working.** No "before": the feature didn't exist, and `invalid choice: 'fcw'` proves nothing.

```markdown
- **Run:** <a real end-to-end run: command, output trimmed to what matters, or a screenshot>
- **Measured:** <quality, speed, cost against the baseline or the alternative, as a table when there are several>
- **Tests:** what they cover, as a short list.
```

**Refactor: unchanged.**

```markdown
- **Unchanged:** <golden outputs / re-export / snapshot> byte-identical to the base (<how it was compared>).
- **Behaviour changes on purpose:** <none, or before → after per change>
```

**Checks** is one line under Evidence (`uv run pytest` 307 passed; ruff, mypy clean). Don't spread suite output across the section.

### Merge Danger

Trivial, one line:

```markdown
## Merge Danger

Reverts cleanly · blast radius: none; no export key or value changes.
```

Otherwise two bullets:

```markdown
## Merge Danger

- **Doesn't revert:** <what a revert leaves behind (a published release, synced calendar events, written data, a created job, a cache) or "nothing">
- **Blast radius:** <none | repo-internal | site users | library consumers | production data>: <what could break, and for whom>
```

Pick the blast radius from that fixed scale so it compares across PRs; the specifics go after the dash. For a feature, say what it now costs or depends on to run: an external service, VRAM, a scheduled job, a new secret.

### Optional sections

Add each only when it applies, after Merge Danger:

- **`## For consumers`**: a library's API or behaviour change, in the words the changelog will use.
- **`## After merge`**: deploy notes and exact commands, run from where.
- **`## Not done`**: what was dropped and why, follow-ups, and anything needed before the feature takes real work. New findings the work turned up go here, not in Evidence.

---

## Title

PR titles usually become the squash commit's subject, so follow the repo's title convention: Conventional Commits when its history uses them; check the last few merged PRs. Within that, say why the change matters, not how it was done:

- ❌ `perf(server): negotiate permessage-deflate on the websocket`
- ✅ `perf(server): cut websocket frame size by 70% with compression`

---

## Before handing it over

- The first screen tells a reviewer what changed and why, without scrolling.
- Every Evidence line is something that was actually run or measured.
- Nothing is left in angle brackets, and no section is there just because the template has it.
- Open it ready for review, not as a draft, unless the user asked for a draft: review bots skip drafts.
- **Updating an existing PR's body:** write the whole new body to a file, then run [scripts/set-body.sh](scripts/set-body.sh) `<n> <file>` from the repo's checkout (or with `GH_REPO=<owner>/<repo>`), never a hand-built `gh pr edit --body-file` or `gh api -X PATCH`. The one exception is an update that uploads captures with `--attach`, which the script can't do: that one goes through attach-media: call the Skill tool with "attach-media", fetch the current body as its *Existing body* bullet says, then send with its `gh pr edit --body-file … --attach`. An edit built from a read that failed (`gh pr view` run outside the repo prints nothing) sends an empty body and erases the description; the script refuses an empty file, a body it can't read, and a file under half the current length (`--shrink` when that's meant), sends through REST, and reads the body back. Exit 1: nothing sent. Exit 2: it may have been sent; check the PR before retrying.
- `gh pr create` goes through GraphQL. If it fails on GraphQL's rate limit, the REST limit is separate: write the body to a file and use `gh api repos/{owner}/{repo}/pulls -f title=<title> -f head=<branch> -f base=<base> -F body=@<file>`.
- Every `#N` is a link you meant: GitHub turns `#3` in prose ("the #3 cause") into a link to issue 3. Rephrase, or escape it as `\#3`.

See [CREDITS.md](CREDITS.md) for the upstream skills this adapts.
