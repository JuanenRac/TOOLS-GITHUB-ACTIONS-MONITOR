# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The one shape of a finding of the workflow linter: line range, category, severity and confidence apart, and an extract that never carries a secret."""
import contextlib
import hashlib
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
from github_actions_monitor import i18n  # noqa: E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_model, lint_registry  # noqa: E402

KEYS = {"col", "end_col", "observed", "expected", "fingerprint", "file", "line", "end_line", "rule", "category", "severity", "confidence", "detail", "kind", "snippet"}
TOKEN = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"
TEXT = ("name: CI\non: [push]\njobs:\n  t:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: echo \"${{ github.head_ref }}\"\n"
        "      - uses: someone/thing@v1  # " + TOKEN + "\n\n  u:\n    runs-on: ubuntu-latest\n")


def all_rules():
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = True
    return rules


class Model(unittest.TestCase):
    def setUp(self):
        self.found = lw.lint_text(TEXT, "ci.yml", all_rules())

    def test_every_finding_has_the_same_shape(self):
        self.assertTrue(self.found)
        for item in self.found:
            self.assertTrue(KEYS <= set(item), item)
            self.assertIn(item["category"], lint_registry.CATEGORIES)
            self.assertIn(item["confidence"], lint_registry.CONFIDENCES)
            self.assertIn(item["severity"], lw.SEVERITIES)
            self.assertGreaterEqual(item["end_line"], item["line"])

    def test_the_registry_is_the_source_of_the_rules_of_the_engine(self):
        self.assertEqual(tuple(lint_registry.RULES), lw.RULES)
        self.assertEqual(lw.DEFAULT_SEVERITY["secrets_in_clear"], "bad")
        self.assertIn("archived_action", lw.OPTIONAL)
        self.assertNotIn("injection", lw.OPTIONAL)

    def test_every_rule_has_complete_metadata_in_the_eight_languages(self):
        locales = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in (HERE / "assets" / "locales").glob("*.json")}
        self.assertEqual(len(locales), 8)
        for rule in lw.RULES:
            data = lint_registry.metadata(rule, lambda key: locales["en"][key])
            self.assertIn(data["category"], lint_registry.CATEGORIES)
            self.assertIn(data["severity"], lint_registry.SEVERITIES)
            self.assertIn(data["confidence"], lint_registry.CONFIDENCES)
            self.assertTrue(data["reference"].startswith("https://docs.github.com/"), rule)
            for lang, texts in locales.items():
                for key in (data["title_key"], data["fix_key"]):
                    self.assertTrue(texts.get(key), (lang, key))

    def test_the_extract_is_the_line_and_is_empty_when_it_could_hold_a_secret(self):
        by_line = {(f["rule"], f["line"]): f for f in self.found}
        self.assertEqual(by_line[("unpinned_uses", 7)]["snippet"], "- uses: actions/checkout@v4")
        self.assertEqual(by_line[("unpinned_uses", 9)]["snippet"], "")
        self.assertEqual(by_line[("secrets_in_clear", 9)]["snippet"], "")
        self.assertNotIn(TOKEN, repr(self.found))

    def test_a_finding_about_a_job_covers_its_block_and_one_about_the_file_has_no_extract(self):
        spans = {f["detail"]: (f["line"], f["end_line"]) for f in self.found if f["rule"] == "no_timeout"}
        self.assertEqual(spans, {"t": (4, 9), "u": (11, 12)})
        self.assertEqual([f["snippet"] for f in self.found if f["rule"] == "permissions"], [""])

    def test_confidence_follows_the_class_and_not_the_severity(self):
        self.assertEqual(lint_registry.confidence("secrets_in_clear", "known_pattern"), "high")
        self.assertEqual(lint_registry.confidence("secrets_in_clear", "unknown_value"), "low")
        self.assertEqual(lint_registry.confidence("pr_target"), "medium")


