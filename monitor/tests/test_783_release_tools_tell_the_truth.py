# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A green run stands only for the commit that is packaged, and the reference of the settings for AI tools gives the default of every switch."""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))
sys.path.insert(0, str(HERE / "tools"))

import _testenv  # noqa: F401,E402
import make_release  # noqa: E402

HEAD = "a" * 40


class GreenRun(unittest.TestCase):
    def problem(self, commit, dirty=()):
        with mock.patch.object(make_release, "head_commit", return_value=HEAD), mock.patch.object(make_release, "dirty_files", return_value=list(dirty)):
            return make_release.releasing_commit_problem(commit)

    def test_the_run_of_another_commit_is_not_accepted(self):
        self.assertTrue(self.problem("b" * 12))
        self.assertTrue(self.problem(None))
        self.assertTrue(self.problem(HEAD[:12], ["src/x.py"]))
        self.assertEqual(self.problem(HEAD[:12]), "")


class Reference(unittest.TestCase):
    def test_the_switches_of_the_ai_actions_show_their_default(self):
        page = (HERE / "skills" / "external" / "references" / "settings.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| `(ai\.actions\.[a-z_]+)`[^|]*\| `([^`]*)` \|", page, re.M)
        self.assertTrue(rows)
        self.assertEqual([key for key, value in rows if value == "-"], [])


if __name__ == "__main__":
    unittest.main()
