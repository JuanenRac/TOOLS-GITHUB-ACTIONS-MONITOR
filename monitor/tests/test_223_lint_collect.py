# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Root-aware collection, anchors by where they are written and the same file on several branches."""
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


import subprocess


def git(folder, *argv):
    subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com", *argv], check=True, capture_output=True)


class Collect(unittest.TestCase):
    def test_root_aware(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            inner = Path(tmp) / "src" / "deep"
            inner.mkdir(parents=True)
            self.assertNotIn("a/b@v1", run(str(inner))[1])
            self.assertIn("a/b@v1", run(str(inner), "--root-aware")[1])

    def test_anchors_are_judged_where_written(self):
        from github_actions_monitor.security import lint_collect
        text = "on: [push]\njobs:\n  a:\n    runs-on: x\n    steps:\n      - &step\n        uses: a/b@v1\n  b:\n    runs-on: x\n    steps:\n      - *step\n"
        found = [f for f in lw.lint_text(text, "a.yml") if f["rule"] == "unpinned_uses"]
        self.assertEqual([f["line"] for f in found], [7])      # once, at the line of the text
        anchored = "x: &s\n  uses: a/b@v1\ny: *s\n"
        self.assertEqual(lint_collect.alias_lines(anchored.split("\n"), {"line": 1}), [3])

    def test_branches_dedupe(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            git(tmp, "init", "-q", "-b", "main")
            git(tmp, "add", "-A")
            git(tmp, "commit", "-qm", "x")
            git(tmp, "branch", "other")
            code, out, err = run(tmp, "--branches", "main", "--branches", "other", "--json")
            data = [f for f in json.loads(out) if f.get("branches")]
            self.assertEqual(len([f for f in data if f["rule"] == "unpinned_uses"]), 1)
            self.assertEqual(sorted(data[0]["branches"]), ["main", "other"])
            self.assertEqual(run(tmp, "--branches", "nope")[0], 2)


if __name__ == "__main__":
    unittest.main()
