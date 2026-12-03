# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""German, Japanese and Chinese have longer labels, so on a desktop window lower than 900 px the figures of the header fold behind the button of the phone view. The browser measure is in the pictures job; this keeps the rule and its guard in the files."""
import re
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
PAGE = (HERE / "assets" / "static" / "actions_monitor.html").read_text(encoding="utf-8")
SCRIPT = (HERE / "assets" / "static" / "ui_extras.js").read_text(encoding="utf-8")


class FoldedFigures(unittest.TestCase):
    def test_the_rule_names_exactly_german_japanese_and_chinese_on_a_low_desktop_window(self):
        body = re.search(r"function lowFoldNow\(\)\{(.*?)\n  \}", SCRIPT, re.S)
        self.assertTrue(body)
        self.assertIn('["de","ja","zh"]', body.group(1))
        self.assertIn("(min-width: 701px) and (max-height: 900px)", body.group(1))
        self.assertIn("!compactNow()", body.group(1))      # a phone already folds them

    def test_the_class_is_kept_up_to_date_with_the_window_and_the_language(self):
        self.assertIn('root.classList.toggle("lowfold",lowFoldNow())', SCRIPT)
        self.assertIn('observe(root,{attributes:true,attributeFilter:["lang"]})', SCRIPT)
        self.assertIn('addEventListener("resize",compactApply)', SCRIPT)

    def test_the_button_and_the_hiding_serve_the_phone_and_the_low_window_alike(self):
        self.assertIn(":root:is(.phone,.lowfold) body:not(.kiosk):not(.allmode) #tiles-fold{display:flex;", PAGE)
        self.assertIn(":root:is(.phone,.lowfold):not(.tiles-open) body:not(.kiosk):not(.allmode) header .tiles{display:none}", PAGE)
        self.assertNotIn(":root.phone body:not(.kiosk):not(.allmode) #tiles-fold", PAGE)      # no second rule that only the phone obeys

    def test_the_kiosk_and_the_walls_never_fold_the_figures(self):
        for rule in re.findall(r"[^{}]*lowfold[^{}]*\{", PAGE):
            self.assertIn(":not(.kiosk)", rule)
            self.assertIn(":not(.allmode)", rule)


if __name__ == "__main__":
    unittest.main()
