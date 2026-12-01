# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The hygiene rules of the workflow linter: every one finds its mistake, leaves a correct file alone and is off until it is switched on."""
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_hygiene  # noqa: E402

SHA = "a" * 40


def only(rule, lists=None):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    if lists is not None:
        rules["_lists"] = lists
    return rules


def job(steps, on="push"):
    return "on: [" + on + "]\njobs:\n  t:\n    runs-on: x\n    steps:\n" + steps


def run(command):
    return job("      - run: " + command + "\n")


def gate(extra):
    return "on: [push]\njobs:\n  a:\n    runs-on: x\n  all-green:\n    needs: [a]\n    if: always()\n    runs-on: x\n    steps:\n      - run: " + extra + "\n"


# rule: (texts that must be found, texts that must not)
CASES = {
    "false_green": (
        (run("make || exit 0"), run("make || :"), run("make; true"), run("flake8 --exit-zero ."), run("jest --passWithNoTests"), run("trivy --exit-code 0 ."),
         job("      - uses: a/b@v1\n        with:\n          fail_ci_if_error: false\n"), job("      - uses: a/b@v1\n        with:\n          soft_fail: true\n"), gate("echo ok")),
        (run("make"), run("exit 0"), run("test -f x || exit 1"), run("trivy --exit-code 1 ."), gate("test '${{ needs.a.result }}' = success"), gate("echo '${{ toJSON(needs) }}'"),
         job("      - uses: a/b@v1\n        with:\n          fail_ci_if_error: true\n"))),
}


class Rules(unittest.TestCase):
    def test_each_rule_finds_and_leaves_alone(self):
        for rule, (bad, good) in CASES.items():
            for text in bad:
                self.assertTrue(lw.lint_text(text, rules=only(rule)), (rule, text))
            for text in good:
                self.assertEqual(lw.lint_text(text, rules=only(rule)), [], (rule, text))

    def test_every_rule_is_off_by_default_and_has_a_case(self):
        rules = lw.settings(None)["rules"]
        for rule in lint_hygiene.RULES:
            self.assertFalse(rules[rule]["enabled"], rule)
            self.assertIn(rule, CASES)

    def test_a_hostile_file_is_fast(self):
        rules = lw.settings(None)["rules"]
        for rule in lint_hygiene.RULES:
            rules[rule]["enabled"] = True
        text = job(("      - run: " + "|| ; --exit-code https://a/" * 100 + "\n") * 300)
        start = time.time()
        lw.lint_text(text, rules=rules)
        self.assertLess(time.time() - start, 20)


if __name__ == "__main__":
    unittest.main()
