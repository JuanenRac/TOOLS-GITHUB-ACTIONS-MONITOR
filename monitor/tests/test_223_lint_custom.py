# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Rules written by the person: checked, off by default, never run as code."""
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


ITEM = {"id": "no-latest", "pattern": "runs-on:\\s*ubuntu-latest", "severity": "warn", "message": "Pin the runner image."}


class Custom(unittest.TestCase):
    def rules(self, on=True, items=(ITEM,)):
        rules = lw.settings(None)["rules"]
        lint_policy.apply(rules, {"version": 1, "custom": list(items)})
        rules["custom"]["enabled"] = on
        return rules

    def test_found_and_off_by_default(self):
        text = FLOW.replace("runs-on: x", "runs-on: ubuntu-latest")
        found = [f for f in lw.lint_text(text, "a.yml", self.rules()) if f["rule"] == "custom"]
        self.assertEqual([(f["line"], f["detail"], f["message"]) for f in found], [(4, "no-latest", "Pin the runner image.")])
        self.assertFalse([f for f in lw.lint_text(text, "a.yml", self.rules(on=False)) if f["rule"] == "custom"])
        self.assertFalse([f for f in lw.lint_text(text, "a.yml") if f["rule"] == "custom"])

    def test_policy_checks(self):
        self.assertEqual(lint_policy.problems({"version": 1, "custom": [ITEM]}), [])
        for bad in (dict(ITEM, pattern="(a+)+"), dict(ITEM, severity="loud"), dict(ITEM, id="Has Space"), dict(ITEM, message=""), dict(ITEM, extra=1)):
            self.assertTrue(lint_policy.problems({"version": 1, "custom": [bad]}), bad)
        self.assertTrue(lint_policy.problems({"version": 1, "custom": [ITEM, ITEM]}))
        self.assertTrue(lint_policy.problems({"version": 1, "custom": [ITEM] * 21}))


if __name__ == "__main__":
    unittest.main()
