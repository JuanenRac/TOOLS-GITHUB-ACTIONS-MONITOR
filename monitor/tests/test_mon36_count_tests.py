# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The count of the tests by the runner: the record, the label exact/approx in the eight READMEs and the badge, the check of tools/count_tests.py and the workflow that measures it in the CI."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

import _testenv  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent.parent
TOOLS = ROOT / "tools"
LANGS = (("", "en"), ("_spa", "es"), ("_deu", "de"), ("_fra", "fr"), ("_ita", "it"), ("_jpn", "ja"), ("_zho", "zh"), ("_por", "pt"))


@unittest.skipUnless((TOOLS / "count_tests.py").is_file() and (ROOT / "README.md").is_file(), "the tools and the READMEs of the repository do not travel in the zip")
class TheCountOfTheRunner(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(TOOLS))
        self.addCleanup(sys.path.remove, str(TOOLS))
        import count_tests
        import make_glance
        self.count, self.glance = count_tests, make_glance

    def report(self, count, method="exact"):
        return {"schema": 1, "measured_in": "actions", "repos": {self.count.NAME: {"count": count, "method": method, "kinds": {"python": count}}}}

    def test_the_record_is_an_exact_runner_count(self):
        record = self.count.load_record()
        self.assertIsNotNone(record)
        self.assertEqual(record["method"], "exact")
        self.assertIsInstance(record["count"], int)

    def test_every_readme_has_one_badge_one_row_and_both_say_the_label(self):
        for tail, lang in LANGS:
            text = (ROOT / f"README{tail}.md").read_text(encoding="utf-8")
            label = self.glance.L[lang]
            self.assertEqual(len(re.findall(r"badge/Tests-", text)), 1, tail)
            self.assertIn("(exact)", text, tail)
            self.assertIn(label["exact"], text, tail)
            self.assertTrue(label["approx"] and label["approx"] != label["exact"], lang)

    def test_the_check_passes_with_the_record_and_fails_when_an_exact_count_differs(self):
        record = self.count.load_record()["count"]
        self.assertEqual(self.count.check(self.report(record)), 0)
        self.assertEqual(self.count.check(self.report(record + 1)), 1)

    def test_an_approx_report_only_warns(self):
        self.assertEqual(self.count.check(self.report(1, "approx")), 0)

    def test_a_report_without_a_count_fails(self):
        self.assertEqual(self.count.check({"schema": 1, "repos": {}}), 1)

    def test_the_badge_and_the_row_of_an_estimate_say_approx(self):
        facts = {"tests": 77, "tests_method": "approx"}
        self.assertIn("Tests-77_approx-yellow", self.glance.tests_badge(facts))
        self.assertIn("(approx)", self.glance.tests_badge(facts))
        again = self.glance.with_badge(self.glance.tests_badge({"tests": 5, "tests_method": "exact"}), facts)
        self.assertEqual(again.count("Tests-"), 1)
        self.assertIn("approx", self.glance.block("en", {**facts, "version": "1", "settings": 1, "systems": "x", "pythons": "y", "maturity": "functional"}))

    def test_the_record_is_only_written_from_an_exact_count(self):
        with tempfile.TemporaryDirectory() as folder:
            original = self.count.RECORD
            self.count.RECORD = Path(folder) / "test_counts.json"
            try:
                with self.assertRaises(SystemExit):
                    self.count.write_record(self.report(10, "approx"))
                self.assertFalse(self.count.RECORD.exists())
                self.count.write_record(self.report(10))
                self.assertEqual(self.count.load_record()["count"], 10)
                self.assertEqual(json.loads(self.count.RECORD.read_text(encoding="utf-8"))["repos"][self.count.NAME]["method"], "exact")
            finally:
                self.count.RECORD = original

    def test_the_reader_finds_the_bold_row_of_every_language(self):
        import test_count_reader as reader
        for text in ("| **Tests** | 12 tests, x |", "| **Pruebas** | 12 tests |", "| **Test** | 12 test |", "| **Testes** | 12 testes |", "| **测试** | 12 个测试 |", "| **テスト** | テスト 12 件 |"):
            self.assertEqual(reader.ROW.findall(text), ["12"], text)

    def test_the_workflow_measures_with_the_runner_checks_and_is_called_by_the_ci(self):
        flow = (ROOT / ".github" / "workflows" / "count-tests.yml").read_text(encoding="utf-8")
        for needle in ("workflow_call:", "workflow_dispatch:", "contents: read", "persist-credentials: false", "count_tests.py measure", "count_tests.py check", "name: test-counts"):
            self.assertIn(needle, flow)
        self.assertNotIn("pull_request_target", flow)
        self.assertIn("uses: ./.github/workflows/count-tests.yml", (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
