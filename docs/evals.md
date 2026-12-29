# Running a skill's evals

A skill can carry `evals/evals.json`: realistic prompts, the setup each needs, and the behaviour that counts as success. The lint checks the file; [`scripts/eval-skill.py`](../scripts/eval-skill.py) runs the mechanical half of the [agentskills.io eval loop](https://agentskills.io/skill-creation/evaluating-skills). The runs and the grading are agent work, because each run needs a fresh context.

## One iteration

1. **Prepare.** `scripts/eval-skill.py prepare <skill> --baseline main` lays out `.eval-workspace/<skill>/iteration-<N>/` (gitignored) and prints one JSON line per run. Every eval runs twice: `with_skill` (the working tree) and `old_skill` (the skill as it was at the ref). Without `--baseline` the second run is `without_skill`.
2. **Run.** For every line, spawn a fresh sub-agent with its `task` file as the prompt. It builds the setup in a throwaway directory, does the task, and writes `outputs/reply.md`. As soon as it finishes, write the line's `timing` file as `{"total_tokens": <int>, "duration_ms": <int>}` from the sub-agent's completion; the sub-agent can't measure its own tokens, and nothing else keeps them.
3. **Grade.** For every line, spawn another fresh sub-agent with its `grade` file. It writes `grading.json` with PASS or FAIL and evidence per expected behaviour. Don't let the agent that ran a case grade it.
4. **Benchmark.** `scripts/eval-skill.py benchmark .eval-workspace/<skill>/iteration-<N>` writes `benchmark.json`: pass rate, time and tokens per configuration, and the delta the skill buys. It refuses while any run is ungraded.
5. **Read the runs, not just the numbers.** A behaviour that passes in both configurations tests nothing; one that fails in both is a broken case. Read the transcripts of the slow or failing runs, change the skill, and run the next iteration.

## Trigger evals

`evals.json` tests what a skill does once it's loaded. Whether it loads at all is up to its `description`, which the harness shows the model beside every other skill's. A model-invoked skill can carry `evals/triggers.json` for that:

```json
{"skills": ["pr-body"], "triggers": [
  {"query": "open a PR", "should_trigger": true},
  {"query": "review PR 41", "should_trigger": false}
]}
```

Give it prompts that should load the skill, including ones that only imply it ("fix it and push" implies a commit), and near misses that shouldn't: a neighbour's prompts, or ones that share the skill's words but not its job. Take the wording from real sessions where you can: a prompt nobody types (such as "get this reviewed") scores the router on a phrasing that never reaches it. A PR, for instance, is asked for as "open one PR ready for review and don't merge it". Copy a neighbour's prompt word for word and the two files share it; the run merges labels by prompt, so each copy is routed once. The lint requires both kinds and refuses the file on a user-invoked skill, whose description never reaches the model.

1. **Prepare.** `uv run --locked --no-build python3 scripts/eval-skill.py triggers --baseline <ref> --also ~/.claude/skills` lays out `.eval-workspace/_triggers/iteration-<N>/` from every skill's `triggers.json` and prints one JSON line per router task. `with_skill` routes against the descriptions in the working tree, `old_skill` against those at the ref. `--also` adds the installed skills in that folder that aren't owned here (the curated ones, say) to both catalogues, so the neighbours a real session has compete too. The prompts are shuffled once and batched the same way for both configs, so the difference is the descriptions'. When only `triggers.json` files changed and no description did, leave out `--baseline`: `old_skill` would route the same descriptions again, so `with_skill` alone shows whether the new prompts route.
2. **Route.** For every line, spawn a fresh sub-agent on the `model` the line names, with its `task` file as the prompt. It sees the catalogue (names and descriptions only) and the batch's prompts, never the labels, and writes `answers.json`: the skills it would load for each prompt.
3. **Score.** `scripts/eval-skill.py triggers-score .eval-workspace/_triggers/iteration-<N>` writes `trigger-benchmark.json`: per config, the pass rate, each skill's should-trigger and should-not-trigger counts, and every miss with what loaded instead; then the delta. A skill missing from a config's catalogue (added since the ref, or user-invoked there) is listed under `absent`, so its misses read as such.

A router reads every description side by side at the start of a turn, with nothing else on its mind. That measures whether the descriptions tell skills apart. It doesn't measure how often a busy agent mid-task skips a skill it should have loaded, which takes running the real harness and watching its Skill tool calls.

## Cost

Subagents run on the session's model and effort unless told otherwise. Spawn each router on the `model` its trigger task line names; `prepare` lines name no model, so executors run on the session's.

| Role | Model | Why |
|---|---|---|
| Router | `haiku` | it matched Opus on the trigger prompts, missing only ones Sonnet or Opus missed too |
| Executor | the session's model | it should behave like real sessions |
| Grader | not measured yet | |

State a fan-out's rough token cost before starting it. A trigger run without a baseline cost about 353k tokens on 2026-12-24 (91 prompts, seven Haiku routers); each router takes about 50k, nearly all of it the harness's own context, so count routers rather than prompts. On 2026-11-22 a trigger run routed on Opus at high effort cost about 460k tokens to check a two-line prompt change, and a "full repo eval" plan ran to several million; it was shelved in favour of [mining real sessions](session-mining.md), which covers hundreds of real loads per skill where an eval has three invented prompts.

On 2026-12-29 every description was cut to at most 250 characters and routed against the old ones with all 97 prompts in one batch per config: 135 of 136 checks passed with the short descriptions, 132 with the old. The three gained are all `conventional-commit`; one run per config can't tell that from noise, but nothing got worse. Eight descriptions were reworded after a review, and a second run scored 135 again. The one miss in every run is `verify` on "add a --json flag to the export command", which naming the moment before reporting that a change works didn't fix. One batch per config took one Haiku router and about 60k tokens each, against seven routers per config at the default `BATCH` of 15 in `scripts/tooling/triggers.py`.

## Setups that need GitHub

The executor builds its setup locally and never touches a real GitHub repo. A setup that needs open PRs, reviews or threads (most of `review-prs`' evals) can't be built that way yet, so those runs grade as failures in both configurations. Read them as untested, not as regressions, until there's a sandbox repo to run them against.

## Real sessions

Before writing evals or changing a description, check how the skill is actually used: [session-mining.md](session-mining.md) counts loads per skill and the corrections people make right after one.
