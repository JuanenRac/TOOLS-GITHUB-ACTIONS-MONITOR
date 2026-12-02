# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Template, GitHub annotations and the schema of the policy; text of a file never injects a command."""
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


class Output(unittest.TestCase):
    def test_formats(self):
        from github_actions_monitor.security import lint_output
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            self.assertIn("ci.yml|6|unpinned_uses", run(tmp, "--template", "{file}|{line}|{rule}")[1])
            self.assertIn("::warning file=ci.yml,line=6,", run(tmp, "--format", "github")[1])
        bad = {"file": "a,b:c.yml", "severity": "bad", "line": 1, "end_line": 1, "col": 1, "rule": "x", "detail": "a\n::error::b%"}
        line = lint_output.github(bad, "t")
        self.assertNotIn("\n", line)
        self.assertIn("file=a%2Cb%3Ac.yml", line)
        self.assertEqual(lint_output.template("{detail}{file.__class__}", {"detail": "a\nb"}), "a b{file.__class__}")

    def test_schema(self):
        schema = json.loads(run("--policy-schema")[1])
        from github_actions_monitor.security import lint_policy as policy
        for key in schema["properties"]:
            self.assertEqual(policy.problems({"version": 1, **({key: 1} if key == "version" else {})}), [])
        example = json.loads((HERE / "assets" / "examples" / "lint_policy.example.json").read_text(encoding="utf-8"))
        self.assertEqual({k for k in example if not k.startswith("_")} - set(schema["properties"]), set())


if __name__ == "__main__":
    unittest.main()
