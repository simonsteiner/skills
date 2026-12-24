# Third-party skills

Skills written by other people that I use but don't own. Nothing here is forked, copied, or vendored: [`skills.json`](./skills.json) is a curated list of *which* upstream skills are worth having and *why*, and [`../scripts/sync-third-party.py`](../scripts/sync-third-party.py) installs them from their own repos via the [skills.sh](https://skills.sh) CLI.

From the repo root:

```bash
./scripts/sync-third-party.py          # install everything below, at the pinned commits
./scripts/sync-third-party.py --check  # compare the manifest against what's installed
./scripts/sync-third-party.py --outdated  # list skills whose upstream folder changed since the pin
./scripts/sync-third-party.py --list   # print the list with the reason for each
```

**Every source is pinned**: its `commit` in `skills.json` is the upstream commit its skills are installed at, and the skills.sh CLI runs at a fixed version, `SKILLS_CLI` in [`third_party.py`](../scripts/tooling/third_party.py). A sync never installs anything newer ([ADR 0013](../docs/adr/0013-pin-curated-skills-and-the-skills-cli.md)). To update a source:

1. Run `--outdated`. It lists the skills whose folder changed since the pin, with a link to the diff.
2. Read the diff of those folders. Look hardest at new scripts, commands the skill tells the agent to run, and anything it downloads. One pin covers every skill in the source.
3. Set the source's `commit` to the full SHA you read up to, not to whatever is latest by then, and commit it.
4. Run the sync, then restart your agents.

Raise `SKILLS_CLI` the same way, to a release that is at least a few days old.

The installer also prints security ratings for each skill. They don't decide whether a pin moves, the diff does; [the ratings so far](../docs/research/skill-security-ratings.md) says what each critical, high and medium one is about and why the skill stays.

A source that fails to install doesn't stop the rest: the sync carries on, links what's installed, then lists what failed and exits 1.

**Run the sync from a plain terminal, not from inside a coding-agent session.** The CLI detects the agent it's running under and installs to that agent alone, so a sync started inside Claude Code updates the store and Claude Code and silently leaves every other agent on its old copy.

A source can override the top-level `agents` list: `cloudflare/skills` is curated into five agents, while the other sources are curated into Claude Code, Codex and Antigravity.

The skills.sh CLI treats Codex, GitHub Copilot, Gemini CLI and Antigravity as "universal" agents: a global install writes only the store, `~/.agents/skills`, and never their own directories. So the sync links each curated skill into `~/.codex/skills`, `~/.copilot/skills`, `~/.gemini/skills` and `~/.gemini/config/skills` itself, for the agents its source lists. A real directory already sitting there is a stale copy from another channel; the sync refuses to replace it, and `--check` says so.

What `--check` reports. The first five rows mean the installs disagree with the manifest and make it exit 1; the rest only report, since another channel's install may be deliberate:

| | |
|---|---|
| `missing` / `conflict` | curated but not installed, or installed from a different repo than the manifest names |
| `pin` | installed at another commit than the one `skills.json` pins, or at the right one without being held there, as installs from before the pins are (`skills update` would move them); run the sync |
| `drift` | an agent missed an update: its directory holds an older copy than the store, a universal agent is missing its link, or holds a stale copy instead of a link (move it aside, then sync) |
| `archived` | a skill the manifest has retired is still installed |
| `invocation` | the installed copy is user-invoked where `skills.json` says model-invoked, or the reverse: upstream flipped it, so update the entry's `invocation` and rebuild the catalog |
| `uncurated` | installed from a remote source but absent from the manifest |
| `unmanaged` | sitting in the store or an agent's directory with nothing managing it: another channel's install, or an upstream deletion left behind |
| `note` | store copies older than what the agents load. The CLI installs new skills straight into the agent directory and never refreshes an old `~/.agents/skills` entry, so these are leftovers, not a failed sync |

Curated skills are installed globally (`~/.agents/skills`), the same store the skills this repo owns land in, so a curated skill's name must never collide with one under [`skills/`](../skills/). The sync script refuses to run if it does.

To add one: find it (`npx skills find`), read what it tells the agent to run, try it without installing (`npx skills use <owner/repo>@<skill>`), then add an entry to `skills.json` with a real reason, its source's `commit` (the full SHA you read), its `path` (its folder in the repo) and its `invocation` (`"user"` if its frontmatter sets `disable-model-invocation: true`, else `"model"`), and run `scripts/build-catalog.py`; the reason's first sentence becomes the line below.

