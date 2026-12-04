# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""An example of every rule of the workflow linter, run in the CI: the fixture has one workflow text for each rule that reports from the text alone, and names under `_context` what each of the others needs
(a local folder, GitHub, a log, an external tool, a policy or your own lists) with the test file that runs it. A new rule without an example or a named place fails here."""
import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_registry  # noqa: E402

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "lint_rule_examples.json"
NEEDS = ("folder", "online", "log", "external", "policy", "lists")
DATA = json.loads(FIXTURE.read_text(encoding="utf-8"))
EXAMPLES = {name: entry for name, entry in DATA.items() if not name.startswith("_")}
CONTEXT = DATA["_context"]


def rules_on(*only):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = (name in only) if only else name != "archived_action"
    return rules


class Examples(unittest.TestCase):
    def test_every_rule_has_an_example_or_says_what_it_needs(self):
        names = set(lint_registry.RULES)
        self.assertEqual(names - set(EXAMPLES) - set(CONTEXT), set(), "a rule with neither an example nor a named place where it is run")
        self.assertEqual(set(EXAMPLES) & set(CONTEXT), set(), "a rule that has an example does not need a context")
        self.assertEqual((set(EXAMPLES) | set(CONTEXT)) - names, set(), "an example of a rule that does not exist")

    def test_what_a_rule_needs_is_one_of_the_known_things_and_its_test_file_runs_it(self):
        for rule, entry in sorted(CONTEXT.items()):
            self.assertIn(entry["needs"], NEEDS, rule)
            self.assertTrue(entry["tests"], rule)
            for name in entry["tests"]:
                path = HERE / "tests" / name
                self.assertTrue(path.is_file(), (rule, name))
                self.assertTrue(re.search(r"\b" + re.escape(rule) + r"\b", path.read_text(encoding="utf-8", errors="replace")) or rule == "shellcheck", (rule, name))

    def test_each_example_makes_its_rule_report_with_every_rule_on(self):
        for rule, entry in sorted(EXAMPLES.items()):
            found = lw.lint_text(entry["text"], "example.yml", rules_on())
            self.assertIn(rule, {f["rule"] for f in found}, rule)
            lines = len(lw.bounded(entry["text"]))
            for finding in found:
                self.assertTrue(1 <= finding["line"] <= max(1, lines), (rule, finding["rule"], finding["line"]))

    def test_each_example_makes_its_rule_report_with_only_that_rule_on(self):
        for rule, entry in sorted(EXAMPLES.items()):
            found = lw.lint_text(entry["text"], "example.yml", rules_on(rule))
            self.assertEqual({f["rule"] for f in found} - {rule}, set(), rule + " asked for other rules")
            self.assertIn(rule, {f["rule"] for f in found}, rule + " alone")

    def test_no_example_reports_when_its_rule_is_off(self):
        for rule, entry in sorted(EXAMPLES.items()):
            others = [name for name in lw.RULES if name != rule]
            found = lw.lint_text(entry["text"], "example.yml", rules_on(*others))
            self.assertNotIn(rule, {f["rule"] for f in found}, rule)


if __name__ == "__main__":
    unittest.main()
