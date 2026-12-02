# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The number of tests in the README is the count of the test runner (`pytest --collect-only`), kept in docs/test_counts.json and labelled exact. Without that record the glance falls back to the
`test*` methods of every class of the test files, from the source (a class that inherits from a base of its own counts as well), and labels it approx: the runner prints a higher number than the source scan
because each subclass runs the methods it inherits."""
import ast
import sys
import unittest
from pathlib import Path

import _testenv  # noqa: F401

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent.parent / "tools"


def every_test_method():
    total = 0
    for path in sorted(HERE.glob("test_*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if isinstance(node, ast.ClassDef):
                total += sum(1 for f in node.body if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)) and f.name.startswith("test"))
    return total


class TheCountOfTheReadme(unittest.TestCase):
    def setUp(self):
        if not (TOOLS / "make_glance.py").is_file():
            self.skipTest("the tools of the repository do not travel in the zip")
        sys.path.insert(0, str(TOOLS))
        self.addCleanup(sys.path.remove, str(TOOLS))
        import make_glance
        self.glance = make_glance

    def test_the_source_scan_counts_the_classes_with_a_base_of_their_own_too(self):
        counted = self.glance.source_count()
        self.assertEqual(counted, every_test_method())
        only_testcase = 0
        for path in sorted(HERE.glob("test_*.py")):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
                if isinstance(node, ast.ClassDef) and any((isinstance(b, ast.Attribute) and b.attr == "TestCase") or (isinstance(b, ast.Name) and b.id.endswith("TestCase")) for b in node.bases):
                    only_testcase += sum(1 for f in node.body if isinstance(f, ast.FunctionDef) and f.name.startswith("test"))
        self.assertGreater(counted, only_testcase, "the old way of counting left classes out")

    def test_the_glance_says_the_count_of_the_runner_and_that_it_is_exact(self):
        facts = self.glance.facts()
        record = self.glance.measured_count()
        self.assertIsNotNone(record, "docs/test_counts.json is missing: run tools/count_tests.py record")
        self.assertEqual((facts["tests"], facts["tests_method"]), (record, "exact"))
        self.assertGreaterEqual(facts["tests"], self.glance.source_count(), "the runner never counts fewer tests than the source scan")

    def test_without_a_record_the_glance_counts_the_source_and_says_approx(self):
        original = self.glance.RECORD
        self.glance.RECORD = HERE / "no_such_record.json"
        try:
            facts = self.glance.facts()
        finally:
            self.glance.RECORD = original
        self.assertEqual((facts["tests"], facts["tests_method"]), (self.glance.source_count(), "approx"))


if __name__ == "__main__":
    unittest.main()
