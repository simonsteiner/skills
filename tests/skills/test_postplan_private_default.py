"""The Postplan skills publish privately unless the user asks for a public page
(docs/adr/0014-own-the-postplan-skills-with-a-private-default.md). The CLI's own default is
public, so a creating command that loses its flag would publish to anyone with the link.

    uv run --locked --no-build python3 -m unittest discover -s tests -t .
"""

import re
import unittest
from pathlib import Path

from tooling.authoring_rules import fenced_blocks

PRODUCTIVITY = Path(__file__).resolve().parents[2] / "skills" / "productivity"
SKILLS = ("publish-postplan", "read-postplan")
ON_REQUEST = "## Only on an explicit request"


def split_on_request(text):
    """(everything else, the section holding what needs an explicit request)."""
    match = re.search(rf"(?ms)^{re.escape(ON_REQUEST)}$.*?(?=^## |\Z)", text)
    if not match:
        return text, ""
    return text[:match.start()] + text[match.end():], match.group(0)


def commands(text, name):
    """Every `postplan <name> …` command, `npx … postplan@<version> <name>` included, from code
    blocks and inline code."""
    lines = [line for block in fenced_blocks(text) for line in block.replace("\\\n", " ").splitlines()]
    lines += re.findall(r"(?<!`)`([^`\n]+)`(?!`)", text)
    return [line for line in lines if re.search(rf"\bpostplan(?:@\S+)?\s+{name}\b", line)]


class PostplanPrivateDefaultTest(unittest.TestCase):
    def setUp(self):
        self.text = {s: (PRODUCTIVITY / s / "SKILL.md").read_text() for s in SKILLS}

    def test_every_upload_that_can_create_a_draft_is_private(self):
        default, _ = split_on_request(self.text["publish-postplan"])
        creating = [c for c in commands(default, "upload") if "--draft" not in c]
        self.assertTrue(creating, "publish-postplan shows no command that creates a draft")
        for command in creating:
            self.assertIn("--private", command)
            self.assertIn("--new", command)

    def test_public_appears_only_among_the_steps_that_need_a_request(self):
        default, on_request = split_on_request(self.text["publish-postplan"])
        self.assertNotIn("--public", default)
        self.assertIn("--public", on_request)
        self.assertRegex(on_request, r"only when the user explicitly asks for a public page")

    def test_the_upload_command_for_someone_elses_draft_is_ignored(self):
        # The CLI's suggestion there has no --private, so running it would publish the copy publicly.
        bullet = re.search(r"(?m)^- \*\*`owned: false`:\*\*.*$", self.text["publish-postplan"])
        self.assertTrue(bullet, "publish-postplan has no `owned: false` bullet")
        self.assertRegex(bullet.group(0), r"`uploadCommand` would publish your copy \*\*publicly\*\*, so ignore it")

    def test_reading_never_uploads(self):
        self.assertEqual(commands(self.text["read-postplan"], "upload"), [])


if __name__ == "__main__":
    unittest.main()
