---
name: docs-refactor
description: Refactors a repo's docs so each kind of knowledge has exactly one home (README, setup, deployment, .env.example, glossary, ADRs, principles), fixes every claim the code contradicts, and rewrites the agent instructions into a short, high-signal AGENTS.md. Stages the result on a new branch with a report and a PR body.
disable-model-invocation: true
---

# Docs Refactor

Give every kind of knowledge exactly one home, make every doc agree with the code, and cut the agent instructions down to what earns its tokens on every request.

**Trace every line.** Each rule that ends up in `AGENTS.md` comes from an existing doc, the code, or an answer from the user. Never invent a convention: an agent-written instruction file that guesses spreads its mistakes into every later session.

**Work on a branch.** Already on a feature branch → stay there. On the default branch → call the Skill tool with "sync-and-branch" to cut `docs/refactor-docs` first.

---

## Step 1: Inventory

List every doc and every instruction file:

- root `*.md`, `docs/`, READMEs in subfolders, `.env.example`, setup scripts
- `AGENTS.md`, `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` and nested copies in subfolders, `.claude/rules/`
- `GLOSSARY.md`, `GLOSSARY-MAP.md`, `CONTEXT.md`, `docs/adr/`

For each, note who reads it (agent or human), what it repeats from another doc, and what is stale. Check claims against the code, the project manifest or task runner (`package.json`, `pyproject.toml`, `Makefile`, `justfile`, …), the CI config, the git hook config and the deploy config. A command or hook claim copied from an old doc stays unverified until you have checked it, including when it lands in `AGENTS.md`. For a design doc, ADR or README section that describes how the code works, look for four kinds of drift:

- **Missing behaviour**: something the doc describes that the code doesn't do.
- **Incomplete models**: fields, columns or message types the doc specifies that the code's types lack.
- **Shortcuts**: a hardcoded value where the doc describes dynamic logic.
- **Divergent design**: a different pattern, library or component boundary than the doc proposed.

A file, function or field the doc names that doesn't exist is drift too. A major component that no doc mentions goes in the report as a gap; don't write a doc for it unasked. When finding the code a doc describes takes a search, add a link from the doc to the source, so the next check doesn't have to search again.

An ADR records a decision as it was made, so it is never rewritten, not even to add a link: drift in an ADR goes in the report (*Drift in ADRs*). When the code shows the decision itself changed, propose a superseding ADR there (its title and the new decision in a sentence or two), but don't write it: recording that the decision changed is the user's call. A principle (Step 3) that the code contradicts is the owner's to settle: change neither, and ask or report it (*Contradicted principles*). Any other doc that disagrees with the code is a bug: fix the doc and record the claim, the evidence and the fix for the report. When the code looks wrong instead, don't change it; ask.

Also record instructions that contradict each other across files: an agent given both picks one arbitrarily.

---

## Step 2: Glossary

First get to one file:

- Only `CONTEXT.md` exists → `git mv` it to `GLOSSARY.md`.
- Both exist → merge the `CONTEXT.md` terms into `GLOSSARY.md` and `git rm CONTEXT.md`.
- Neither exists → call the Skill tool with "domain-modeling" and build `GLOSSARY.md` from the domain terms the inventory turned up. Write each term you can settle from the docs and code; ask the user only where two words compete for one concept or the code and docs disagree on its meaning.

Then, however `GLOSSARY.md` came about, keep domain terms only: the term, its definition, the words to avoid. Move file paths, function names, env vars and implementation details out. A detail that is a rule goes to `AGENTS.md`; one the code already shows is dropped.

---

## Step 3: One home per kind

Adapt this to what exists. Create a file only when there is content for it.

- **`AGENTS.md`**: rules for changing the code, written in Step 4. Leave one `AGENTS.md` and no `CLAUDE.md` or `.claude/CLAUDE.md` in the root and in every subfolder that has one:
  - No `AGENTS.md` there yet → `git mv` the `CLAUDE.md` (or `.claude/CLAUDE.md`) to `AGENTS.md` and merge the other one into it.
  - `AGENTS.md` already there → merge each `CLAUDE.md` into it, dropping one that only imports `@AGENTS.md`, and `git rm` it.

  Claude Code reads `AGENTS.md` only when no `CLAUDE.md`, `.claude/CLAUDE.md` or `CLAUDE.local.md` sits in the working directory or above it, and a subfolder's `AGENTS.md` only when that subfolder has none of its own. So a leftover nested `CLAUDE.md` hides both. Warn in the report when a `CLAUDE.local.md` exists.
- **`README.md`**: what the project is, a quickstart of at most ten lines, a list of links to the other docs. No setup steps repeated from `docs/setup.md`.
- **`docs/setup.md`**: local setup step by step, configuration options, troubleshooting.
- **`docs/deployment.md`**: operating production; release flow, where secrets live (never their values), scaling. Only if the project deploys somewhere.
- **`.env.example`**: the only annotated list of env vars. Other docs point to it.
- **`GLOSSARY.md`**: from Step 2.
- **`docs/adr/`**: hard-to-reverse decisions with their trade-offs. Keep the existing ones.
- **`docs/PRODUCT.md`**, **`docs/DESIGN.md`**, **`docs/threat-model.md`**: the owner's principles, see below.
- **`docs/reference/`**: external reference material the code is built against (a vendored API spec, reusable queries).

