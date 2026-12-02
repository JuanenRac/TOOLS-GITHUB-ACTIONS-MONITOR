# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Sensitivity and confidence floors: nothing is hidden unless asked."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_policy  # noqa: E402

FLOW = "on: [push]\njobs:\n  t:\n    runs-on: x\n    steps:\n      - uses: a/b@v1\n"


def run(*argv):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = lw.main(list(argv))
    return code, out.getvalue(), err.getvalue()


def repo(tmp, text=FLOW, name="ci.yml"):
    folder = Path(tmp) / ".github" / "workflows"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8")
    return str(tmp)


class Levels(unittest.TestCase):
    def test_floors(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp, FLOW)
            self.assertIn("a/b@v1", run(tmp)[1])
            self.assertIn("a/b@v1", run(tmp, "--sensitivity", "regular")[1])
        from github_actions_monitor.security import lint_select
        items = [{"rule": "x", "confidence": "low", "severity": "info"}, {"rule": "y", "confidence": "high", "severity": "warn"}]
        self.assertEqual(lint_select.shown(items, None), items)
        self.assertEqual([f["rule"] for f in lint_select.shown(items, {"sensitivity": "regular"})], ["y"])
        self.assertEqual([f["rule"] for f in lint_select.shown(items, {"min_confidence": "medium"})], ["y"])
        self.assertEqual(len(lint_select.shown(items, {"sensitivity": "regular"}, keep=("x",))), 2)

    def test_policy(self):
        self.assertEqual(lint_policy.problems({"version": 1, "sensitivity": "regular", "min_confidence": "high"}), [])
        self.assertTrue(lint_policy.problems({"version": 1, "sensitivity": "loud"}))
        rules = lw.settings(None)["rules"]
        lint_policy.apply(rules, {"version": 1, "min_confidence": "high"})
        self.assertTrue(all(f["confidence"] == "high" for f in lw.lint_text(FLOW, "a.yml", rules)))


if __name__ == "__main__":
    unittest.main()
