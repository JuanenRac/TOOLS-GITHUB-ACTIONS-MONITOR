# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The classifier of the failures of the exchange of an OIDC token, read from the log of a red run."""
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
import _timing  # noqa: E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_runlog  # noqa: E402

STAMP = "2026-01-05T10:00:00.1234567Z "
LOGS = {
    "aws": ("Error: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity", "trust_denied", "aws -"),
    "aws_provider": ("Error: No OpenIDConnect provider found in your account for https://token.actions.githubusercontent.com", "provider_missing", "aws -"),
    "azure": ("AADSTS70021: No matching federated identity record found for presented assertion. Assertion Issuer: 'https://token.actions.githubusercontent.com/'. Assertion Subject: 'repo:o/r:ref:refs/heads/main'. Assertion Audience: 'api://AzureADTokenExchange'.",
              "trust_denied", "azure repo:o/r:ref:refs/heads/main"),
    "azure_app": ("AADSTS700016: Application with identifier 'x' was not found in the directory", "provider_missing", "azure -"),
    "azure_time": ("AADSTS700024: Client assertion is not within its valid time range", "token_expired", "azure -"),
    "gcp": ("Error: The given credential is rejected by the attribute condition.", "trust_denied", "gcp -"),
    "gcp_perm": ("Permission 'iam.serviceAccounts.getAccessToken' denied on resource (or it may not exist)", "permission_denied", "gcp -"),
    "octo": ("Error: octo-sts: unauthorized: no trust policy found for this subject", "trust_denied", "octo-sts -"),
    "audience": ("Error: Incorrect token audience", "audience_mismatch", "any -"),
    "none": ("Error: Unable to get ACTIONS_ID_TOKEN_REQUEST_URL env variable", "no_token_permission", "any -"),
    "expired": ("Error: the ID token has expired", "token_expired", "any -"),
}


def rules_on(rule):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    return rules


class Exchange(unittest.TestCase):
    def test_each_failure_is_classified_with_its_provider_and_subject(self):
        for name, (line, kind, detail) in LOGS.items():
            found = lint_runlog.lint_log(STAMP + line + "\n", "red.txt", rules_on("oidc_exchange"))
            self.assertEqual([(f["kind"], f["detail"]) for f in found], [(kind, detail)], name)

    def test_off_by_default_and_the_same_failure_is_said_once(self):
        text = "".join(STAMP + LOGS["aws"][0] + "\n" for _ in range(5))
        self.assertEqual(lint_runlog.lint_log(text, "red.txt", lw.settings(None)["rules"]), [])
        self.assertEqual(len(lint_runlog.lint_log(text, "red.txt", rules_on("oidc_exchange"))), 1)

    def test_an_ordinary_red_log_gives_nothing(self):
        self.assertEqual(lint_runlog.lint_log(STAMP + "Error: process completed with exit code 1\n" + STAMP + "npm ERR! code ELIFECYCLE\n", "red.txt", rules_on("oidc_exchange")), [])

    def test_a_hostile_log_does_not_hold_the_reader(self):
        text = ("OIDC " + "id-token " * 20000 + "\n") * 500 + ("audience " + "x" * 90000 + "\n") * 100
        start = time.perf_counter()
        lint_runlog.lint_log(text, "red.txt", rules_on("oidc_exchange"))
        self.assertLess(time.perf_counter() - start, _timing.limit(10))


    def test_the_guide_names_the_rule_in_the_eight_languages(self):
        for suffix in ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por"):
            text = (HERE / "docs" / f"CONSOLE_TOOLS{suffix}.md").read_text(encoding="utf-8")
            self.assertIn("`lint.rules.oidc_exchange.enabled`", text, suffix)


if __name__ == "__main__":
    unittest.main()
