# Credits

The shape is Boris Cherny's `verify` skill for the Claude Code CLI, shown in a [thread of tips](https://x.com/bcherny/status/2135821781680509089) on 23 December 2026: build, run it and try to break the change, say what was run and what it showed. No text is carried over beyond a few of the things to try (odd or huge input, the same thing twice, the flag off).

Changes: made general rather than written for one program, so it finds the launch steps in the repo's `AGENTS.md` and `docs/setup.md`. Added: what to run per kind of project, the runs that prove nothing (another checkout's server, missing gitignored data, a stale build), and staying off live services. Left out: starting a workflow of sub-agents to find edge cases, since this runs before most commits.
