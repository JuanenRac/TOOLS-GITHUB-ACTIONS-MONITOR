# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A corpus of workflows run with every rule on: attack scenarios, edge cases, files that must stay quiet and a reserved set. Each entry of the fixture says what must and must not be found."""
import json
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402

CORPUS = Path(__file__).resolve().parent / "fixtures" / "lint_corpus.json"


class Corpus(unittest.TestCase):
    def test_every_file(self):
        rules = lw.settings(None)["rules"]
        for name in lw.RULES:
            rules[name]["enabled"] = True
        files = {k: v for k, v in json.loads(CORPUS.read_text(encoding="utf-8")).items() if not k.startswith("_")}
        self.assertGreaterEqual(len(files), 10)
        self.assertTrue(any(name.startswith("reserved/") for name in files))
        started = time.monotonic()
        for name, entry in sorted(files.items()):
            found = {f["rule"] for f in lw.lint_text(entry["text"], name, rules)}
            self.assertEqual(set(entry["expect"]) - found, set(), name + " missed")
            self.assertEqual(set(entry["never"]) & found, set(), name + " invented")
        self.assertLess(time.monotonic() - started, 30)


if __name__ == "__main__":
    unittest.main()
