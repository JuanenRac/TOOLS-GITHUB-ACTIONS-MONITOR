# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules about cloud identities (OpenID Connect) and about actions that report to somebody or come from a moving mirror: all optional, all off, pure text."""
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_calls, lint_identity  # noqa: E402

SHA = "a" * 40


def only(*rules, config=None):
    rules_ = lw.settings(config)["rules"]
    for name in lw.RULES:
        rules_[name]["enabled"] = name in rules
    return rules_


def flow(extra="", top="", environment="", on="[push]"):
    return ("on: %s\n%sjobs:\n  deploy:\n    runs-on: x\n%s    permissions:\n      id-token: write\n    steps:\n      - uses: aws-actions/configure-aws-credentials@v4\n        with:\n"
            "          role-to-assume: arn:aws:iam::123456789012:role/deploy\n%s") % (on, top, environment, extra)


def found(text, *rules, config=None):
    return [(f["rule"], f["kind"], f["detail"]) for f in lw.lint_text(text, "ci.yml", only(*rules, config=config))]


class Identity(unittest.TestCase):
    def test_the_rules_are_off(self):
        for rule in lint_identity.RULES + lint_calls.RULES:
            self.assertFalse(lw.settings(None)["rules"][rule]["enabled"], rule)

    def test_the_identity_a_step_asks_for_is_listed(self):
        self.assertEqual(found(flow(environment="    environment: prod\n"), "oidc_identity"), [("oidc_identity", "aws", "arn:aws:iam::123456789012:role/deploy")])
        gcp = "on: [push]\njobs:\n  a:\n    permissions:\n      id-token: write\n    steps:\n      - uses: google-github-actions/auth@v2\n        with:\n          workload_identity_provider: projects/1/locations/global/x\n"
        self.assertEqual([k for _r, k, _d in found(gcp, "oidc_identity")], ["gcp"])
        azure = gcp.replace("google-github-actions/auth", "azure/login").replace("workload_identity_provider: projects/1/locations/global/x", "client-id: ${{ secrets.AZ }}")
        self.assertEqual(found(azure, "oidc_identity"), [("oidc_identity", "azure", "secrets.NAME")])

    def test_without_the_identity_token_nothing_is_listed(self):
        self.assertEqual(found(flow(environment="    environment: prod\n").replace("      id-token: write", "      contents: read"), "oidc_identity"), [])
        self.assertEqual(found("on: [push]\njobs:\n  a:\n    steps:\n      - uses: actions/checkout@v4\n", "oidc_identity", "oidc_subject"), [])

    def test_a_weak_claim_says_why(self):
        self.assertEqual([k for _r, k, _d in found(flow(), "oidc_subject")], ["no_environment"])
        self.assertEqual(found(flow(environment="    environment: prod\n"), "oidc_subject"), [])
        self.assertEqual([k for _r, k, _d in found(flow(environment="    environment: prod\n", on="[issue_comment]"), "oidc_subject")], ["outsider_event"])
        wide = flow(environment="    environment: prod\n", top="permissions:\n  id-token: write\n").replace("    permissions:\n      id-token: write\n", "")
        self.assertEqual([k for _r, k, _d in found(wide, "oidc_subject")], ["workflow_level"])

    def test_a_hostile_file_does_not_hold_the_linter(self):
        text = "on: [push]\njobs:\n" + "".join("  j%d:\n    permissions:\n      id-token: write\n    steps:\n      - uses: azure/login@v2\n        with:\n          client-id: %s\n" % (i, "x" * 3000) for i in range(300))
        started = time.monotonic()
        lw.lint_text(text, "ci.yml", only("oidc_identity", "oidc_subject"))
        self.assertLess(time.monotonic() - started, 30)


class CallHome(unittest.TestCase):
    CONFIG = {"lint": {"call_home": {"actions": ["Someone/Reporter", "vendor/*"], "mirrors": ["mirrors/*", "BAD GLOB!"]}}}

    def test_your_own_table_decides(self):
        text = lambda spec: "on: [push]\njobs:\n  a:\n    steps:\n      - uses: %s\n" % spec      # noqa: E731
        self.assertEqual(found(text("someone/reporter@v1"), "call_home_action", config=self.CONFIG), [("call_home_action", "listed", "someone/reporter@v1")])
        self.assertEqual(found(text("vendor/tool/sub@" + SHA), "call_home_action", config=self.CONFIG)[0][1], "listed")
        self.assertEqual(found(text("mirrors/checkout@v4"), "call_home_action", config=self.CONFIG)[0][1], "mirror")
        self.assertEqual(found(text("mirrors/checkout@" + SHA), "call_home_action", config=self.CONFIG), [])
        self.assertEqual(found(text("actions/checkout@v4"), "call_home_action", config=self.CONFIG), [])

    def test_without_a_table_nothing_is_said(self):
        self.assertEqual(found("on: [push]\njobs:\n  a:\n    steps:\n      - uses: vendor/tool@v1\n", "call_home_action"), [])
        self.assertEqual(lint_calls.lists({"actions": ["ok/*", "NOT OK", 5], "mirrors": "x"}), {"actions": ("ok/*",), "mirrors": ()})

    def test_the_guide_names_every_rule_in_the_eight_languages(self):
        for suffix in ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por"):
            text = (HERE / "docs" / f"CONSOLE_TOOLS{suffix}.md").read_text(encoding="utf-8")
            for rule in lint_identity.RULES + lint_calls.RULES:
                self.assertIn(f"`lint.rules.{rule}.enabled`", text, (suffix, rule))


if __name__ == "__main__":
    unittest.main()