class Fingerprint(unittest.TestCase):
    def marks(self, text, name="ci.yml"):
        return {(f["rule"], f["detail"]): f["fingerprint"] for f in lw.lint_text(text, name, all_rules()) if f["rule"] != "no_timeout"}

    def test_it_survives_lines_added_above_a_new_tag_and_the_long_path(self):
        before = self.marks(TEXT)
        moved = self.marks("# a note\n\n" + TEXT.replace("checkout@v4", "checkout@v5"), ".github/workflows/ci.yml")
        self.assertEqual({k[0]: v for k, v in before.items()}["permissions"], moved[("permissions", "missing")])
        self.assertEqual(before[("unpinned_uses", "actions/checkout@v4")], moved[("unpinned_uses", "actions/checkout@v5")])
        self.assertEqual(before[("injection", "")], moved[("injection", "")])

    def test_two_equal_lines_have_two_fingerprints_and_all_differ(self):
        found = lw.lint_text(TEXT + "    steps:\n      - uses: actions/checkout@v4\n", "ci.yml", all_rules())
        marks = [f["fingerprint"] for f in found]
        self.assertEqual(len(marks), len(set(marks)))

    def test_the_value_of_a_secret_is_not_part_of_it(self):
        base = "on: [push]\nenv:\n  API_TOKEN: {}\n"
        one, two = (lw.lint_text(base.format(v), "ci.yml") for v in (TOKEN, TOKEN[:-4] + "zzzz"))
        self.assertEqual([f["fingerprint"] for f in one], [f["fingerprint"] for f in two])

    def test_recipe_1_never_changes_silently(self):
        text = "1\x1finjection\x1fci.yml\x1fx\x1f0"
        self.assertEqual(lint_model.fingerprint("injection", ".github/workflows/ci.yml", "x"), "1:" + hashlib.sha256(text.encode()).hexdigest()[:32])


class Span(unittest.TestCase):
    def setUp(self):
        self.found = lw.lint_text(TEXT, "ci.yml", all_rules())
        self.lines = TEXT.split("\n")

    def cut(self, item):
        return self.lines[item["line"] - 1][item["col"] - 1:item["end_col"] - 1]

    def test_the_span_is_what_was_matched_and_both_sides_are_said(self):
        by = {(f["rule"], f["line"]): f for f in self.found}
        uses, injection = by[("unpinned_uses", 7)], by[("injection", 8)]
        self.assertEqual((self.cut(uses), uses["observed"], uses["expected"]), ("actions/checkout@v4", "@v4", "@<40-hex commit SHA>"))
        self.assertEqual((self.cut(injection), injection["observed"]), ("${{ github.head_ref }}", "${{ github.head_ref }}"))
        self.assertEqual(by[("permissions", 1)]["observed"], "")

    def test_a_secret_shows_neither_its_value_nor_its_length(self):
        item = [f for f in self.found if f["rule"] == "secrets_in_clear"][0]
        self.assertEqual(item["col"], item["end_col"])
        self.assertEqual(item["observed"], "github_token: ***")
        named = lw.lint_text("env:\n  API_TOKEN: " + "q9Zr7LmV3xTb2WkP8sYd4NcA6hGj" + "\n", "ci.yml")
        item = [f for f in named if f["rule"] == "secrets_in_clear"][0]
        self.assertEqual((item["col"], item["end_col"], item["observed"]), (3, 12, "API_TOKEN: ***"))

    def test_details_prints_span_both_sides_and_the_fix_in_the_language_chosen(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "ci.yml").write_text(TEXT, encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                lw.main([folder, "--details", "--lang", "es"])
        self.addCleanup(i18n.set_language, "en")
        self.assertIn("encontrado: @v4", out.getvalue())
        self.assertIn("se espera: @<40-hex commit SHA>", out.getvalue())
        self.assertIn("Fija la acci", out.getvalue())
        self.assertNotIn(TOKEN, out.getvalue())


if __name__ == "__main__":
    unittest.main()
