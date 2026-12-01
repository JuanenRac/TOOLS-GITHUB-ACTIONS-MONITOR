# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The wider checks of the workflow linter: every one is off until it is switched on, finds its case and leaves a correct file alone."""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402

SHA = "a" * 40
HIDDEN = chr(0x202E)


def rules_with(*names, **extra):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name in names
    rules.update(extra)
    return rules


def job(steps, head="on: [push]\n"):
    return head + "jobs:\n  t:\n    runs-on: x\n    steps:\n" + steps


def repo(files):
    folder = tempfile.TemporaryDirectory()
    for name, text in files.items():
        path = Path(folder.name) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return folder


class Scripts(unittest.TestCase):
    FILES = {".github/workflows/ci.yml": job("      - run: ./tools/build.sh && python ../outside.py\n"), "tools/build.sh": "echo a" + HIDDEN + "\n",
             ".github/scripts/ok.py": "print(1)\n", "other.sh": HIDDEN + "\n"}

    def test_only_when_switched_on(self):
        with repo(self.FILES) as folder:
            self.assertEqual(lw.lint_path(folder, rules_with("hidden_unicode")), [])
            found = lw.lint_path(folder, rules_with("hidden_unicode", _scripts=True))
        self.assertEqual([(f["file"], f["rule"]) for f in found], [("tools/build.sh", "hidden_unicode")])

    def test_the_setting(self):
        self.assertNotIn("_scripts", lw.settings(None)["rules"])
        self.assertTrue(lw.settings({"lint": {"scripts": {"enabled": True}}})["rules"]["_scripts"])


if __name__ == "__main__":
    unittest.main()
