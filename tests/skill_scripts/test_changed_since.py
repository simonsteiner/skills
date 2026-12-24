"""Tests for skills/engineering/review-prs/scripts/changed-since.sh, against a local bare origin.

    uv run --locked --no-build python3 -m unittest discover -s tests -t .
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills/engineering/review-prs/scripts/changed-since.sh"
# A git hook running the suite exports GIT_DIR, GIT_INDEX_FILE, …; they'd point every call at the outer repo.
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")} | {
    "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
}
GUARDED = "def f(user):\n    if user.admin:\n        audit()\n        delete()\n"
UNGUARDED = "def f(user):\n    if user.admin:\n        audit()\n    delete()\n"


def lines(count, word="line"):
    return "".join(f"{word} {i}\n" for i in range(count))


class ChangedSinceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repo = self.tmp / "repo"
        self.git("init", "-q", "--bare", "-b", "main", "origin.git", cwd=self.tmp)
        self.git("init", "-q", "-b", "main", "repo", cwd=self.tmp)
        self.git("remote", "add", "origin", str(self.tmp / "origin.git"))
        self.commit("base", "base.txt", lines(5))
        self.git("switch", "-qc", "pr")

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or self.repo, env=ENV, capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, message, path, content):
        (self.repo / path).write_text(content)
        self.git("add", path)
        self.git("commit", "-qm", message)
        return self.git("rev-parse", "HEAD")

    def main_moves_on(self):
        self.git("switch", "-q", "main")
        self.commit("main work", "main.txt", lines(80))
        self.git("switch", "-q", "-")

    def run_script(self, *args, cwd=None):
        self.git("push", "-qf", "origin", "--all")
        return subprocess.run([str(SCRIPT), *args], check=False, cwd=cwd or self.repo, env=ENV, capture_output=True, text=True)

    def changed(self, reviewed, *branches, flags=()):
        result = self.run_script(*flags, reviewed, self.git("rev-parse", "HEAD"), *(branches or ["main"]))
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_lists_a_new_commit_with_its_lines_or_its_patch(self):
        reviewed = self.commit("feature", "a.txt", lines(9))
        sha = self.commit("more", "b.txt", lines(3))
        self.assertEqual(self.changed(reviewed).split(), [sha, "more", "3", "0", "b.txt"])
        self.assertIn("+line 2", self.changed(reviewed, flags=["-p"]))

    def test_nothing_new_prints_nothing(self):
        self.assertEqual(self.changed(self.commit("feature", "a.txt", lines(9))), "")

    def test_a_merge_from_the_base_shows_only_its_conflict_resolution(self):
        reviewed = self.commit("feature", "a.txt", lines(9))
        self.main_moves_on()
        self.git("merge", "-q", "--no-edit", "main")
        self.assertNotIn("main.txt", self.changed(reviewed))
        self.git("switch", "-q", "main")
        self.commit("main edits base", "base.txt", "MAIN\n")
        self.git("switch", "-q", "pr")
        self.commit("pr edits base", "base.txt", "PR\n")
        subprocess.run(["git", "merge", "-q", "main"], check=False, cwd=self.repo, env=ENV, capture_output=True)
        self.commit("resolve", "base.txt", "BOTH\n")
        patch = self.changed(reviewed, flags=["-p"])
        self.assertIn("+BOTH", patch)
        self.assertNotIn("main.txt", patch)

    def test_a_stack_leaves_out_the_lower_layer_and_the_target_merged_straight_in(self):
        self.commit("lower", "low.txt", lines(9))
        self.git("switch", "-qc", "upper")
        reviewed = self.commit("upper", "up.txt", lines(9))
        self.git("switch", "-q", "pr")
        self.commit("lower fix", "low.txt", lines(40))
        self.git("switch", "-q", "upper")
        self.git("merge", "-q", "--no-edit", "pr")
        self.main_moves_on()
        self.git("merge", "-q", "--no-edit", "main")
        out = self.changed(reviewed, "pr", "main")
        self.assertNotIn("low.txt", out)
        self.assertNotIn("main.txt", out)

    def test_a_plain_rebase_prints_nothing(self):
        reviewed = self.commit("feature", "a.txt", lines(9))
        self.main_moves_on()
        self.git("rebase", "-q", "main")
        self.assertEqual(self.changed(reviewed), "")

    def test_a_whole_stack_rebased_prints_nothing(self):
        self.commit("lower", "low.txt", lines(9))
        self.git("switch", "-qc", "upper")
        reviewed = self.commit("upper", "up.txt", lines(9))
        self.main_moves_on()
        self.git("rebase", "-q", "--update-refs", "main")
        self.assertEqual(self.changed(reviewed, "pr", "main"), "")

    def test_an_amend_that_only_moves_indentation_is_shown(self):
        reviewed = self.commit("feature", "a.py", GUARDED)
        (self.repo / "a.py").write_text(UNGUARDED)
        self.git("commit", "-qa", "--amend", "--no-edit")
        out = self.changed(reviewed)
        self.assertRegex(out, r"^1: +\w+ ! 1: +\w+ feature\n")
        self.assertIn("++    delete()", out)

    def test_a_dropped_commit_is_shown_and_the_unchanged_one_is_not(self):
        self.commit("add auth guard", "guard.txt", lines(60))
        reviewed = self.commit("other", "z.txt", "z\n")
        self.git("rebase", "-q", "--onto", "main", "HEAD~1")
        out = self.changed(reviewed)
        self.assertRegex(out, r"^1: +\w+ < -: +-+ add auth guard\n$")

    def test_a_fix_rebased_after_the_review_keeps_its_subject(self):
        reviewed = self.commit("feature", "a.txt", lines(9))
        self.commit("fix: answer the review", "fix.txt", lines(45))
        self.main_moves_on()
        self.git("rebase", "-q", "main")
        self.assertRegex(self.changed(reviewed), r"^-: +-+ > 2: +\w+ fix: answer the review\n$")

    def test_text_that_looks_like_an_unchanged_heading_hides_nothing(self):
        # As unchanged context of the patch it is only indented, like a heading.
        text = lines(5) + "1: old = 1: heading\n"
        self.git("switch", "-q", "main")
        self.commit("odd line", "base.txt", text)
        self.git("switch", "-qC", "pr")
        reviewed = self.commit("feature", "base.txt", "new\n" * 9 + text + "before\n")
        (self.repo / "base.txt").write_text("new\n" * 9 + text + "after\n")
        self.git("commit", "-qa", "--amend", "--no-edit")
        self.assertIn("++after", self.changed(reviewed))

    def test_a_reviewed_commit_missing_here_is_fetched_by_sha(self):
        reviewed = self.commit("feature", "a.txt", lines(9))
        self.run_script(reviewed, reviewed, "main")  # origin has it before the force-push drops it
        self.git("commit", "-q", "--amend", "-m", "feature, reworded")
        self.git("push", "-qf", "origin", "pr")
        self.git("clone", "-q", f"file://{self.tmp}/origin.git", "fresh", cwd=self.tmp)
        result = self.run_script(reviewed, self.git("rev-parse", "HEAD"), "main", cwd=self.tmp / "fresh")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("feature, reworded", result.stdout)

    def test_a_reviewed_commit_gone_from_origin_exits_3(self):
        self.commit("feature", "a.txt", lines(9))
        result = self.run_script("0123456789" * 4, self.git("rev-parse", "HEAD"), "main")
        self.assertEqual(result.returncode, 3)
        self.assertIn("review the whole PR", result.stderr)

    def test_rewritten_history_with_a_merge_exits_3(self):
        self.commit("feature", "a.txt", lines(9))
        self.main_moves_on()
        self.git("merge", "-q", "--no-edit", "main")
        reviewed = self.git("rev-parse", "HEAD")
        self.git("commit", "-q", "--amend", "-m", "another merge message")
        result = self.run_script(reviewed, self.git("rev-parse", "HEAD"), "main")
        self.assertEqual((result.returncode, result.stdout), (3, ""))

    def test_an_unknown_base_and_missing_arguments_exit_1(self):
        sha = self.commit("feature", "a.txt", lines(9))
        self.assertEqual(self.run_script(sha, sha, "nope").returncode, 1)
        self.assertEqual(self.run_script(sha, sha).returncode, 1)


if __name__ == "__main__":
    unittest.main()
