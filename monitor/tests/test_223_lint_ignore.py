# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Ignoring by position, by file and by words; a wrong filter never runs half."""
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


class Ignore(unittest.TestCase):
    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            self.assertIn("a/b@v1", run(tmp)[1])
            for argv in (("--ignore", "ci.yml:unpinned_uses:6"), ("--exclude-path", "ci*"), ("--exclude-message", "a/b@")):
                self.assertNotIn("a/b@v1", run(tmp, *argv)[1], argv)
            self.assertIn("a/b@v1", run(tmp, "--ignore", "ci.yml:unpinned_uses:7")[1])
            self.assertEqual(run(tmp, "--ignore", "nonsense")[0], 2)
            self.assertEqual(run(tmp, "--exclude-message", "(a+)+")[0], 2)

    def test_whole_file_and_policy(self):
        self.assertFalse([f for f in lw.lint_text("# monitor-lint: ignore-file unpinned_uses\n" + FLOW) if f["rule"] == "unpinned_uses"])
        entry = {"repos": "*", "files": "*", "rules": ["unpinned_uses"], "reason": "r", "line": 6, "message": "a/b"}
        self.assertEqual(lint_policy.problems({"version": 1, "ignore": [entry]}), [])
        self.assertTrue(lint_policy.problems({"version": 1, "ignore": [dict(entry, message="(a+)+")]}))
        rules = lw.settings(None)["rules"]
        lint_policy.apply(rules, {"version": 1, "ignore": [entry]})
        found = [f for f in lw.lint_text(FLOW, "ci.yml", rules) if f["rule"] == "unpinned_uses"][0]
        self.assertTrue(lint_policy.exempted(rules, "x", found))
        self.assertFalse(lint_policy.exempted(rules, "x", dict(found, line=9)))


if __name__ == "__main__":
    unittest.main()
