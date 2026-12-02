# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""List of rules, selection by id, a list of repositories and a first policy."""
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


class Catalog(unittest.TestCase):
    def test_list_and_select(self):
        data = json.loads(run("--list-rules", "--json")[1])
        self.assertEqual(len(data), len(lw.RULES))
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            self.assertNotIn("a/b@v1", run(tmp, "--select", "no_timeout")[1])
            self.assertIn("a/b@v1", run(tmp, "--select", "unpinned_uses")[1])

    def test_init_and_repos_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            target = Path(tmp) / "policy.json"
            self.assertEqual(run(tmp, "--init", str(target))[0], 0)
            self.assertEqual(lint_policy.problems(json.loads(target.read_text(encoding="utf-8"))), [])
            self.assertEqual(run(tmp, "--init", str(target))[0], 2)
            names = Path(tmp) / "repos.txt"
            names.write_text("# mine\nnot a repo\n", encoding="utf-8")
            self.assertEqual(run("--repos-file", str(names))[0], 2)
        from github_actions_monitor.security import lint_catalog
        with tempfile.TemporaryDirectory() as tmp:
            names = Path(tmp) / "r.txt"
            names.write_text("o/a\no/a  # twice\n\no/b\n", encoding="utf-8")
            self.assertEqual(lint_catalog.repos_of(names), ["o/a", "o/b"])


if __name__ == "__main__":
    unittest.main()
