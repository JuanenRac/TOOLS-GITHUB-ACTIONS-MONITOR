# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Four states and advisory mode: never clean when something was not read."""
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


class Decision(unittest.TestCase):
    def test_states(self):
        from github_actions_monitor.security import lint_decision as d
        bad, warn, info = {"severity": "bad", "rule": "x"}, {"severity": "warn", "rule": "x"}, {"severity": "info", "rule": "x"}
        self.assertEqual(d.decide([]), "clear")
        self.assertEqual(d.decide([info]), "clear")
        self.assertEqual(d.decide([warn]), "review")
        self.assertEqual(d.decide([warn, bad]), "block")
        self.assertEqual(d.decide([], unread=1), "unknown")
        self.assertEqual(d.decide([warn], unread=1), "unknown")
        self.assertEqual(d.decide([bad], unread=1), "block")
        self.assertEqual(d.decide([dict(bad, rule="archived_action")]), "clear")

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp, FLOW + "      - run: echo ${{ github.event.issue.title }}\n")
            code, out, err = run(tmp, "--decision")
            self.assertIn("review", err)
            self.assertEqual(code, 0)
            repo(tmp, "on: [push]\njobs:\n  t:\n    runs-on: x\n    env:\n      password: hunter2hunter2KEYabc123XYZ9\n")
            code, out, err = run(tmp, "--decision")
            self.assertEqual(code, 1)
            self.assertIn("block", err)
            code, out, err = run(tmp, "--advisory")
            self.assertEqual(code, 0)
            self.assertIn("block", err)
            code, out, err = run(str(Path(tmp) / "none"), "--decision")
            self.assertEqual(code, 2)
            self.assertIn("unknown", err)
            self.assertEqual(run(str(Path(tmp) / "none"), "--advisory")[0], 0)


if __name__ == "__main__":
    unittest.main()
