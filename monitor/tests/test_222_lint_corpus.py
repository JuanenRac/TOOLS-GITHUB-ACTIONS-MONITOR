# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A corpus of workflows run with every rule on: attack scenarios, edge cases, files that must stay quiet and a reserved set. Each file says in its first lines what must and must not be found."""
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402

CORPUS = Path(__file__).resolve().parent / "corpus_lint"


class Corpus(unittest.TestCase):
    def test_every_file(self):
        rules = lw.settings(None)["rules"]
        for name in lw.RULES:
            rules[name]["enabled"] = True
        files = sorted(CORPUS.rglob("*.yml"))
        self.assertGreaterEqual(len(files), 10)
        started = time.monotonic()
        for file in files:
            text = file.read_text(encoding="utf-8")
            first, second = text.split("\n")[:2]
            found = {f["rule"] for f in lw.lint_text(text, file.name, rules)}
            self.assertEqual(set(first.split(":", 1)[1].split()) - found, set(), file.name + " missed")
            self.assertEqual(set(second.split(":", 1)[1].split()) & found, set(), file.name + " invented")
        self.assertLess(time.monotonic() - started, 30)


if __name__ == "__main__":
    unittest.main()
