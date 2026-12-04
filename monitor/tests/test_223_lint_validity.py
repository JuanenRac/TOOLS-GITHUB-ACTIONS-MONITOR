# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The validity rules of the workflow linter: every one finds its mistake, leaves a correct file alone and is off until it is switched on."""
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_validity  # noqa: E402

SHA = "a" * 40


def only(rule):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    return rules


def two(second):
    return "on: [push]\njobs:\n  build:\n    runs-on: x\n    steps:\n      - run: a\n  test:\n    runs-on: x\n" + second


def job(steps):
    return "on: [push]\njobs:\n  t:\n    runs-on: x\n    steps:\n" + steps


def cron(text):
    return "on:\n  schedule:\n    - cron: '" + text + "'\njobs:\n  t:\n    runs-on: x\n"


def uses(action):
    return job("      - uses: " + action + "\n")


# rule: (texts that must be found, texts that must not)
CASES = {
    "unknown_needs": (
        (two("    needs: biuld\n"), two("    needs: [build, lint]\n"), two("    needs:\n      - nothing\n"), two("    needs: test\n"),
         two("    steps:\n      - run: echo ${{ needs.build.outputs.x }}\n")),
        (two("    needs: build\n    steps:\n      - run: echo ${{ needs.build.outputs.x }}\n"), two("    needs: [BUILD]\n"), two("    needs:\n    - build\n    if: needs.build.result == 'success'\n"),
         two("    steps:\n      - run: cat needs.txt  # needs.build.outputs\n"), "on: [push]\njobs:\n  \"a b\":\n    runs-on: x\n  t:\n    needs: other\n")),
    "unknown_step_ref": (
        (job("      - run: echo ${{ steps.meta.outputs.tag }}\n"), job("      - id: meta\n        run: a\n      - if: steps.mta.outcome == 'failure'\n        run: b\n"),
         job("      - uses: a/b@v1\n        with:\n          id: meta\n      - run: echo ${{ steps.meta.outputs.t }}\n")),
        (job("      - id: meta\n        run: a\n      - run: echo ${{ steps.META.outputs.tag }}\n"), job("      - name: n\n        id: meta\n        run: a\n      - run: echo ${{ steps.meta.conclusion }}\n"),
         job("      - run: grep steps.meta.outputs.tag file\n"), job("      -\n        id: meta\n        run: a\n      - run: echo ${{ steps.meta.outputs.t }}\n"))),
    "duplicate_step_id": (
        (job("      - id: a\n        run: x\n      - id: a\n        run: y\n"),),
        (job("      - id: a\n        run: x\n      - id: b\n        with:\n          id: a\n"), two("    steps:\n      - id: a\n        run: x\n"))),
    "invalid_cron": (
        (cron("* * * * *"), cron("*/2 * * * *"), cron("0 25 * * *"), cron("0 0 * *"), cron("0 0 * * funday"), cron("1,3 * * * *"), cron("0 0 0 * *")),
        (cron("*/5 * * * *"), cron("0 3 * * mon-fri"), cron("15,45 */2 1-15 JAN,jul 0"), cron("5/15 * * * *"), cron("${{ vars.X }}"), "on: [push]\njobs:\n  t:\n    env:\n      cron: x\n")),
    "outdated_action": (
        (uses("actions/checkout@v3"), uses("actions/upload-artifact@v3.1.2"), uses("actions/cache/restore@v3"), uses("actions/setup-python@" + SHA + " # v4.7.0")),
        (uses("actions/checkout@v4"), uses("actions/checkout@" + SHA), uses("actions/checkout@" + SHA + " # v5.0.0"), uses("actions/checkout@main"), uses("someone/checkout@v1"))),
    "typosquat_action": (
        (uses("action/checkout@v4"), uses("actoins/setup-node@v4"), uses("dockers/login-action@v3"), uses("actions/chekout@v4"), uses("actoins/chekout@v4"), uses("docker/login-actoin@v3")),
        (uses("actions/checkout@v4"), uses("my-org/checkout@v1"), uses("actions/cache@v4"), uses("my-org/chekout@v1"), uses("actions/setup-go@v5"), uses("./actions/checkout"), uses("docker://alpine:3"))),
}


class ValidityRules(unittest.TestCase):
    def test_every_rule_has_a_case_and_is_off(self):
        self.assertEqual(sorted(CASES), sorted(lint_validity.RULES))
        for rule in lint_validity.RULES:
            self.assertFalse(lw.settings(None)["rules"][rule]["enabled"], rule)

    def test_each_rule_finds_its_mistake_and_only_that(self):
        for rule, (bad, good) in CASES.items():
            for text in bad:
                self.assertTrue(lw.lint_text(text, "ci.yml", only(rule)), (rule, text))
            for text in good:
                self.assertEqual(lw.lint_text(text, "ci.yml", only(rule)), [], (rule, text))

    def test_the_finding_names_what_is_wrong(self):
        found = lw.lint_text(two("    needs: biuld\n"), "ci.yml", only("unknown_needs"))
        self.assertEqual((found[0]["detail"], found[0]["kind"]), ("biuld", "missing"))
        self.assertEqual(lint_validity.cron_problem("* * * * *"), "too_often")
        self.assertEqual(lint_validity.cron_problem("61 * * * *"), "invalid")

    def test_a_look_alike_name_says_which_part_is_wrong(self):
        kinds = {spec: [f["kind"] for f in lw.lint_text(uses(spec), "ci.yml", only("typosquat_action"))] for spec in ("actoins/setup-node@v4", "actions/chekout@v4", "actoins/chekout@v4", "actions/checkout@v4")}
        self.assertEqual(kinds, {"actoins/setup-node@v4": ["actions/setup-node"], "actions/chekout@v4": ["name:actions/checkout"], "actoins/chekout@v4": ["both:actions/checkout"], "actions/checkout@v4": []})

    def test_the_guide_names_every_rule_in_the_eight_languages(self):
        for suffix in ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por"):
            text = (HERE / "docs" / f"CONSOLE_TOOLS{suffix}.md").read_text(encoding="utf-8")
            for rule in lint_validity.RULES:
                self.assertIn(f"`lint.rules.{rule}.enabled`", text, (suffix, rule))

    def test_a_hostile_file_does_not_hold_the_linter(self):
        rules = lw.settings(None)["rules"]
        for name in lw.RULES:
            rules[name]["enabled"] = name in lint_validity.RULES
        lines = ["      - id: a" + " " * 3000 + "x", "      - run: " + "${{ steps.a" * 300, "        if: " + "needs.a" * 500, "    - cron: '" + "1," * 2000 + "'", "      - uses: " + "a/" * 1500]
        text = "on:\n  schedule:\n" + "    - cron: '" + "1-59," * 700 + "1 * * * *'\n" * 1 + "jobs:\n  t:\n    needs: [" + "a," * 1900 + "a]\n    steps:\n" + "\n".join(lines * 5) + "\n"
        started = time.monotonic()
        lw.lint_text(text, "ci.yml", rules)
        self.assertLess(time.monotonic() - started, 30)


if __name__ == "__main__":
    unittest.main()
