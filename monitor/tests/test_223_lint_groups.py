# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Choice and breakdown of the findings by group of rules."""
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


class Groups(unittest.TestCase):
    def test_choice_and_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            self.assertIn("a/b@v1", run(tmp, "--group", "supply_chain")[1])
            self.assertNotIn("a/b@v1", run(tmp, "--skip-group", "supply_chain")[1])
            self.assertNotIn("a/b@v1", run(tmp, "--group", "secrets")[1])
            self.assertIn("supply_chain", run(tmp, "--breakdown")[2])

    def test_policy(self):
        self.assertTrue(lint_policy.problems({"version": 1, "disabled_groups": ["nope"]}))
        rules = lw.settings(None)["rules"]
        lint_policy.apply(rules, {"version": 1, "disabled_groups": ["supply_chain"]})
        self.assertFalse([f for f in lw.lint_text(FLOW, "a.yml", rules) if f["category"] == "supply_chain"])


if __name__ == "__main__":
    unittest.main()