### Principles

A principle settles choices nobody wrote a rule for: with one to read, an agent decides the way the owner would instead of asking or guessing. Three kinds, each only where the project has the matter for it:

- **`docs/PRODUCT.md`** (someone other than its developers uses it): who it's for, what it must do for them, what it deliberately doesn't do, and what wins when two goods conflict ("a wrong time is worse than no time"). Not a feature list, a plan or a spec.
- **`docs/DESIGN.md`** (it has a UI): the look and feel the owner holds to, what a new screen inherits, what never appears. Token values stay in the code; link them.
- **`docs/threat-model.md`** (it takes input from strangers, or holds secrets or other people's data): who can reach what, what must always hold, and which risks are accepted. Without the last, a reviewer flags all of them. Not in a `SECURITY.md`, which GitHub shows as the policy for reporting vulnerabilities: move a threat model found in one here and leave the policy.

**A doc that already does the job is the home**, whatever its name and place: a PRD with goals and non-goals, a `visual-design.md`, a root `DESIGN.md` that a tool reads. Keep it there and link it; move principles scattered over other docs into it. One stated only in an ADR is restated with a link to the ADR, which stays as it is.

**Only the owner can state a principle.** Take them from the docs, the ADRs and the owner's answers. Code shows what was built, not what was wanted, so a pattern in it is a question, never a principle. For a kind the project has the matter for and no doc states, ask the user, all kinds in one round and at most three questions, each with the answer you'd expect from the repo so they can correct it. No answer → create nothing and list it in the report (*Missing principles*). For a missing threat model, the report also offers a draft from the "security-audit" skill, when it's installed.

Each principle has one home. What every task must obey, whatever it touches, and any rule `AGENTS.md` already states goes in `AGENTS.md`; what matters only when its subject is touched ("uploads need a login") stays in its doc, which `AGENTS.md` links. A choice made once, with the options it beat, is an ADR.

### Clean up

- Delete obsolete bootstrap prompts and scratch docs that contradict the code; git history keeps them.
- Leave generated reports and dated historical records alone, even when they mention old file names. The same goes for folders another tool or skill reads and writes, such as `docs/arch-review/`.
- List stray non-config files in the root (exports, dumps, scratch output) in the report with a proposed home; tool config the tools look for in the root stays.
- Update every reference to a renamed or moved file: code comments, CI, lint config, other docs. `git grep` each old path and filename before moving on.

---

## Step 4: Write AGENTS.md

`AGENTS.md` is loaded into context on every request. Write it to [AGENTS-FORMAT.md](AGENTS-FORMAT.md), starting from [assets/agents-template.md](assets/agents-template.md). Sort every candidate rule first:

- **Applies to every task** → `AGENTS.md`.
- **Applies to one directory** → a nested `AGENTS.md` in that directory.
- **A multi-step procedure for one kind of task** → a doc under `docs/` that `AGENTS.md` links with one line on when to read it.
- **Enforced by a linter, formatter or type checker** → nowhere; the tool already says it.
- **Anything else** → dropped. Note each one with a reason for the report.

Mark every hard constraint a hook or a permission deny could enforce. Instructions are context, not enforcement, so the report suggests those as follow-ups.

---

## Step 5: Check

1. Run the repo's formatters and Markdown linters on every changed doc.
2. `git grep` every old path one more time; only historical records may still name it.
3. **Cold read.** Spawn a fresh sub-agent that reads only the new `AGENTS.md`, without opening other files. First it writes, in its own words and in 2-5 sentences, what the project is and how its code is laid out. Then it answers four questions: how to run one test file, where a core concern lives (pick one from the conventions), one thing it must never do, and which doc covers deployment. Compare the paraphrase with the code: a wrong paraphrase means `AGENTS.md` misleads even where every answer is right, and a missing one means its parts don't connect. Fix `AGENTS.md` for a wrong paraphrase and for each answer it gets wrong or can't give. No sub-agent tool → do the cold read yourself from `AGENTS.md` alone, writing the paraphrase before looking at anything else, and say in the report that it wasn't a fresh reader.

---

## Step 6: Stage and report

Stage everything with `git add`; don't commit. Then report:

- **Moved:** what moved where.
- **Deleted:** what, and why.
- **Wrong against the code:** each claim, the evidence, and the fix.
- **Drift in ADRs:** each ADR, what the code does instead, and the superseding ADR proposed where the decision itself changed (proposed, not written).
- **Undocumented:** major components no doc mentions.
- **Missing principles:** each kind the project has the matter for that no doc states and the user didn't answer, with the question.
- **Contradicted principles:** each principle the code breaks, with the evidence and the question.
- **Enforce, don't instruct:** the hard constraints a hook or a permission deny could enforce.
- **Commits:** a proposed split: the bare `git mv` of each instruction file first, so git still sees the rename after the rewrite, then the one-home moves, then the glossary.
- **Warnings:** a `CLAUDE.local.md` that hides `AGENTS.md`, contradictions you couldn't settle, questions still open.

Call the Skill tool with "pr-body" and draft the PR body as a refactor. Put everything dropped from the agent instructions under `## Not done`, one line each with its reason, so the user can restore a rule once an agent gets it wrong twice. Print the draft at the end of the report.
