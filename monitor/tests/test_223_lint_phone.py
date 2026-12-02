# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rule of the workflow linter about actions that send data about the run to a service of their maker: a table of known cases with its host, licence and source, lists of the person, no network."""
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_phone  # noqa: E402


def only(lists=None):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == "phone_home_action"
    if lists:
        rules["_lists"] = lists
    return rules


def found(steps, lists=None):
    text = "on: push\njobs:\n  t:\n    runs-on: x\n    steps:\n" + steps
    return [(f["detail"], f["kind"]) for f in lw.lint_text(text, "ci.yml", only(lists)) if f["rule"] == "phone_home_action"]


class PhoneHome(unittest.TestCase):
    def test_off_by_default(self):
        self.assertFalse(lw.settings(None)["rules"]["phone_home_action"]["enabled"])
        self.assertEqual([f for f in lw.lint_text("      - uses: codecov/codecov-action@v5\n", "ci.yml", lw.settings(None)["rules"]) if f["rule"] == "phone_home_action"], [])

    def test_a_known_action_is_named_with_its_host(self):
        self.assertEqual(found("      - uses: codecov/codecov-action@v5\n"), [("codecov/codecov-action@v5 codecov.io", "known")])
        self.assertEqual(found("      - uses: Step-Security/harden-runner@v2\n"), [("Step-Security/harden-runner@v2 stepsecurity.io", "known")])

    def test_the_scorecard_only_when_it_publishes(self):
        self.assertEqual(found("      - uses: ossf/scorecard-action@v2\n        with:\n          results_file: r.sarif\n"), [])
        self.assertEqual(len(found("      - uses: ossf/scorecard-action@v2\n        with:\n          publish_results: true\n")), 1)

    def test_the_lists_of_the_person(self):
        self.assertEqual(found("      - uses: codecov/codecov-action@v5\n", {"phone_home_allowed": ["Codecov/Codecov-Action"]}), [])
        self.assertEqual(found("      - uses: acme/report@v1\n      - uses: acme/other@v1\n", {"phone_home_actions": ["acme/report"]}), [("acme/report@v1 listed", "listed")])
        self.assertEqual(found("      - uses: ./local\n      - uses: actions/checkout@v4\n"), [])

    def test_a_copy_that_moves_its_tags_is_named_unless_it_is_a_commit(self):
        lists = {"phone_home_mirrors": ["Mirrors/*"]}
        sha = "a" * 40
        self.assertEqual(found("      - uses: mirrors/checkout@v4\n", lists), [("mirrors/checkout@v4 mirror", "mirror")])
        self.assertEqual(found(f"      - uses: mirrors/checkout@{sha}\n", lists), [])
        self.assertEqual(found("      - uses: actions/checkout@v4\n", lists), [])
        self.assertEqual(found("      - uses: mirrors/checkout@v4\n"), [])
        self.assertEqual(found("      - uses: mirrors/checkout@v4\n", {**lists, "phone_home_allowed": ["mirrors/checkout"]}), [])

    def test_the_table_has_every_column_and_is_in_the_guide_in_the_eight_languages(self):
        for name, row in lint_phone.TABLE.items():
            host, sent, licence, source, _only = row
            self.assertTrue(host and sent and re.match(r"^[A-Za-z0-9.+-]+\Z", licence), name)
            self.assertEqual(source, "https://github.com/" + name)
        for suffix in ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por"):
            text = (HERE / "docs" / f"CONSOLE_TOOLS{suffix}.md").read_text(encoding="utf-8")
            for name, row in lint_phone.TABLE.items():
                self.assertIn(f"| `{name}` | {row[0]} |", text, (suffix, name))
                self.assertIn(row[2], text.split(f"| `{name}` |", 1)[1].split("\n", 1)[0], (suffix, name))
            self.assertIn("`lint.rules.phone_home_action.enabled`", text, suffix)


if __name__ == "__main__":
    unittest.main()
