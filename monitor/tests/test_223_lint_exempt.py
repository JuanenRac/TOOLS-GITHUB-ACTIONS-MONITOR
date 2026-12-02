# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Rules that cannot be silenced, preview of an exemption, exemption by topic."""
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


class Exempt(unittest.TestCase):
    def test_never(self):
        entry = {"repos": "*", "files": "*", "rules": ["*"], "reason": "r"}
        data = {"version": 1, "ignore": [entry], "never_suppress": ["unpinned_uses"], "exempt_topics": ["archive"]}
        self.assertEqual(lint_policy.problems(data), [])
        self.assertTrue(lint_policy.problems({"version": 1, "never_suppress": ["nope"]}))
        self.assertTrue(lint_policy.problems({"version": 1, "exempt_topics": ["A B"]}))
        rules = lw.settings(None)["rules"]
        lint_policy.apply(rules, data)
        text = "# monitor-lint: ignore-file unpinned_uses\n" + FLOW
        found = [f for f in lw.lint_text(text, "ci.yml", rules) if f["rule"] == "unpinned_uses"]
        self.assertTrue(found)
        self.assertFalse(lint_policy.exempted(rules, "x", found[0]))
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            self.assertIn("a/b@v1", run(tmp, "--exclude-path", "*", "--never-suppress", "unpinned_uses")[1])
            code, out, err = run(tmp, "--preview-ignore", ":ci.yml:*")
            self.assertIn("a/b@v1", out)
            self.assertIn("unpinned_uses", err)

    def test_topic(self):
        original = lw._gh_json
        lw._gh_json = lambda endpoint: {"names": ["archive"]}
        try:
            code, out, err = run("--remote", "o/r", "--exempt-topic", "archive")
        finally:
            lw._gh_json = original
        self.assertEqual(code, 0)
        self.assertIn("archive", err)


if __name__ == "__main__":
    unittest.main()
