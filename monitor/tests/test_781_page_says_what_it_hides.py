# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The page keeps drawing while a field has the focus, a wall announces a failure once, and a filtered list of alerts never reads "all clear"."""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402

STATIC = HERE / "assets" / "static"


def text(name):
    return (STATIC / name).read_text(encoding="utf-8")


class ThePage(unittest.TestCase):
    def test_the_wait_while_you_read_has_a_ceiling_and_the_sound_does_not_wait(self):
        page = text("ui_extras.js")
        self.assertIn("if(periodic&&reading()&&Date.now()-last<wait*1000){pending=d;try{soundWatch(d)}", page)
        self.assertIn("if(pending&&Date.now()-last>=wait*1000)", page)

    def test_a_filtered_list_says_how_many_it_hides_and_offers_to_show_them(self):
        page = text("actions_monitor.html")
        self.assertIn(':open?`<span class="mut" role="status">${esc(T("ui.al_hidden",{n:open}))}', page)
        self.assertIn("data-unfilter", page)
        self.assertIn('!(ALERTS.alerts||[]).some(a=>!a.muted_until)', text("ui_extras.js"))

    def test_a_wall_knows_a_failure_by_its_run_and_not_by_its_age(self):
        wall = text("screens.html")
        self.assertNotIn("Math.floor(r.ago/60)", wall)
        self.assertEqual(wall.count("failKey(r)"), 2)


if __name__ == "__main__":
    unittest.main()
