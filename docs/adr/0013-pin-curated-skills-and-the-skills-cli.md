# Curated sources are pinned to a commit, and the skills.sh CLI to a version

Supersedes the "No version pinning" consequence of [ADR 0002](./0002-curate-third-party-skills-instead-of-vendoring.md), and the lines in [ADR 0009](./0009-grow-owned-skills-and-track-upstream-through-curation.md) and [ADR 0012](./0012-install-by-cloning-and-running-sync-skills.md) that call curated skills unpinned.

## Context

A curated skill's instructions and scripts run with the agent's full permissions. Until now every sync installed whatever was on each upstream's default branch, using whatever `skills@latest` was on npm. A compromised upstream account or npm release would have reached every agent on the next sync, with nothing to review first.

In December 2026 JFrog described [a campaign that filled skills.sh with thousands of fake skills](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/) carrying a Windows infostealer, which also runs from WSL. The lure skill was named `security-audit`, like one curated here, and was served from a plain website: the CLI installs from any site that publishes a skill index. Nothing from it was found in this repo or its installs, whose sources are all GitHub repos.

ADR 0002 accepted having no pins because pinning would have meant vendoring. That no longer holds: the CLI installs a source at a full commit (`skills add owner/repo@<sha>`), records that commit in its lock file, and `skills update` leaves it there.

## Decision

- **Each source with curated skills records a `commit`** in `third-party/skills.json`, a full 40-character SHA, and a sync installs that. One pin per source, since a source is one install command.
- **The CLI runs at an exact version**, `SKILLS_CLI` in `scripts/tooling/third_party.py`.
- **A source is a GitHub `owner/repo`**, nothing else. The lint fails on a source that isn't one, or that has no full SHA, and the sync refuses to run on it.
- **The first pins are what was already installed** at the sync of 22 November 2026, by the commit and folder hash in the CLI's lock file, so the change moved no skill. `modern-web-guidance` wasn't installed yet; it is pinned at the commit that was current when it was curated on 25 November.

## Consequences

- **Updating is a reviewed change.** `--outdated` lists the skills whose folder changed since the pin, with a link to the diff; moving the pin is a commit in this repo. Fixes from upstream wait for that too.
- `--check` fails with `pin` when an install isn't at its pinned commit, or is there but not held: an install from before the pins has no `ref` in the lock file, so `skills update` would move it to upstream's latest. One sync fixes both.
- **A sync checks the lock file, not only the CLI's exit code**, which is 0 when a pin has moved past a skill's rename or removal and the source's other skills installed.
- `sync-skills.py --check` still lists upstream changes but no longer fails on them, because a sync wouldn't install them. It still fails on a source or pin it can't read.
- **A pin fixes the skill's files, not what they fetch.** `modern-web-guidance` still runs `npx -y modern-web-guidance@latest`, and the CLI's own npm dependencies are version ranges.
- A pin is only as good as the review behind it. It stops an unreviewed change from arriving; it doesn't vouch for the pinned one.
