"""Tests for scripts/sync-third-party.py as a command.

It runs against the repo's real third-party/skills.json with HOME at a throwaway directory
(no lock file, nothing installed).

    uv run --locked --no-build python3 -m unittest discover -s tests -t .
"""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tooling import third_party, upstream

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "sync-third-party.py"


class SyncThirdPartyCommandTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = tmp.name

    def run_command(self, *args):
        env = {**os.environ, "HOME": self.home}
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                              env=env, check=False)

    def test_an_unknown_argument_exits_2_and_names_it(self):
        out = self.run_command("--bogus")
        self.assertEqual(out.returncode, 2)
        self.assertIn("unknown argument '--bogus'", out.stderr)

    def test_two_arguments_exit_2_with_expected_at_most_one(self):
        out = self.run_command("--check", "--list")
        self.assertEqual(out.returncode, 2)
        self.assertIn("expected at most one argument, got: --check --list", out.stderr)

    def test_check_without_a_lock_file_exits_1_and_says_to_run_without_check(self):
        out = self.run_command("--check")
        self.assertEqual(out.returncode, 1)
        self.assertIn("Run without --check", out.stderr)

    def test_a_source_without_a_pin_stops_the_sync_before_anything_is_installed(self):
        root = Path(self.home) / "checkout"
        shutil.copytree(REPO / "scripts", root / "scripts")
        shutil.copytree(REPO / "skills", root / "skills")
        (root / "third-party").mkdir()
        manifest = json.loads((REPO / "third-party/skills.json").read_text())
        source = next(s for s in manifest["sources"] if s["skills"])
        source["commit"] = "main"
        (root / "third-party/skills.json").write_text(json.dumps(manifest))
        # An empty PATH: were the guard gone, npx couldn't run and the message would differ.
        out = subprocess.run([sys.executable, str(root / "scripts/sync-third-party.py")], capture_output=True,
                             text=True, env={**os.environ, "HOME": self.home, "PATH": ""}, check=False)
        self.assertEqual(out.returncode, 1)
        self.assertEqual(out.stdout, "")
        self.assertIn(f'source {source["repo"]} needs "commit"', out.stderr)

    def test_list_prints_one_line_per_curated_skill_and_exits_0(self):
        manifest = json.loads((REPO / "third-party" / "skills.json").read_text())
        names = [k["name"] for s in manifest["sources"] for k in s["skills"]]
        out = self.run_command("--list")
        self.assertEqual(out.returncode, 0, out.stderr)
        listed = [line.split()[0] for line in out.stdout.splitlines() if line.startswith("  ")]
        for name in names:
            self.assertIn(name, listed)
        self.assertGreater(len(names), 0)


class OutdatedStatusTest(unittest.TestCase):
    def test_a_source_that_cannot_be_read_has_its_own_status(self):
        # sync-skills.py --check fails on 3 and not on 1.
        spec = importlib.util.spec_from_file_location("sync_third_party", SCRIPT)
        command = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(command)
        changed, unread = third_party.Finding("outdated", "a"), third_party.Finding("unknown", "b")
        for findings, status in (([], 0), ([changed], 1), ([unread], 3), ([changed, unread], 3)):
            with (self.subTest(status), mock.patch.object(upstream, "outdated", return_value=findings),
                  contextlib.redirect_stdout(io.StringIO())):
                self.assertEqual(command.outdated(None), status)


if __name__ == "__main__":
    unittest.main()
