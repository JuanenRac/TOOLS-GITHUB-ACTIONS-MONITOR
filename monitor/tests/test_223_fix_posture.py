# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The audit log of a busy organization is read to the start of the week, and the coverage of harden-runner looks at every job of a run."""
import sys
import unittest
import urllib.parse
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.families.posture import posture_checks as checks  # noqa: E402

NOW = 1_800_000_000


class BusyAuditLog(unittest.TestCase):
    def read(self, filtered):
        asked = []

        def get(endpoint):
            phrase = dict(urllib.parse.parse_qsl(endpoint.split("?", 1)[1]))["phrase"]
            asked.append(phrase)
            if phrase.startswith("action:"):
                return filtered(phrase.split()[0][len("action:"):])
            return [{"action": "git.clone", "@timestamp": (NOW - 60) * 1000}] * 100

        return get, asked

    def test_one_action_at_a_time_finds_what_the_first_page_did_not_reach(self):
        get, asked = self.read(lambda action: [{"action": "protected_branch.destroy", "@timestamp": (NOW - 5 * 86400) * 1000, "actor": "x"}] if action == "protected_branch.destroy" else [])
        found = checks.audit(get, "orgs/o", {"cfg": {"audit_log": True}, "now": NOW})
        self.assertEqual([f["check"] for f in found], ["org.settings_changed"])
        self.assertEqual(len(asked), 1 + len(checks.AUDIT_ACTIONS))
        self.assertIn("action:hook created:>=", asked[1])

    def test_what_still_does_not_fit_is_said(self):
        get, _asked = self.read(lambda action: [{"action": "hook.create", "@timestamp": (NOW - 60) * 1000}] * 100 if action == "hook" else [])
        with self.assertRaises(checks.Unread) as raised:
            checks.audit(get, "orgs/o", {"cfg": {"audit_log": True}, "now": NOW})
        self.assertTrue(raised.exception.partial)


class Hardening(unittest.TestCase):
    def test_a_run_with_more_jobs_than_were_read_is_not_judged(self):
        def get(endpoint):
            if "/jobs" in endpoint:
                return {"total_count": 120, "jobs": [{"steps": [{"name": "Build"}]}] * 100}
            return {"workflow_runs": [{"id": 5, "name": "ci"}]}

        with self.assertRaises(checks.Unread) as raised:      # nothing found, and the group says it did not see everything
            checks.runner(get, "repos/o/a", {"cfg": {"runner_runs": 3}, "memory": {}})
        self.assertEqual((raised.exception.reason, raised.exception.partial), ("too_many", []))


if __name__ == "__main__":
    unittest.main()
