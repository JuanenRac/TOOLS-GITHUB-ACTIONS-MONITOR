# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A part of the page that cannot be read says so, and a label on a pull request does not run the whole suite again."""
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
WORKFLOWS = HERE.parent / ".github" / "workflows"


class Page(unittest.TestCase):
    def test_every_periodic_part_tells_when_it_was_last_read(self):
        page = (HERE / "assets" / "static" / "actions_monitor.html").read_text(encoding="utf-8")
        self.assertIn('partRead("alerts",["al"],false)', page)
        self.assertIn('partRead("analytics",["charts","strend"],false)', page)
        for name in ("collab", "security", "delivery", "supply"):
            self.assertIn(f'await part("/api/sentinel/{name}","', page)
        self.assertIn("catch(e){partRead(tab,[tab],false)}", page)


class Workflows(unittest.TestCase):
    def test_a_label_does_not_run_the_suite_and_coverage_is_asked_for_by_hand(self):
        if not WORKFLOWS.is_dir():      # the zip of a release carries no workflow
            return
        self.assertNotIn("labeled", (WORKFLOWS / "ci.yml").read_text(encoding="utf-8").split("jobs:")[0])
        hygiene = (WORKFLOWS / "repo-hygiene.yml").read_text(encoding="utf-8")
        block = hygiene[hygiene.index("\n  coverage:"):]
        self.assertIn("if: github.event_name == 'workflow_dispatch'", block[:300])


if __name__ == "__main__":
    unittest.main()
