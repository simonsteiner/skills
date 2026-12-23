"""Tests of skill prose: rules that SKILL.md and its sibling files must keep, read as text.

A test that needs the repo tooling imports it as `tooling`, as tests/tooling/ does.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
