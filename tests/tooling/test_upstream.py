"""Tests for upstream.py: --outdated's comparison, and the GitHub adapter behind it.

The comparison runs on made-up trees. The adapter, github_folders, runs with the network
(urllib.request.urlopen) replaced and the fake gh first on PATH.

    uv run --locked --no-build python3 -m unittest discover -s tests -t .
"""

import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tooling import upstream
from tooling.third_party import load

from tests.skill_scripts.fake_gh import FakeGh

A, B = "a" * 40, "b" * 40

MANIFEST = {"agents": ["claude-code"], "sources": [
    {"repo": "a/one", "commit": A, "why": "w", "skills": [{"name": "alpha", "path": "skills/alpha"}]},
    {"repo": "b/two", "commit": B, "why": "w", "skills": [{"name": "beta", "path": "/"}]},  # the repo is the skill
    {"repo": "c/none", "why": "w", "skills": [], "archived": [{"name": "gone"}]},
]}


class OutdatedTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        (Path(tmp.name) / "third-party").mkdir()
        (Path(tmp.name) / "third-party/skills.json").write_text(json.dumps(MANIFEST))
        self.manifest = load(Path(tmp.name))

    def outdated(self, trees):
        """`outdated` findings against `trees`: {(repo, commit): {folder: sha}}, or an exception to raise."""
        asked = []

        def folders(repo, commit="HEAD"):
            asked.append((repo, commit))
            if isinstance(trees[repo, commit], Exception):
                raise trees[repo, commit]
            return trees[repo, commit]

        return [str(f) for f in upstream.outdated(self.manifest, folders)], asked

    def test_outdated_compares_the_pinned_folder_with_upstream(self):
        found, asked = self.outdated({
            ("a/one", A): {"": "x", "skills/alpha": "old"}, ("a/one", "HEAD"): {"": "y", "skills/alpha": "new"},
            ("b/two", B): {"": "root"}, ("b/two", "HEAD"): {"": "root"},
        })
        self.assertEqual(found, [("outdated  alpha (a/one changed it since the pinned aaaaaaa; to update, review "
                                 f"https://github.com/a/one/compare/{A}...HEAD and move the pin)")])
        self.assertEqual(asked, [("a/one", A), ("a/one", "HEAD"), ("b/two", B), ("b/two", "HEAD")])

    def test_outdated_reports_a_skill_gone_upstream_and_an_unreadable_source(self):
        found, _ = self.outdated({
            ("a/one", A): {"": "x", "skills/alpha": "h"}, ("a/one", "HEAD"): {"": "x"},
            ("b/two", B): OSError("rate limited"),
        })
        self.assertEqual(found, ["outdated  alpha (a/one no longer has skills/alpha/)",
                                 "unknown   beta (couldn't read b/two: rate limited)"])

    def test_outdated_reports_a_pin_without_the_skill(self):
        found, _ = self.outdated({
            ("a/one", A): {"": "x"}, ("a/one", "HEAD"): {"": "x", "skills/alpha": "h"},
            ("b/two", B): {"": "root"}, ("b/two", "HEAD"): {"": "root"},
        })
        self.assertEqual(found, ["unknown   alpha (a/one has no skills/alpha/ at the pinned aaaaaaa)"])


def tree(**extra):
    return {"sha": "root", "tree": [{"path": "skills/a", "type": "tree", "sha": "sa"},
                                    {"path": "skills/a/SKILL.md", "type": "blob", "sha": "blob"}], **extra}


class GithubFoldersTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.gh = FakeGh(tmp.name)
        env = mock.patch.dict(os.environ, {"PATH": self.gh.path})
        env.start()
        self.addCleanup(env.stop)
        for name in ("GH_TOKEN", "GITHUB_TOKEN"):
            os.environ.pop(name, None)
        self.requests = []

    def folders(self, *commit, answer=None, **kwargs):
        # Library calls reach gh through PATH, so write the rules and point the shim at them.
        self.gh.spec.write_text(json.dumps(self.gh.rules))
        os.environ.update(FAKE_GH_RULES=str(self.gh.spec), FAKE_GH_LOG=str(self.gh.log))
        def urlopen(request, timeout=None):
            self.requests.append(request)
            return io.BytesIO(json.dumps(answer if answer is not None else tree(**kwargs)).encode())
        with mock.patch("urllib.request.urlopen", urlopen):
            return upstream.github_folders("o/r", *commit)

    def authorization(self):
        return self.requests[-1].get_header("Authorization")

    def test_returns_the_root_and_every_folder_sha(self):
        self.assertEqual(self.folders(), {"": "root", "skills/a": "sa"})

    def test_reads_the_default_branch_unless_given_a_commit(self):
        self.folders()
        self.folders("c" * 40)
        self.assertEqual([r.full_url.split("/git/")[1] for r in self.requests],
                         ["trees/HEAD?recursive=1", f"trees/{'c' * 40}?recursive=1"])

    def test_gh_token_wins_over_github_token_and_the_gh_login(self):
        os.environ.update(GH_TOKEN="from-gh-token", GITHUB_TOKEN="from-github-token")
        self.gh.on("auth", "token", stdout="from-login\n")
        self.folders()
        self.assertEqual(self.authorization(), "Bearer from-gh-token")

    def test_github_token_is_used_when_gh_token_is_unset(self):
        os.environ["GITHUB_TOKEN"] = "from-github-token"
        self.gh.on("auth", "token", stdout="from-login\n")
        self.folders()
        self.assertEqual(self.authorization(), "Bearer from-github-token")

    def test_the_gh_login_is_used_when_no_token_variable_is_set(self):
        self.gh.on("auth", "token", stdout="from-login\n")
        self.folders()
        self.assertEqual(self.authorization(), "Bearer from-login")

    def test_a_logged_out_gh_sends_no_authorization_header(self):
        self.gh.on("auth", "token", stdout="not-a-token\n", exit=1)
        self.folders()
        self.assertIsNone(self.authorization())

    def test_a_missing_gh_sends_no_authorization_header(self):
        with tempfile.TemporaryDirectory() as empty:
            os.environ["PATH"] = empty
            self.folders()
        self.assertIsNone(self.authorization())

    def test_a_truncated_tree_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "incomplete tree"):
            self.folders(truncated=True)

    def test_an_answer_without_a_tree_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "incomplete tree"):
            self.folders(answer={"message": "Not Found"})


if __name__ == "__main__":
    unittest.main()
