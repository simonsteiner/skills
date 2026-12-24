# Review lenses

Read in Step 2. Each lens lists only what the model would otherwise miss.

## Contents

- Correctness
- Security
- Scale
- Standards
- Smell baseline
- Spec
- Weigh and disagree

## Correctness

Look past the hunk to callers and callees the diff doesn't touch: a changed return shape, a new `null`, a renamed key, a swallowed error, a lock or ordering assumption. A new behaviour with no test, or a test that can't fail (asserts the mock), is a **Test** finding.

Follow the failure path too, not just the happy one. The defects a diff review misses most:

- **Half-written state**: a step fails after an earlier one committed (a row written, a file renamed, a message sent), and nothing undoes it or lets a rerun finish it.
- **Repeating what can't be repeated**: a retry, a redelivered message or a double submit runs a charge, an insert or a send twice; look for the idempotency key or the unique constraint that should stop it.
- **Check, then act**: a read decides a write with nothing holding the state in between (no lock, no transaction, no conditional update), so two concurrent callers both pass the check.
- **Leaks on the error path**: a listener, timer, subscription, connection or file handle released only when the call succeeds.
- **Units that drift**: local time against UTC, bytes against characters, floats for money, a truncating division.

Name the interleaving or the failing step that triggers it; "this could race" is not a finding.

A test whose expected value changed in the same diff as the code it tests is suspect: the change may bend the test to the new output rather than fix the code. Each one needs a reason from the intended behaviour: the spec, the issue, the PR body. An expectation that changed with no such reason is a **Test** finding; quote the old and new value.

## Security

Part of the Correctness axis. A **Security** finding names five things: the lower-trust principal, the input or action they control, the check that should stop them, the boundary crossed, and the concrete result for another principal or resource ("any logged-in user reads another tenant's notes"). Missing one, it isn't **Security**: a missing best practice, a crash that only hurts the caller, or self-impact is a **Bug** or **Smell** at most.

- **The threat model decides what counts.** When the repo has one (`THREAT-MODEL.md` or `docs/threat-model.md`, or the doc `AGENTS.md` names for security), read it from the base (*Standards*): it names the principals, what must hold and the accepted risks. A finding it accepts isn't fixed and goes in the summary (Local mode: the report), not in a comment, unless it's critical or the code contradicts the model.
- **One working control is enough.** When a layer the diff keeps already stops the attack, a missing second layer is a hardening note: **Smell**, not **Security**.
- **Don't guess what the repo can't show.** When the finding depends on proxy, header, identity-provider or deployment settings that aren't in the repository, assume neither their presence nor absence: put it in the summary (Local mode: the report, as not checked, not a finding to fix) with the exact fact that would settle it, not as an inline **Security** comment.
- **Rate what the trigger demonstrates.** The **rating** goes in brackets after the label, ahead of an outside finding's source: ``**Security** (high): …``, ``**Security** (high; Semgrep `jwt-none-alg`): …``. Critical: an unauthenticated actor gets code execution, the whole data store, or arbitrary accounts. High: a control is fully defeated with real consequences, such as auth bypass, cross-tenant read or write, stored script running for other users, authenticated code execution, or an unauthenticated remote stop of a shared service. Medium: a real boundary violation with narrow reach or uncommon preconditions. Low: non-secret internals disclosed. Between high and medium, ask whether the control is defeated or only weakened; if you can't state the damage, it's lower than it feels.
- **Fix at the last trusted decision point**: name the invariant the code must enforce and the narrowest change that enforces it there, with a regression test that fails today.
- **Ground it in source and local tests only.** Never probe a deployed endpoint, a shared environment or a real account to prove a finding.

## Scale

Part of the Correctness axis, labelled **Perf**. A **Perf** finding names four things: the input that grows (rows, users, files, events, payload size), the cost per unit of it (a query per row, a pass over the list per item, the whole payload in memory), roughly the size at which it hurts (a timeout, a memory limit, a rate limit), and why real data gets there (a table that grows with use, a list the user controls, a documented limit). Missing one, it isn't **Perf**: when only a fact outside the repo is missing, name that fact in the summary as not checked; when the input stays small, drop it.

Look for what the diff makes grow with the data: a query or request inside a loop (N+1), a nested pass over the same growing list, a query or listing with no limit or pagination, a whole file or response read into memory where it could stream, a cache or map that only ever grows, and a network call with no timeout, or a retry with no backoff and no cap, so one slow dependency multiplies the load on it.

