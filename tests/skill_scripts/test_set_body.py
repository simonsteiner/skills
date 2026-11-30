"""Tests for skills/engineering/pr-body/scripts/set-body.sh, through a fake gh.

    uv run --locked --no-build python3 -m unittest discover -s tests -t .
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from .fake_gh import FakeGh

SCRIPT = Path(__file__).resolve().parents[2] / "skills/engineering/pr-body/scripts/set-body.sh"
PR = "repos/{owner}/{repo}/pulls/7"
URL = "https://github.com/o/r/pull/7"
OLD = "Fixes the export.\n\n## Summary\n\nThe export now handles empty queries.\n\n**Checks:** 40 passed."
NEW = OLD.replace("40 passed", "42 passed")


class SetBodyTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.gh = FakeGh(tmp.name)
        self.gh.on("repo", "view", json={"url": "https://github.com/o/r"})

    def body_file(self, text):
        path = self.tmp / "body.md"
        path.write_text(text)
        return path

    def patches(self):
        return [c for c in self.gh.calls if c["args"][:2] == ["api", "-X"]]

    def run_with(self, text, *args, old=OLD, landed=None, patch=None, read_back=None):
        self.gh.on("api", PR, "--jq", '.body // ""', json={"body": old}, once=True)
        self.gh.on("api", "-X", "PATCH", PR, **(patch or {"json": {"html_url": URL}}))
        self.gh.on("api", PR, "--jq", '.body // ""', **(read_back or {"json": {"body": text if landed is None else landed}}))
        return self.gh.run(SCRIPT, 7, self.body_file(text), *args)

    def test_sends_the_file_and_prints_the_url_once_it_reads_back(self):
        result = self.run_with(NEW + "\n")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), URL)
        [patch] = self.patches()
        self.assertEqual(json.loads(patch["stdin"]), {"body": NEW})

    def test_refuses_an_empty_or_blank_file_without_calling_gh(self):
        for text in ("", "\n  \n"):
            with self.subTest(text=text):
                result = self.gh.run(SCRIPT, 7, self.body_file(text))
                self.assertEqual(result.returncode, 1)
                self.assertIn("is empty", result.stderr)
                self.assertEqual(self.gh.calls, [])

    def test_refuses_when_the_current_body_cant_be_read(self):
        self.gh.on("api", PR, "--jq", '.body // ""', stderr="failed to run git: not a git repository\n", exit=1)
        result = self.gh.run(SCRIPT, 7, self.body_file(NEW))
        self.assertEqual(result.returncode, 1)
        self.assertIn("could not read", result.stderr)
        self.assertEqual(self.patches(), [])

    def test_refuses_outside_a_checkout_without_gh_repo(self):
        (self.tmp / "nowhere").mkdir()
        gh = FakeGh(self.tmp / "nowhere")
        gh.on("repo", "view", stderr="failed to run git: not a git repository\n", exit=1)
        result = gh.run(SCRIPT, 7, self.body_file(NEW))
        self.assertEqual(result.returncode, 1)
        self.assertIn("set GH_REPO", result.stderr)
        self.assertEqual([c["args"][:2] for c in gh.calls], [["repo", "view"]])

    def test_refuses_a_much_shorter_body_unless_asked(self):
        result = self.run_with("Fixes the export.")
        self.assertEqual(result.returncode, 1)
        self.assertIn("--shrink", result.stderr)
        self.assertEqual(self.patches(), [])

    def test_shrink_allows_a_much_shorter_body(self):
        result = self.run_with("Fixes the export.", "--shrink")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.patches()), 1)

    def test_fails_when_the_body_reads_back_different(self):
        result = self.run_with(NEW, landed="")
        self.assertEqual(result.returncode, 2)
        self.assertIn("reads back different", result.stderr)

    def test_a_failed_send_exits_2_since_it_may_have_landed(self):
        result = self.run_with(NEW, patch={"stderr": "HTTP 502\n", "exit": 1})
        self.assertEqual(result.returncode, 2)
        self.assertIn("may still have landed", result.stderr)

    def test_a_failed_read_back_after_the_send_exits_2(self):
        result = self.run_with(NEW, read_back={"stderr": "connection reset\n", "exit": 1})
        self.assertEqual(result.returncode, 2)
        self.assertIn("couldn't read", result.stderr)
        self.assertEqual(len(self.patches()), 1)

    def test_gh_repo_skips_the_checkout_lookup_and_sets_the_host(self):
        self.gh.rules = [r for r in self.gh.rules if r["args"][:2] != ["repo", "view"]]
        self.gh.on("api", PR, "--jq", '.body // ""', json={"body": OLD}, once=True)
        self.gh.on("api", "-X", "PATCH", PR, json={"html_url": URL})
        self.gh.on("api", PR, "--jq", '.body // ""', json={"body": NEW})
        result = self.gh.run(SCRIPT, 7, self.body_file(NEW), env={"GH_REPO": "ghe.example.com/o/r"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({c["env"].get("GH_HOST") for c in self.gh.calls}, {"ghe.example.com"})

    def test_refuses_without_jq_before_calling_gh(self):
        bin_dir = self.tmp / "nojq"  # a PATH with bash and gh but no jq
        bin_dir.mkdir()
        (bin_dir / "bash").symlink_to(shutil.which("bash"))
        (bin_dir / "gh").symlink_to(self.tmp / "bin" / "gh")
        result = self.gh.run(SCRIPT, 7, self.body_file(NEW), env={"PATH": str(bin_dir)})
        self.assertEqual(result.returncode, 1)
        self.assertIn("needs jq", result.stderr)
        self.assertEqual(self.gh.calls, [])

    def test_refuses_bad_arguments_without_calling_gh(self):
        body = self.body_file(NEW)
        for args in [(), ("x", body), (7, self.tmp / "missing.md"), (7, body, "--force")]:
            with self.subTest(args=args):
                self.assertEqual(self.gh.run(SCRIPT, *args).returncode, 1)
                self.assertEqual(self.gh.calls, [])


if __name__ == "__main__":
    unittest.main()
