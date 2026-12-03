# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Less noise in the posture without skipping a control: a repository whose own bot approves its pull requests is given the kind `automation`, and unprotected release branches that have not changed
for a long time (`posture.release_stale_days`) go in ONE note instead of one warning each; a branch whose age cannot be read stays a warning."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.families.posture import posture_catalogue as catalogue, posture_checks as checks, posture_engine as engine  # noqa: E402
from github_actions_monitor.families.posture.posture_checks import Unread  # noqa: E402

BASE = "repos/acme/app"
NOW = 1_800_000_000.0


class Fake:
    def __init__(self, answers):
        self.answers = dict(answers)

    def __call__(self, endpoint):
        key = endpoint.partition("?")[0]
        if key not in self.answers:
            raise Unread("missing")
        return self.answers[key]


def day(days_ago):
    import time
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(NOW - days_ago * 86400))


def branches(ages):
    """The default branch protected by a rule, and release branches without protection whose last commit is `ages` days old (None = the answer has no date)."""
    answers = {f"{BASE}/rules/branches/main": [{"type": "deletion"}], f"{BASE}/branches": [{"name": "main"}] + [{"name": f"release/{i}"} for i in range(len(ages))]}
    for i, age in enumerate(ages):
        answers[f"{BASE}/branches/release%2F{i}"] = {"commit": {"commit": {"committer": {"date": day(age)}}}} if age is not None else {}
    return Fake(answers)


def ctx(**cfg):
    return {"cfg": {"release_branches": ["release/*"], **cfg}, "repo_info": {"default_branch": "main"}, "now": NOW}


def release_findings(get, **cfg):
    return [f for f in checks.branch(get, BASE, ctx(**cfg)) if f["check"].startswith("branch.release_")]


def found(get, **cfg):
    return [(f["check"], f["item"]) for f in release_findings(get, **cfg)]


class TheStaleBranches(unittest.TestCase):
    def test_off_by_default_every_branch_is_a_warning(self):
        got = found(branches([400, 3]))
        self.assertEqual([c for c, _ in got if c == "branch.release_unprotected"], ["branch.release_unprotected"] * 2)
        self.assertNotIn("branch.release_stale", [c for c, _ in got])

    def test_the_old_ones_go_in_one_note_and_the_recent_one_stays_a_warning(self):
        got = found(branches([400, 3, 500, 300]), release_stale_days=90)
        self.assertEqual([i for c, i in got if c == "branch.release_unprotected"], ["release/1"])
        self.assertEqual([i for c, i in got if c == "branch.release_stale"], ["3"])

    def test_the_note_names_the_branches_and_never_hides_them(self):
        items = release_findings(branches([400, 500]), release_stale_days=90)
        note = [f for f in items if f["check"] == "branch.release_stale"][0]
        self.assertIn("release/0", note["detail"])
        self.assertIn("release/1", note["detail"])
        self.assertEqual(len(items), 1)

    def test_a_branch_whose_age_cannot_be_read_stays_a_warning(self):
        got = found(branches([None]), release_stale_days=90)
        self.assertEqual(got, [("branch.release_unprotected", "release/0")])

    def test_the_note_is_an_information_of_the_basic_profile(self):
        self.assertEqual(catalogue.CHECKS["branch.release_stale"][:3], ("info", "basic", "branch"))
        self.assertTrue(catalogue.wanted("branch.release_stale", "basic", "standard"))
        self.assertFalse(catalogue.wanted("branch.release_stale", "basic", "sandbox"))


class TheAutomationKind(unittest.TestCase):
    def answers(self, approves):
        return Fake({f"{BASE}/actions/permissions": {"enabled": True, "allowed_actions": "selected", "sha_pinning_required": True},
                     f"{BASE}/actions/permissions/workflow": {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": approves}})

    def test_the_check_is_asked_of_a_standard_repository(self):
        got = checks.actions(self.answers(True), BASE, {"repo_info": {"private": True}})
        self.assertIn("actions.approves_prs", [f["check"] for f in got])

    def test_a_repository_of_the_kind_automation_is_not_asked(self):
        self.assertFalse(catalogue.wanted("actions.approves_prs", "basic", "automation"))
        self.assertTrue(catalogue.wanted("actions.token_write", "basic", "automation"))      # the rest of its baseline stays
        self.assertEqual(engine.kind_of("my-bot-repo", {"types": ["my-bot-repo=automation"]}), "automation")
        self.assertEqual(engine.kind_of("other", {"types": ["my-bot-repo=automation"]}), "standard")

    def test_the_kind_is_accepted_by_the_setting(self):
        from github_actions_monitor.families import posture
        self.assertTrue(posture.TYPE_RE.match("my-bot-repo=automation"))
        self.assertFalse(posture.TYPE_RE.match("my-bot-repo=nothing"))


if __name__ == "__main__":
    unittest.main()
