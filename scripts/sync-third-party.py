#!/usr/bin/env python3
"""Install and upgrade the third-party skills curated in third-party/skills.json.

These skills are NOT part of this repo; nothing is forked, copied, or vendored. The
manifest records which upstream skills are worth having and why; this script hands that
list to the skills.sh CLI, which fetches them from their own repos into the global store
(~/.agents/skills) and wires them into each agent's skill dir.

    scripts/sync-third-party.py          install everything in the manifest, at its pinned commit
    scripts/sync-third-party.py --check     compare the manifest against what's installed
    scripts/sync-third-party.py --outdated  list curated skills that changed upstream since their pin
    scripts/sync-third-party.py --list      print the curated list and the reason for each

**Every source is pinned**: its `commit` in the manifest is the upstream commit its skills
are installed at, and the CLI itself runs at the version in third_party.SKILLS_CLI. So a
sync never brings in anything newer than the pins, and refuses to run on a source without a
pin (docs/adr/0013). --outdated lists the skills whose folder upstream has changed since
the pin, with a link to the diff (two GitHub API calls per source). To update one, read
that diff, move the source's `commit`, and sync.

Run this from a plain terminal, not from inside a coding-agent session. The CLI detects
the agent it's running under and installs non-interactively to that agent alone, so a
sync started inside Claude Code updates the store and Claude Code and silently leaves
every other agent in the manifest on its old copy.

Skills this repo owns (skills/**) are installed a different way: linked from a clone
by scripts/link-skills.py (scripts/sync-skills.py runs both), or with
`npx skills add simonsteiner/skills`. The two
sets must never overlap; scripts/tooling/skill_inventory.py enforces that.
"""

import sys
from pathlib import Path

from tooling import third_party, upstream
from tooling.skill_inventory import inventory

USAGE = """\
Usage: scripts/sync-third-party.py [--check | --outdated | --list]

  (no args)  install every skill in third-party/skills.json at its source's pinned
             commit, then link universal agents; a failing source doesn't stop the rest
  --check    compare the manifest against what's actually installed; exits 1 on
             missing, conflict, pin, archived, drift and invocation, and only
             reports uncurated, unmanaged and note
  --outdated list the curated skills whose folder changed upstream since the pinned
             commit; exits 1 when any did, or 3 when a source couldn't be read or
             its pin doesn't have the skill
             (authenticated by GH_TOKEN, GITHUB_TOKEN or a gh login, else anonymous)
  --list     print the curated list and the reason for each skill"""


def main(argv):
    modes = {(): "sync", ("--check",): "check", ("--outdated",): "outdated", ("--list",): "list"}
    if tuple(argv) in (("-h",), ("--help",)):
        print(USAGE)
        return 0
    if tuple(argv) not in modes:
        problem = f"expected at most one argument, got: {' '.join(argv)}" if len(argv) > 1 else f"unknown argument '{argv[0]}'"
        print(f"error: {problem}\n{USAGE}", file=sys.stderr)
        return 2
    mode = modes[tuple(argv)]

    manifest = third_party.load()
    if manifest is None:
        print(f"error: no manifest at {third_party.REPO / 'third-party/skills.json'}", file=sys.stderr)
        return 1
    inv = inventory()
    if inv.problems:
        print("\n".join(inv.problems), file=sys.stderr)
        print("error: the owned skills are unusable as they stand; fix the problems above first.", file=sys.stderr)
        return 1
    home = third_party.Home(Path.home())
    # With no --agent the CLI would pick agents itself, and no universal links get made.
    agentless = [s.repo for s in manifest.sources if s.skills and not s.agents]
    if agentless and mode != "list":
        print(f"error: no agents for {', '.join(agentless)}; set `agents` on the source or at the top level "
              "of third-party/skills.json", file=sys.stderr)
        return 1

    unpinned = third_party.pin_problems(manifest)
    if unpinned and mode != "list":
        print("\n".join(f"error: third-party/skills.json: {p}" for p in unpinned), file=sys.stderr)
        return 1

    if mode == "list":
        print("\n".join(third_party.listing(manifest)))
        return 0

    if mode == "check":
        return check(manifest, home, [s.name for s in inv.skills])
    if mode == "outdated":
        return outdated(manifest)
    return sync(manifest, home)


def check(manifest, home, owned):
    """Report how the installed skills differ from the manifest; 1 when any finding fails."""
    if not home.lock.exists():
        print(f"error: no skills.sh lock file at {home.lock}; nothing installed yet. Run without --check.",
              file=sys.stderr)
        return 1
    findings = third_party.check(manifest, home, owned)
    for f in findings:
        print(f)
    return 1 if any(f.fails for f in findings) else 0


def outdated(manifest):
    """Report the curated skills that changed upstream since their pin; 1 when any did.

    3 when any couldn't be checked, whatever else changed: unlike an upstream change, that
    can mean the next sync fails, so sync-skills.py --check counts it.
    """
    findings = upstream.outdated(manifest)
    for f in findings:
        print(f)
    if not findings:
        print("ok        every curated skill is pinned at what its upstream default branch has")
    if any(f.kind == "unknown" for f in findings):
        return 3
    return 1 if findings else 0


def sync(manifest, home):
    """Install every curated skill; 1 when any source failed."""
    failed = third_party.sync(manifest, home)
    print()
    if failed:
        print("Failed:\n" + "\n".join(f"  {f}" for f in failed), file=sys.stderr)
        return 1
    print(f"Synced. Verify with: {sys.argv[0]} --check")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
