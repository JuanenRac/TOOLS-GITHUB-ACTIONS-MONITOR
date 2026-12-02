# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The supply rules of the workflow linter: every one finds its mistake, leaves a correct file alone and is off until it is switched on."""
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_supply  # noqa: E402


def only(rule, **actions):
    rules = lw.settings({"lint": {"actions": actions}})["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    return rules


def job(steps, on="[push]", head="name: n\n", named="    name: j\n"):
    return head + "on: " + on + "\njobs:\n  t:\n" + named + "    runs-on: x\n    steps:\n" + steps


# rule: (texts that must be found, texts that must not)
CASES = {
    "cache_write_privileged": (
        (job("      - uses: actions/cache@v4\n", "[release]"), job("      - uses: actions/setup-node@v4\n        with:\n          cache: npm\n      - run: npm publish\n")),
        (job("      - uses: actions/cache@v4\n"), job("      - uses: actions/cache@v4\n        with:\n          lookup-only: true\n", "[release]"), job("      - uses: actions/setup-node@v4\n", "[release]"))),
    "unnamed_definition": ((job("      - run: a\n", head=""), job("      - run: a\n", named="")), (job("      - run: a\n"),)),
    "dynamic_vars": ((job("      - run: echo ${{ vars[matrix.name] }}\n"),), (job("      - run: echo ${{ vars['A'] }} ${{ vars.B }}\n"),)),
    "escalation_pair": (
        (job("      - run: a\n        env:\n          K: ${{ secrets.KEY }}\n", "[issue_comment]", "name: n\npermissions:\n  contents: write\n"),),
        (job("      - run: a\n        env:\n          K: ${{ secrets.KEY }}\n", "[push]", "name: n\npermissions:\n  contents: write\n"),
         job("      - run: a\n        env:\n          K: ${{ secrets.GITHUB_TOKEN }}\n", "[issues]", "name: n\npermissions:\n  issues: write\n"))),
}


class SupplyRules(unittest.TestCase):
    def test_every_rule_is_off(self):
        for rule in lint_supply.RULES:
            self.assertFalse(lw.settings(None)["rules"][rule]["enabled"], rule)

    def test_each_rule_finds_its_mistake_and_only_that(self):
        for rule, (bad, good) in CASES.items():
            for text in bad:
                self.assertTrue(lw.lint_text(text, "ci.yml", only(rule)), (rule, text))
            for text in good:
                self.assertEqual(lw.lint_text(text, "ci.yml", only(rule)), [], (rule, text))

    def test_the_lists_of_actions(self):
        text = job("      - uses: Bad/Tool@v1\n      - uses: actions/checkout@v4\n      - uses: ./local\n")
        found = lw.lint_text(text, "ci.yml", only("forbidden_action", forbidden=["bad/*", "(("]))
        self.assertEqual([(f["detail"], f["kind"]) for f in found], [("Bad/Tool@v1", "forbidden")])
        found = lw.lint_text(text, "ci.yml", only("forbidden_action", allowed=["actions/*"]))
        self.assertEqual([f["kind"] for f in found], ["not_allowed"])
        self.assertEqual(lw.lint_text(text, "ci.yml", only("forbidden_action")), [])

    def test_dependabot_that_runs_external_code(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder) / ".github"
            (base / "workflows").mkdir(parents=True)
            (base / "dependabot.yml").write_text("version: 2\nupdates:\n  - package-ecosystem: pip\n    insecure-external-code-execution: allow\n", encoding="utf-8")
            found = lw.lint_path(folder, only("dependabot_exec"))
            self.assertEqual([(f["rule"], f["line"]) for f in found], [("dependabot_exec", 4)])
            self.assertEqual(lw.lint_path(folder, only("unnamed_definition")), [])


if __name__ == "__main__":
    unittest.main()
