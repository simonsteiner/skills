#!/usr/bin/env python3
"""The one command to install and update every skill: clone this repo, run this, rerun it to update.

    scripts/sync-skills.py          pull, link the owned skills, sync the curated ones
    scripts/sync-skills.py --check  report what a sync would change, and exit 1 if anything

A sync runs, in order:

1. the checkout: fetch origin and fast-forward when the default branch is checked out and
   behind, then rerun the updated copy of this script for the remaining steps. On any
   other branch it only says how far behind it is, so a feature branch being developed is
   never moved.
2. scripts/link-skills.py: link the owned skills from this checkout into the agents.
3. scripts/sync-third-party.py: install the curated skills from upstream, at the commits
   third-party/skills.json pins.

--check fetches but changes nothing: how far the checkout is behind, link-skills.py
--check, sync-third-party.py --check, and sync-third-party.py --outdated (whether upstream
changed a curated skill since its pin). A change upstream doesn't fail the check, as a sync
installs the pin whatever upstream has done since; a source or pin that can't be read does.

Needs git, Python 3.10+ and Node's npx (for the skills.sh CLI). Run it from a plain
terminal, not inside an agent session (the CLI would install curated skills to that agent
alone), and restart your agents afterwards: they read their skill list at startup.
"""

import os
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
REPO = SCRIPTS.parent
UNREADABLE = 3  # sync-third-party.py --outdated's exit status when it couldn't read a source or its pin
PULLED = "SYNC_SKILLS_PULLED"  # set on the rerun after a pull, so it doesn't pull again

USAGE = """\
Usage: scripts/sync-skills.py [--check]

  (no args)  fast-forward the checkout on its default branch, link the owned
             skills, install the curated ones
  --check    report what a sync would change; exit 1 if anything"""


def git(*args):
    """(returncode, stdout) of a git command in this checkout."""
    done = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout.strip()


def checkout(check):
    """Bring the checkout up to date with origin, or say why not; 1 when it's still behind."""
    if git("fetch", "--quiet", "origin")[0] != 0:
        print("could not fetch origin; carrying on with the checkout as it is")
        return 0
    code, upstream = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{upstream}")
    if code != 0:
        print("this branch tracks no remote branch; not pulled")
        return 0
    behind = int(git("rev-list", "--count", f"HEAD..{upstream}")[1] or 0)
    if not behind:
        print(f"up to date with {upstream}")
        return 0
    branch = git("rev-parse", "--abbrev-ref", "HEAD")[1]
    default = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")[1].removeprefix("origin/")
    if branch != default:
        # Never pulled, so nothing a sync would change: the same report and status in both modes.
        print(f"{branch} is {behind} commit(s) behind {upstream}; only {default or 'the default branch'} is pulled")
        return 0
    if check:
        print(f"{behind} commit(s) behind {upstream}; a sync pulls them")
        return 1
    code = subprocess.run(["git", "-C", str(REPO), "pull", "--ff-only", "--quiet"], check=False).returncode
    print(f"pulled {behind} commit(s) from {upstream}" if code == 0 else "git pull --ff-only failed; see above")
    return 1 if code else 0


def run(script, *args):
    """Run one of the sibling scripts; its exit status."""
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args], check=False).returncode


def main(argv):
    if argv in (["-h"], ["--help"]):
        print(USAGE)
        return 0
    if argv not in ([], ["--check"]):
        print(f"error: unknown argument '{' '.join(argv)}'\n{USAGE}", file=sys.stderr)
        return 2
    check = bool(argv)
    if os.environ.get(PULLED):
        status = int(os.environ[PULLED])  # the rerun after a pull: the checkout is already done
    else:
        print("==> checkout", flush=True)
        before = git("rev-parse", "HEAD")[1]
        status = checkout(check)
        print(flush=True)
        if git("rev-parse", "HEAD")[1] != before:
            # The pull may have changed the steps below, or this script: run the new copy. A sync
            # takes no arguments (main refused anything but --check), so the rerun passes none.
            os.execve(sys.executable, [sys.executable, str(SCRIPTS / "sync-skills.py")],
                      {**os.environ, PULLED: str(status)})
    steps = [("owned skills", lambda: run("link-skills.py", *argv)),
             ("third-party skills", lambda: run("sync-third-party.py", *argv))]
    for title, step in steps:
        print(f"==> {title}", flush=True)
        status |= int(step() != 0)
        print(flush=True)
    if check:
        print("==> third-party updates", flush=True)
        # An upstream change isn't something a sync brings in, so only a failed read counts.
        status |= int(run("sync-third-party.py", "--outdated") == UNREADABLE)
        print(flush=True)
    return status


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
