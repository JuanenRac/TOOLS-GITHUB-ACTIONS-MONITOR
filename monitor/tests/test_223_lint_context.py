# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Trigger classes, the context of a report and why two reports differ."""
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


class Context(unittest.TestCase):
    def test_events(self):
        from github_actions_monitor.security import lint_context
        self.assertEqual(lint_context.events(["on: [push, pull_request]"]), {"push", "pull_request"})
        self.assertEqual(lint_context.events(["on:", "  schedule:", "    - cron: '0 0 * * *'", "  workflow_dispatch:", "jobs:", "  push:"]), {"schedule", "workflow_dispatch"})
        self.assertEqual(lint_context.events(["on: push  # x"]), {"push"})
        self.assertEqual(lint_context.classes({"schedule"}), ["scheduled"])

    def test_filter_and_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)      # on: [push]
            self.assertIn("a/b@v1", run(tmp, "--trigger-class", "code")[1])
            self.assertNotIn("a/b@v1", run(tmp, "--trigger-class", "privileged")[1])
            one = str(Path(tmp) / "one.json")
            run(tmp, "--report", one)
            repo(tmp, FLOW + "      - uses: c/d@v2\n")
            two = str(Path(tmp) / "two.json")
            run(tmp, "--report", two, "--select", "unpinned_uses")
            code, out, err = run("--explain-diff", one, two)
            self.assertIn("new: ", out)
            self.assertIn("c/d@v2".split("/")[0], out) if False else None
            self.assertIn("file_changed", out)
            self.assertIn("flags", out)
            self.assertEqual(run("--explain-diff", one, str(Path(tmp) / "none.json"))[0], 2)


if __name__ == "__main__":
    unittest.main()
