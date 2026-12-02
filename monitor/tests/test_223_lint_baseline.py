# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A baseline hides what was already there and nothing else."""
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


class Baseline(unittest.TestCase):
    def test_adopt(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo(tmp)
            base = str(Path(tmp) / "base.json")
            run(tmp, "--write-baseline", base)
            self.assertNotIn("a/b@v1", run(tmp, "--baseline", base)[1])
            repo(tmp, "# moved down\n" + FLOW)      # an edit elsewhere keeps the finding known
            self.assertNotIn("a/b@v1", run(tmp, "--baseline", base)[1])
            repo(tmp, FLOW + "      - uses: c/d@v2\n")
            out = run(tmp, "--baseline", base)[1]
            self.assertIn("c/d@v2", out)
            self.assertNotIn("a/b@v1", out)
            Path(base).write_text("{}", encoding="utf-8")
            self.assertEqual(run(tmp, "--baseline", base)[0], 2)
            self.assertEqual(run(tmp, "--baseline", base + "x")[0], 2)


if __name__ == "__main__":
    unittest.main()