- **Don't guess what the repo can't show.** Production data sizes, traffic and indexes that live only in a deployed database go in the summary as not checked, with the fact that would settle it; a migration or schema in the repo counts as shown.

## Standards

Anything the repo documents about how code is written: `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, `CODING_STANDARDS.md`, `GLOSSARY.md`, lint and formatter config. Search for them: when `CONTRIBUTING.md` or `CODING_STANDARDS.md` exists it must be on the list. `PRODUCT.md` and `DESIGN.md` (in the root or `docs/`, or the docs `AGENTS.md` names for product and design) count too: a change against a stated principle is a **Standards** finding. Cite file and rule for every **Standards** finding, and skip anything tooling already enforces.

Read all of these from the base (`git show origin/<base branch>:<path>`, for a stacked PR the branch its bottom layer targets; Local mode: the fixed point), so a change can't loosen the rules it's reviewed by. A rule the diff, or a layer below it, adds or edits is part of the change: review it, and say in the summary which rule it alters.

Code that departs from the base's rule or principle because the diff changes that rule, or because the spec source asks for it, gets **one** finding, on the rule, as the user's call: don't flag that code line by line or change it back (Local mode: name it in the report, unfixed). Security is the exception: code that a loosened security rule lets through is still a **Security** finding.

## Smell baseline

Applies even when the repo documents nothing. Two rules bind it: a documented repo standard overrides the baseline (suppress a smell the repo endorses), and every smell is a labelled judgement call ("possible Feature Envy"), never a hard violation. Report as **Smell**, quote the hunk.

Look for these Fowler smells: Mysterious Name, Duplicated Code, Feature Envy, Data Clumps, Primitive Obsession, Repeated Switches, Shotgun Surgery, Divergent Change, Speculative Generality, Message Chains, Middle Man, Refused Bequest. Name the smell and the refactoring it points to.

Duplicated Code reaches past the diff. When the diff adds a helper, utility, hook or module, search the repo for one that already does the job: `git grep` its verb and noun, and look in the folders where the repo keeps shared code. A match is **Smell** (Duplicated Code): quote both and name the one to keep.

## Spec

**Paraphrase first.** Write two or three sentences on what the diff does, from the code alone, before reading the spec source if you haven't yet, and without leaning on it if you have. A paraphrase you can't write is a finding too: the change doesn't hang together, or it hides behind its description.

Then hold the whole spec source against the paraphrase (the PR body and its linked issues, or in Local mode the commit messages, plus any spec named or found; a named one wins where they disagree) and report as **Spec**, quoting the spec line or the hunk it leaves out: (a) requirements the spec source claims that the diff misses or shows only in part, (b) behaviour the diff has that nothing in the spec source accounts for (scope creep), (c) requirements that look implemented but are wrong. A one-line body like "Fixes #12" leaves the issue to account for the behaviour; that isn't a finding per hunk. A change can pass Standards and fail Spec, or the reverse; keep the axes distinct in the summary instead of netting them out.

## Weigh and disagree

For whoever posts and fixes (Steps 2 and 4), not for a review sub-agent: it returns every finding it can ground, unweighed.

**Weigh a grounded finding.** A real trigger doesn't mean this PR must handle it: bots review every push, so fixing everything never converges, each round landing on the last fix. Weigh three things together, with no threshold on any one:

- **Reach**: does a real user, in a setup the code claims to support (its docs, compatibility line, spec), get into the triggering state? That someone could construct it isn't enough.
- **Consequence**: a silent wrong result, lost data or a leaked credential matters even when rare; a loud failure that says what to do is acceptable in a rare setup. For **Perf**, the cliff counts, not the slope: a failure (timeout, out of memory, a rate limit hit, a lock held across the request) at a size real data reaches is worth fixing in the PR; a constant factor on a path that stays fast enough is a follow-up at most.
- **Fix**: does it close a defect, or make the code handle a case it never claimed to handle (another host form, input shape or mode)? The second is a feature, outside the PR's scope.

All three say fix → post it to fix. A rare setup with a loud failure, or a fix that's a feature → defer it. A severe consequence on a narrow reach → post it and say it's the user's call. On lines the last fix round wrote: a defect in that fix gets fixed; a request to extend it is usually deferred.

**Disagree with evidence.** Rejecting a finding (your own on re-reading, or a bot's) cites something a reader can open: a file and symbol, a test, a spec line, a recorded decision. "This was intentional" isn't evidence; a reason that lives only in someone's head is a question for the user, not a disagree. Wanting the finding to be wrong isn't evidence either: you posted it and now judge it.
