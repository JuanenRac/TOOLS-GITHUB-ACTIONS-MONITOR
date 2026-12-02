# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Configurable expressions are checked, a mistyped safety list is said, and a path never leaves its folder."""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_safe  # noqa: E402


class Safe(unittest.TestCase):
    def test_expressions(self):
        for good in ("secrets\\.", "^deploy-[a-z]{1,8}$", "a+b+"):
            self.assertEqual(lint_safe.regex_problem(good), "", good)
        for bad, why in (("(a+)+", "nested_repeat"), ("(a|a)*", "repeated_alternation"), (r"(a)\1", "back_reference"), ("(", "invalid"), ("", "empty"), ("a" * 201, "too_long"), ("a*b*c*d*e*f*", "too_many_repeats")):
            self.assertEqual(lint_safe.regex_problem(bad), why, bad)
        self.assertIsNone(lint_safe.search("(a+)+", "aaaa"))
        self.assertIsNotNone(lint_safe.search("b+", "abbb"))

    def test_safety_list_is_never_replaced(self):
        errors = []
        self.assertIsNone(lint_safe.safety_list(["ok", 3], lambda x: isinstance(x, str), "x", errors))
        self.assertEqual(errors, ["x[1]: not accepted"])
        out = lw.settings({"lint": {"ignore": ["a:b.yml:permissions", "broken"]}})
        self.assertEqual(out["ignore"], ["a:b.yml:permissions"])
        self.assertEqual(out["ignore_errors"], ["lint.ignore[1]: not accepted"])
        self.assertEqual(lw.settings({"lint": {"ignore": "x"}})["ignore_errors"], ["lint.ignore: not a list"])
        self.assertEqual(lw.settings(None)["ignore_errors"], [])

    def test_paths_stay_inside(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertIsNotNone(lint_safe.inside(tmp, "a/b.yml"))
            self.assertIsNone(lint_safe.inside(tmp, "../b.yml"))
            self.assertIsNone(lint_safe.inside(tmp, str(Path(tmp).parent)))


if __name__ == "__main__":
    unittest.main()
