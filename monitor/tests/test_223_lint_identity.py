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
            self.assertIn("`lint.rules.oidc_subject.enabled`", text, suffix)
            self.assertIn("`lint.rules.oidc_untrusted_action.enabled`", text, suffix)


class Subject(unittest.TestCase):
    """`oidc_subject`: a weak claim for another reason than a missing environment (an event that outsiders start, the token permission given to the whole file)."""

    def found(self, text, rule="oidc_subject"):
        return [(f["kind"], f["detail"]) for f in lw.lint_text(text, "d.yml", rules_on(rule))]

    def test_it_is_off_by_default(self):
        self.assertFalse(lw.settings(None)["rules"]["oidc_subject"]["enabled"])
        self.assertEqual([f for f in lw.lint_text(workflow(AWS, "issue_comment"), "d.yml", lw.settings(None)["rules"]) if f["rule"] == "oidc_subject"], [])

    def test_an_event_that_outsiders_start_is_named(self):
        self.assertEqual(self.found(workflow("    environment: production\n" + AWS, "issue_comment")), [("outsider_event", "aws issue_comment")])
        self.assertEqual(self.found(workflow(AWS, "[push, workflow_run]")), [("outsider_event", "aws workflow_run")])

    def test_the_permission_given_to_the_whole_file_is_named(self):
        top = "name: x\non: push\npermissions:\n  id-token: write\njobs:\n  d:\n    runs-on: x\n    environment: prod\n    steps:\n      - uses: azure/login@v2\n"
        self.assertEqual(self.found(top), [("workflow_level", "azure")])
        self.assertEqual(self.found(top.replace("    environment: prod\n", "    environment: prod\n    permissions:\n      id-token: write\n")), [])

    def test_a_calm_file_is_not_reported_and_the_two_rules_do_not_repeat_each_other(self):
        self.assertEqual(self.found(workflow("    environment: production\n" + AWS)), [])
        self.assertEqual(self.found(workflow(AWS)), [])      # no environment: that is oidc_identity's to say
        self.assertEqual(self.found(workflow(AWS, "issue_comment"), "oidc_identity"), [("no_environment", "aws")])


SHA = "a" * 40


class Trust(unittest.TestCase):
    """`oidc_untrusted_action`: the trust policy of the cloud. A third-party action in a job that can ask for the identity token is trusted only when it is pinned by commit and its owner is listed."""

    def found(self, text, owners=None):
        rules = rules_on("oidc_untrusted_action")
        if owners is not None:
            rules["_lists"] = {"cloud_trust_owners": owners}
        return [(f["kind"], f["detail"]) for f in lw.lint_text(text, "d.yml", rules)]

    def job(self, *steps, token=True):
        head = "    permissions:\n      id-token: write\n" if token else ""
        return workflow(head + "    steps:\n" + "".join(f"      - uses: {s}\n" for s in steps))

    def test_it_is_off_by_default_and_the_default_trusts_nobody(self):
        self.assertFalse(lw.settings(None)["rules"]["oidc_untrusted_action"]["enabled"])
        self.assertEqual(self.found(self.job("aws-actions/configure-aws-credentials@" + SHA)), [("owner_not_listed", "aws-actions/configure-aws-credentials@" + SHA)])

    def test_a_pinned_action_of_a_listed_owner_is_trusted_and_the_rest_is_reported(self):
        listed = ["Aws-Actions"]
        self.assertEqual(self.found(self.job("aws-actions/configure-aws-credentials@" + SHA), listed), [])
        self.assertEqual(self.found(self.job("aws-actions/configure-aws-credentials@v4"), listed), [("not_pinned", "aws-actions/configure-aws-credentials@v4")])
        self.assertEqual(self.found(self.job("other/tool@" + SHA), listed), [("owner_not_listed", "other/tool@" + SHA)])
        self.assertEqual(self.found(self.job("other/tool@v1"), listed), [("not_pinned", "other/tool@v1")])

    def test_only_jobs_that_can_ask_for_the_token_count_and_local_things_are_not_third_party(self):
        self.assertEqual(self.found(self.job("other/tool@v1", token=False)), [])
        self.assertEqual(self.found(self.job("./local", "docker://alpine:3", "plain@v1")), [])
        top = "name: x\non: push\npermissions:\n  id-token: write\njobs:\n  d:\n    runs-on: x\n    steps:\n      - uses: other/tool@v1\n"
        self.assertEqual(self.found(top), [("not_pinned", "other/tool@v1")])

    def test_it_only_reports_and_the_list_is_read_from_the_settings(self):
        cfg = lw.settings({"lint": {"cloud_trust_owners": ["me", 5, "x" * 400], "rules": {"oidc_untrusted_action": {"enabled": True}}}})
        self.assertEqual(cfg["rules"]["_lists"]["cloud_trust_owners"], ["me"])
        found = lw.lint_text(self.job("me/tool@" + SHA), "d.yml", cfg["rules"])
        self.assertEqual([f for f in found if f["rule"] == "oidc_untrusted_action"], [])
        self.assertIn(lint_identity.untrusted(self.job("x/y@v1").split("\n"), [])[0][2], ("not_pinned",))

    def test_a_hostile_file_does_not_hold_the_linter(self):
        import time
        text = "on: push\njobs:\n" + "".join(f"  j{i}:\n    permissions:\n      id-token: write\n    steps:\n" + "".join(f"      - uses: o{n}/a@v{n}\n" for n in range(20)) for i in range(150))
        started = time.monotonic()
        lw.lint_text(text, "d.yml", rules_on("oidc_untrusted_action"))
        self.assertLess(time.monotonic() - started, 30)


if __name__ == "__main__":
    unittest.main()
