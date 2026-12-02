# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rule of the workflow linter about the identities that a job takes from a cloud by OIDC, and the inventory of them."""
import contextlib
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
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_identity  # noqa: E402


def rules_on(rule):
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == rule
    return rules


def workflow(job, events="push"):
    return f"name: x\non: {events}\njobs:\n  deploy:\n    runs-on: ubuntu-latest\n{job}"


AWS = ("    permissions:\n      id-token: write\n    steps:\n      - uses: aws-actions/configure-aws-credentials@v4\n        with:\n          role-to-assume: ${{ vars.ROLE }}\n")


class Identity(unittest.TestCase):
    def found(self, text):
        return [(f["kind"], f["detail"]) for f in lw.lint_text(text, "d.yml", rules_on("oidc_identity"))]

    def test_a_job_with_no_environment_is_reported_by_what_its_subject_is(self):
        self.assertEqual(self.found(workflow(AWS)), [("no_environment", "aws")])
        self.assertEqual(self.found(workflow(AWS, "pull_request")), [("pull_request_subject", "aws")])

    def test_an_environment_or_no_id_token_is_not_reported(self):
        self.assertEqual(self.found(workflow("    environment: production\n" + AWS)), [])
        self.assertEqual(self.found(workflow("    environment:\n      name: production\n" + AWS)), [])
        self.assertEqual(self.found(workflow(AWS.replace("id-token: write", "contents: read"))), [])
        self.assertEqual(self.found(workflow("    steps:\n      - uses: actions/checkout@v4\n")), [])

    def test_the_permission_may_be_at_the_top(self):
        text = "name: x\non: push\npermissions:\n  id-token: write\njobs:\n  d:\n    runs-on: x\n    steps:\n      - uses: azure/login@v2\n"
        self.assertEqual(self.found(text), [("no_environment", "azure")])

    def test_off_by_default_and_the_inventory_names_the_subject(self):
        self.assertFalse(lw.settings(None)["rules"]["oidc_identity"]["enabled"])
        self.assertEqual([f for f in lw.lint_text(workflow(AWS), "d.yml", lw.settings(None)["rules"]) if f["rule"] == "oidc_identity"], [])
        item = lint_identity.inventory(workflow("    environment: production\n" + AWS).split("\n"))[0]
        self.assertEqual((item["job"], item["provider"], item["environment"], item["subject"]), ("deploy", "aws", "production", "repo:<owner>/<repo>:environment:production"))
        self.assertEqual(lint_identity.inventory(workflow(AWS, "pull_request").split("\n"))[0]["subject"], "repo:<owner>/<repo>:pull_request")

    def test_the_command_prints_the_inventory(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / ".github" / "workflows").mkdir(parents=True)
            (Path(folder) / ".github" / "workflows" / "d.yml").write_text(workflow(AWS), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = lw.main(["--oidc-inventory", folder])
        self.assertEqual(code, 0)
        data = json.loads(out.getvalue())
        self.assertEqual([(x["file"], x["job"], x["provider"]) for x in data], [("d.yml", "deploy", "aws")])

    def test_the_guide_names_the_rule_and_the_flag_in_the_eight_languages(self):
        for suffix in ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por"):
            text = (HERE / "docs" / f"CONSOLE_TOOLS{suffix}.md").read_text(encoding="utf-8")
            self.assertIn("`lint.rules.oidc_identity.enabled`", text, suffix)
            self.assertIn("`--oidc-inventory`", text, suffix)


if __name__ == "__main__":
    unittest.main()