## Curated skills

Generated from [`skills.json`](./skills.json) by `scripts/build-catalog.py`: each source's reason, each curated skill with the first sentence of its reason (`--list` prints them whole), grouped by its `invocation`, and the archived skills with theirs. An archived skill was curated once and retired, or considered and declined in favour of an owned skill; it stays in its source's `archived` list so the decision isn't re-litigated, the sync no longer installs it, and `--check` reports an `archived` line while a copy is still installed (`npx skills remove -g <name>` clears it). Re-curating one is moving its entry back from `archived` to `skills`, and giving its source a `commit` if it has none.

<!-- skill-catalog:start: generated by scripts/build-catalog.py; edit the skills or third-party/skills.json, not this list -->

### [cloudflare/skills](https://github.com/cloudflare/skills)

Cloudflare's own skills for the developer platform. Curated across every agent that already had them; see docs/adr/0003. The repo also ships commands/ and rules/, which only its Claude Code plugin installs; skipped deliberately. Pared to the four in use as of October 2026; the rest are archived. cloudflare and wrangler load only in Cloudflare Pages projects, so a month without loads isn't a reason to archive them.

#### Model-invoked

- **[cloudflare](https://github.com/cloudflare/skills/blob/HEAD/skills/cloudflare/SKILL.md)**: Umbrella platform skill: Workers, storage, AI, networking, security.
- **[wrangler](https://github.com/cloudflare/skills/blob/HEAD/skills/wrangler/SKILL.md)**: Correct CLI syntax for deploys and resource management.
- **[workers-best-practices](https://github.com/cloudflare/skills/blob/HEAD/skills/workers-best-practices/SKILL.md)**: Catches the Workers anti-patterns that bite in production: floating promises, global state, streaming, secrets.
- **[web-perf](https://github.com/cloudflare/skills/blob/HEAD/skills/web-perf/SKILL.md)**: Core Web Vitals and load analysis via Chrome DevTools MCP.

<details>
<summary>Archived (8)</summary>

- **[cf-cli](https://github.com/cloudflare/skills/blob/HEAD/skills/cf-cli/SKILL.md)**: Never curated (considered in December 2026): every Cloudflare project here is on Pages, which cf can't deploy or migrate, and the skill doesn't say so. It recommends cf for all projects and `cf migrate` for Wrangler ones. Curate it once a project runs on Workers with cf.
- **[durable-objects](https://github.com/cloudflare/skills/blob/HEAD/skills/durable-objects/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). The umbrella cloudflare skill still covers the product and points to its docs.
- **[agents-sdk](https://github.com/cloudflare/skills/blob/HEAD/skills/agents-sdk/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). The umbrella cloudflare skill still covers the product and points to its docs.
- **[sandbox-stable](https://github.com/cloudflare/skills/blob/HEAD/skills/sandbox-stable/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). The umbrella cloudflare skill still covers the product and points to its docs.
- **[cloudflare-email-service](https://github.com/cloudflare/skills/blob/HEAD/skills/cloudflare-email-service/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). Mail goes through Resend. The umbrella cloudflare skill still covers the product and points to its docs.
- **[turnstile-spin](https://github.com/cloudflare/skills/blob/HEAD/skills/turnstile-spin/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). The umbrella cloudflare skill still covers the product and points to its docs.
- **[cloudflare-one](https://github.com/cloudflare/skills/blob/HEAD/skills/cloudflare-one/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). The umbrella cloudflare skill still covers the product and points to its docs.
- **[cloudflare-one-migrations](https://github.com/cloudflare/skills/blob/HEAD/skills/cloudflare-one-migrations/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). The umbrella cloudflare skill still covers the product and points to its docs.

</details>

### [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill)

Cloudflare's single-skill repo for security audits, the starting point of their vulnerability-discovery harness. Separate from cloudflare/skills. Its security bar (boundary and result, severity anchors) is also adapted into review-prs' Security lens, because review-prs reviews diffs without loading this skill.

#### Model-invoked

- **[security-audit](https://github.com/cloudflare/security-audit-skill/blob/HEAD/skills/security-audit/SKILL.md)**: Whole-codebase security audit: one read-only reviewer per dozen files, a second check of every finding, then a cross-unit pass, merged into one report.

### [intercom/2x-skills](https://github.com/intercom/2x-skills)

Intercom's skills for Claude Code plugins. Only the generic workflow-hardening skill is curated; the rest are tied to Intercom's plugin install (`${CLAUDE_PLUGIN_ROOT}` scripts, companion hooks skills.sh doesn't install), their stack, or already covered by owned skills.

#### Model-invoked

- **[secure-github-actions](https://github.com/intercom/2x-skills/blob/HEAD/plugins/security-tools/skills/secure-github-actions/SKILL.md)**: Hardening rules for workflow YAML: no `${{ }}` in `run:`, actions pinned by SHA, explicit `permissions:`, `pull_request_target` and `GITHUB_ENV` injection traps, scoping claude-code-action.

<details>
<summary>Archived (9)</summary>

- **[attach-github-assets](https://github.com/intercom/2x-skills/blob/HEAD/plugins/pr-tools/skills/attach-github-assets/SKILL.md)**: Never curated; replaced by the owned attach-media, which defaults to gh's own `--attach` and keeps a script only for what that can't reach.
- **[create-pr](https://github.com/intercom/2x-skills/blob/HEAD/plugins/pr-tools/skills/create-pr/SKILL.md)**: Never curated: its fixed Why?/How? body contradicts pr-body's shape-per-change. Its public-repo leak check, unexplained-files warning, `#N` care and never-invent-the-why rules were adapted into pr-body.
- **[thermo-nuclear-code-review](https://github.com/intercom/2x-skills/blob/HEAD/plugins/code-review-tools/skills/thermo-nuclear-code-review/SKILL.md)**: Never curated: a sibling of the cursor/plugins review skill already declined for the owned arch-review (ADR 0004).
- **[skill-review](https://github.com/intercom/2x-skills/blob/HEAD/plugins/skill-tools/skills/skill-review/SKILL.md)**: Never curated: built around Claude Code plugins with a fixed JSON report; scripts/lint-skills.py and evals cover the checkable part here.
- **[fix-flaky-tests](https://github.com/intercom/2x-skills/blob/HEAD/plugins/test-tools/skills/fix-flaky-tests/SKILL.md)**: Never curated: only its RSpec/Buildkite references are filled in, and diagnosing-bugs covers the method.
- **[audit-memory](https://github.com/intercom/2x-skills/blob/HEAD/plugins/harness-tools/skills/audit-memory/SKILL.md)**: Never curated: covers only Claude's memory store, and stale memories aren't a problem here yet.
- **[cc-cost-analysis](https://github.com/intercom/2x-skills/blob/HEAD/plugins/harness-tools/skills/cc-cost-analysis/SKILL.md)**: Never curated: team-wide spend from OpenTelemetry in Honeycomb; there's no such pipeline for one user.
- **[permissions-analyzer](https://github.com/intercom/2x-skills/blob/HEAD/plugins/harness-tools/skills/permissions-analyzer/SKILL.md)**: Never curated: the built-in /fewer-permission-prompts covers it.
- **[tool-misses](https://github.com/intercom/2x-skills/blob/HEAD/plugins/harness-tools/skills/tool-misses/SKILL.md)**: Never curated: fixes missing tools with Homebrew on macOS, and runs its script through `${CLAUDE_PLUGIN_ROOT}`.

</details>

### [mattpocock/skills](https://github.com/mattpocock/skills)

The repo this one forked from. These are the skills worth tracking upstream rather than owning; see docs/adr/0009.

#### Model-invoked

- **[codebase-design](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/codebase-design/SKILL.md)**: Deep-module vocabulary.
- **[diagnosing-bugs](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/diagnosing-bugs/SKILL.md)**: Diagnosis loop for hard bugs and performance regressions.
- **[domain-modeling](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/domain-modeling/SKILL.md)**: Maintains ubiquitous language (GLOSSARY.md) and ADRs.
- **[grilling](https://github.com/mattpocock/skills/blob/HEAD/skills/productivity/grilling/SKILL.md)**: The interview engine.
- **[research](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/research/SKILL.md)**: Delegates reading legwork to a background agent and lands findings as Markdown in the repo.
- **[tdd](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/tdd/SKILL.md)**: Red → green at agreed seams, with what a test worth keeping looks like.
- **[wizard](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/wizard/SKILL.md)**: Generates a bash wizard for steps only a human can do: dashboard clicks, secrets into .env and gh.

<details>
<summary>Archived (12)</summary>

- **[code-review](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/code-review/SKILL.md)**: Replaced by the owned review-prs skill (docs/adr/0005), which keeps its Standards and Spec axes and smell baseline and adds the GitHub loop: find PRs with no real review, comment inline, fix, resolve. Its local fixed-point review is review-prs's local mode.
- **[pr](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/pr/SKILL.md)**: Replaced by the owned pr-body skill. One template for every PR forced a before/after onto features ("Before: invalid choice") and a three-section body onto one-line chores, and had no slot for the context line, deploy steps, consumer notes or what's not done, which agents kept adding by hand. pr-body keeps its views and swaps the evidence per kind of change.
- **[improve-codebase-architecture](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/improve-codebase-architecture/SKILL.md)**: Replaced by the owned arch-review skill (docs/adr/0004), which adapts its scan and candidate format but writes the backlog into the repo and implements it. User-invoked, so nothing could call it; it stopped after a /tmp report every time.
- **[grill-me](https://github.com/mattpocock/skills/blob/HEAD/skills/productivity/grill-me/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). The model-invoked grilling skill already fires on 'grill' phrases, so this entry point added nothing.
- **[grill-with-docs](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/grill-with-docs/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). grilling plus domain-modeling, both still curated, cover it when asked for together.
- **[prototype](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/prototype/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026).
- **[triage](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/triage/SKILL.md)**: Never curated: it reads issue-tracker label mappings from /setup-matt-pocock-skills, which ADR 0001 removed along with the rest of that ecosystem. review-prs and address-review-findings cover the PR side.
- **[teach](https://github.com/mattpocock/skills/blob/HEAD/skills/productivity/teach/SKILL.md)**: Never curated: it builds a learning workspace (lessons, records, references) in the current directory, which is outside the coding workflow these skills serve.
- **[writing-fragments](https://github.com/mattpocock/skills/blob/HEAD/skills/in-progress/writing-fragments/SKILL.md)**: Never curated: still an in-progress/ draft upstream, so any update can reshape it, and long-form article writing isn't part of the workflow. Same for writing-shape and writing-beats.
- **[writing-shape](https://github.com/mattpocock/skills/blob/HEAD/skills/in-progress/writing-shape/SKILL.md)**: Never curated; see writing-fragments.
- **[writing-beats](https://github.com/mattpocock/skills/blob/HEAD/skills/in-progress/writing-beats/SKILL.md)**: Never curated; see writing-fragments.
- **[handoff](https://github.com/mattpocock/skills/blob/HEAD/skills/productivity/handoff/SKILL.md)**: Never used in Claude Code; archived in November 2026.

</details>

### [cursor/plugins](https://github.com/cursor/plugins)

Cursor's plugin monorepo: 78 skills across many kits. Nothing curated right now; the one skill that was is archived below.

<details>
<summary>Archived (1)</summary>

- **[thermo-nuclear-code-quality-review](https://github.com/cursor/plugins/blob/HEAD/cursor-team-kit/skills/thermo-nuclear-code-quality-review/SKILL.md)**: Replaced by the owned arch-review skill (docs/adr/0004): its maintainability rubric and approval bar now live in arch-review's LENSES.md and phases/ship.md. Used once in months.

</details>

### [vercel-labs/skills](https://github.com/vercel-labs/skills)

Vercel's public skill collection. Nothing curated right now; the discovery skill is archived below.

<details>
<summary>Archived (1)</summary>

- **[find-skills](https://github.com/vercel-labs/skills/blob/HEAD/skills/find-skills/SKILL.md)**: Never invoked in chat history (Claude transcripts from 30 Aug, prompt history from May, Codex sessions Aug-Sep 2026). `npx skills find` does the same from a terminal.

</details>

### [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills)

Vercel's official collection, a different repo from vercel-labs/skills above, the smaller discovery-tooling one. Nothing curated right now: the prose reviewer that was is archived below, and the rest are Vercel-platform or React-specific.

<details>
<summary>Archived (2)</summary>

- **[web-design-guidelines](https://github.com/vercel-labs/agent-skills/blob/HEAD/skills/web-design-guidelines/SKILL.md)**: Never curated: it triggers on the same requests ('review my UI', 'audit design') as the owned frontend-craft's audit mode, and ADR 0007 keeps one skill answering UI requests. Its source-level rules, which frontend-craft lacked, are adapted into frontend-craft's MECHANICS.md lens instead.
- **[writing-guidelines](https://github.com/vercel-labs/agent-skills/blob/HEAD/skills/writing-guidelines/SKILL.md)**: Never used in Claude Code; archived in November 2026.

</details>

### [anthropics/skills](https://github.com/anthropics/skills)

Anthropic's public skill collection. Nothing curated right now; frontend-design is archived below.

<details>
<summary>Archived (1)</summary>

- **[frontend-design](https://github.com/anthropics/skills/blob/HEAD/skills/frontend-design/SKILL.md)**: Never curated: adapted into the owned frontend-craft skill instead (docs/adr/0007), together with impeccable, so one model-invoked skill answers UI requests rather than two near-duplicates. The same SKILL.md also ships as the frontend-design plugin in anthropics/claude-code.

</details>

### [pbakaus/impeccable](https://github.com/pbakaus/impeccable)

Paul Bakaus's design toolkit, built on frontend-design. Nothing curated; archived below.

<details>
<summary>Archived (1)</summary>

- **[impeccable](https://github.com/pbakaus/impeccable/blob/HEAD/.agents/skills/impeccable/SKILL.md)**: Never curated: its guidance and review rubrics are adapted into the owned frontend-craft skill (docs/adr/0007). Through skills.sh it would arrive without its hooks or sub-agents, yet still download and run an unpinned native engine every session and write PRODUCT.md/DESIGN.md into projects. For its detector and live mode on one project, install its Claude Code plugin there instead.

</details>

### [caldoai/skills](https://github.com/caldoai/skills)

Two skills on agent-friendly codebases. Only prune-tests is curated; untangle-codebase's lens was adapted into the owned arch-review. The repo was a day old when curated (one commit, 17 November 2026), so read its diff closely before moving the pin.

#### Model-invoked

- **[prune-tests](https://github.com/caldoai/skills/blob/HEAD/skills/prune-tests/SKILL.md)**: Deletes or rewrites tests that guard no behavior: ones asserting removed code, ones that can't fail (testing the browser, the mock, the type system), and ones tied to the implementation; plus duplicates and production code that exists only for tests.

<details>
<summary>Archived (1)</summary>

- **[untangle-codebase](https://github.com/caldoai/skills/blob/HEAD/skills/untangle-codebase/SKILL.md)**: Never curated: a one-pass whole-codebase refactor that competes with the owned arch-review's backlog of stacked PRs. Its coupling lens (hidden links, needless links, surplus), special cases as evidence, git co-change and the comments rule were adapted into arch-review instead (MIT, credited in its CREDITS.md).

</details>

### [GoogleChrome/modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance)

Chrome's guides to current web platform practice (HTML, CSS, client-side JS, forms, accessibility, performance, WebMCP), retrieved on demand by an npx CLI. Platform APIs move faster than training data, and the owned frontend-craft makes design choices rather than tracking APIs, so the two sit side by side the way web-perf does. Each lookup runs `npx -y modern-web-guidance@latest`, an unpinned npm package that the source's `commit` doesn't cover; it prints guides, and sends each search query to Google unless `DISABLE_TELEMETRY=1` is set. For Claude Code and Codex, my global agent rules replace `@latest` with a fixed version: raise it whenever this pin moves (docs/research/skill-security-ratings.md).

#### Model-invoked

- **[modern-web-guidance](https://github.com/GoogleChrome/modern-web-guidance/blob/HEAD/skills/modern-web-guidance/SKILL.md)**: Searches and retrieves a guide before writing a UI pattern (dialogs, popovers, anchor positioning, view transitions, form validation, Core Web Vitals) instead of from memory.

<details>
<summary>Archived (1)</summary>

- **[chrome-extensions](https://github.com/GoogleChrome/modern-web-guidance/blob/HEAD/skills/chrome-extensions/SKILL.md)**: Never curated: no Chrome extension work to use it on.

</details>

<!-- skill-catalog:end -->
