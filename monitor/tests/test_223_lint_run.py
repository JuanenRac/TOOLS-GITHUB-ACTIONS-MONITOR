# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Summary of a run and only what a change touches."""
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


class Run(unittest.TestCase):
    def test_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            self.assertIn("1", run(tmp, "--summary")[2])
            self.assertIn("not_found", run(str(Path(tmp) / "no"), "--summary")[2])
            self.assertEqual(run(tmp, "--changed-from=-x")[0], 2)
            self.assertEqual(run(tmp, "--changed-from", "main")[0], 2)      # not a git repository: never "clean"

    def test_only_changed(self):
        from github_actions_monitor.security import lint_run
        original = lint_run.changed_workflows
        lint_run.changed_workflows = lambda root, ref: {"other.yml"}
        try:
            with tempfile.TemporaryDirectory() as tmp:
                repo(tmp)
                repo(tmp, FLOW.replace("a/b@v1", "c/d@v1"), "other.yml")
                out = run(tmp, "--changed-from", "main")[1]
        finally:
            lint_run.changed_workflows = original
        self.assertIn("c/d@v1", out)
        self.assertNotIn("a/b@v1", out)


if __name__ == "__main__":
    unittest.main()
