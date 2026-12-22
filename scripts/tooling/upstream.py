"""What has changed on GitHub since the commits third-party/skills.json pins.

outdated() compares each curated skill's folder at its source's pin with the default
branch. It reads GitHub and the manifest, never a home directory: whether an install is at
its pin is third_party.check()'s.

scripts/sync-third-party.py --outdated runs it; tests/tooling/test_upstream.py tests it.
"""

import json
import os
import subprocess
import urllib.request

from .third_party import Finding


def _gh_token():
    """The gh CLI's token for github.com, or None when gh is missing or logged out."""
    try:
        done = subprocess.run(["gh", "auth", "token", "--hostname", "github.com"],
                              capture_output=True, text=True, timeout=10, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def github_folders(repo, commit="HEAD"):
    """{folder path: git tree SHA} for every folder in `repo` at `commit` ("" is the root).

    HEAD is the tip of the default branch.

    One GitHub API call; a token lifts the anonymous rate limit of 60 calls an hour:
    GH_TOKEN or GITHUB_TOKEN when set, else the gh CLI's login when there is one. Raises OSError when GitHub can't be reached, ValueError when the
    answer isn't a complete tree.
    """
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "skills-sync-third-party"},
    )
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or _gh_token()
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.load(response)
    if data.get("truncated") or "tree" not in data:
        raise ValueError("GitHub returned an incomplete tree")
    return {"": data["sha"]} | {e["path"]: e["sha"] for e in data["tree"] if e.get("type") == "tree"}


def outdated(manifest, folders=github_folders):
    """Curated skills whose folder upstream has changed since the commit pinned for them.

    Compares each folder's git tree SHA at the pinned commit with the one on the default
    branch today, so it says what moving the pin would change; a sync installs the pin
    either way. Findings: `outdated` (changed or gone upstream) and `unknown` (the source
    couldn't be read, or its pinned commit has no such folder).
    """
    found = []
    for s in manifest.sources:
        if not s.skills:
            continue
        try:
            pinned, latest = folders(s.repo, s.commit), folders(s.repo)
        except (OSError, ValueError) as e:
            found += [Finding("unknown", k.name, f"(couldn't read {s.repo}: {e})") for k in s.skills]
            continue
        diff = f"https://github.com/{s.repo}/compare/{s.commit}...HEAD"
        for k in s.skills:
            folder = k.folder
            if folder not in pinned:
                found.append(Finding("unknown", k.name, f"({s.repo} has no {folder}/ at the pinned {s.commit[:7]})"))
            elif folder not in latest:
                found.append(Finding("outdated", k.name, f"({s.repo} no longer has {folder}/)"))
            elif pinned[folder] != latest[folder]:
                found.append(Finding("outdated", k.name, f"({s.repo} changed it since the pinned {s.commit[:7]}; "
                                                         f"to update, review {diff} and move the pin)"))
    return found
