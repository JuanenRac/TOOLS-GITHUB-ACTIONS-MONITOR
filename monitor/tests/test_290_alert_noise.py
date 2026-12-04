# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Less noise in the first panel of the Sentinel and in the classification of failures: a saturated queue is ONE notice (`ci.stuck.congestion_repos`), an issue opened by a manual attempt on a
side branch is information (`ci.stuck.side_run_issues`), the answer 5xx of the server of GitHub and a cut connection are transient, a failure swallowed on purpose does not make the health
degraded (`selfwatch.swallowed_warns`) and a repository with a finding is read again sooner (`sentinel.hygiene_flawed_seconds`)."""
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

import _testenv  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from github_actions_monitor.app import selfwatch, surface  # noqa: E402
from github_actions_monitor.data_pipeline import alert_noise, stuckrule  # noqa: E402
from github_actions_monitor.data_pipeline import signals as signals_module  # noqa: E402
from github_actions_monitor.integrations import ai_alerts  # noqa: E402
from github_actions_monitor.sentinels import sentinel_local as sl  # noqa: E402
from github_actions_monitor.sentinels import sentinel_panels  # noqa: E402

NOW = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)


def queued(repo, minutes=40):
    return {"repo": repo, "name": "build", "status": "queued", "seconds": minutes * 60, "url": f"https://github.com/o/{repo}/actions/runs/1"}


def snapshot(active, issues=(), runs=None):
    info = {"R": {"branch": "main", "pushed": "2026-12-02T10:00:00Z", "release": None, "vuln_total": 0, "vuln_sev": {}, "prs": [], "rulesets": [], "label_dependencies": True, "files": {}}}
    return sl.compute_snapshot({"now": NOW, "today": "2026-12-02", "cfg": {**sl.DEFAULTS, "noise": stuckrule.settings({})}, "repos": ["R"], "eco": {"R": "armor"}, "repo_info": info,
                                "alerts": {"R": {"at": 1, "codeql": [], "secret": 0}}, "perms": {}, "runs": {"R": runs or []},
                                "data": {"active": [dict(a, name=a["name"], stuck=True) for a in active], "issues": list(issues), "rate": None, "rate_sources": {}},
                                "history": {"days": {}}, "unreleased": {}, "targets": {}, "errors": {}, "loading": "", "audits": None})


def t(key, **kw):
    return key + " " + " ".join(f"{k}={v}" for k, v in sorted(kw.items()))


class TheSettings(unittest.TestCase):
    def test_the_defaults_and_the_invalid_values(self):
        d = stuckrule.settings({})
        self.assertEqual((d["congestion_repos"], d["side_run_issues"], d["side_run_window_minutes"]), (5, True, 120))
        bad = stuckrule.settings({"ci": {"stuck": {"congestion_repos": "many", "side_run_issues": "no", "side_run_window_minutes": 0}}})
        self.assertEqual((bad["congestion_repos"], bad["side_run_issues"], bad["side_run_window_minutes"]), (5, True, 120))
        off = stuckrule.settings({"ci": {"stuck": {"congestion_repos": 0, "side_run_issues": False}}})
        self.assertEqual((off["congestion_repos"], off["side_run_issues"]), (0, False))

    def test_the_other_switches_are_conservative(self):
        self.assertFalse(selfwatch.settings({})["swallowed_warns"])
        self.assertTrue(selfwatch.settings({"selfwatch": {"swallowed_warns": True}})["swallowed_warns"])
        self.assertEqual(sl.sentinel_config({})["hygiene_flawed_seconds"], 1800)
        self.assertEqual(sl.sentinel_config({"sentinel": {"hygiene_flawed_seconds": "x"}})["hygiene_flawed_seconds"], 1800)


class TheCongestion(unittest.TestCase):
    def test_runs_of_many_repositories_in_the_queue_are_one_notice(self):
        stuck = [queued(f"r{i}", 30 + i) for i in range(6)]
        jam = alert_noise.congestion(stuck, 5)
        self.assertEqual((jam["runs"], jam["repos"], jam["oldest_minutes"]), (6, 6, 35))
        self.assertTrue(all(r["congested"] for r in alert_noise.mark_congested(stuck, jam)))

    def test_few_repositories_or_the_switch_off_is_no_congestion(self):
        self.assertIsNone(alert_noise.congestion([queued("a"), queued("b")], 5))
        self.assertIsNone(alert_noise.congestion([queued(f"r{i}") for i in range(9)], 0))
        self.assertIsNone(alert_noise.congestion([dict(queued(f"r{i}"), status="in_progress") for i in range(9)], 5))

    def test_the_panel_has_one_watch_row_and_the_level_is_watch(self):
        snap = snapshot([queued(f"r{i}") for i in range(6)])
        self.assertEqual(snap["a1"]["level"], "warn")
        rows = [p for p in sentinel_panels.panels(snap, t) if p["id"] == "a1"][0]["rows"]
        self.assertEqual([r["level"] for r in rows], ["warn"])
        self.assertEqual(rows[0]["repo"], "GitHub Actions")
        alerts = [a for a in sentinel_panels.alert_rows(sentinel_panels.panels(snap, t)) if a["panel"] == "a1"]
        self.assertEqual([a["level"] for a in alerts], ["warn"])

    def test_a_run_that_is_really_stuck_stays_a_real_alert(self):
        snap = snapshot([queued("a"), dict(queued("b"), status="in_progress")])
        self.assertEqual(snap["a1"]["level"], "bad")
        self.assertIsNone(snap["a1"]["congestion"])


class TheSideBranchIssues(unittest.TestCase):
    ISSUE = {"repo": "R", "number": 105, "title": "Firmware build failed", "url": "u", "labels": [], "created": "2026-12-02T10:30:00Z"}

    def run_of(self, **kw):
        base = {"id": 5, "name": "Firmware build", "path": ".github/workflows/firmware-build.yml", "status": "completed", "conclusion": "failure", "started": "2026-12-02T10:20:00Z",
                "event": "workflow_dispatch", "branch": "tmp-dry-run"}
        return {**base, **kw}

    def keys(self, runs, window=120):
        return alert_noise.side_run_issues([self.ISSUE], {"R": runs}, {"R": "main"}, window, surface.workflow_in_title, surface.ISSUE_RUN)

    def test_a_manual_attempt_on_a_side_branch_is_recognised(self):
        self.assertEqual(self.keys([self.run_of()]), {("R", 105)})

    def test_a_failure_on_the_default_branch_or_by_push_is_not(self):
        self.assertEqual(self.keys([self.run_of(branch="main")]), set())
        self.assertEqual(self.keys([self.run_of(event="push")]), set())
        self.assertEqual(self.keys([self.run_of(), self.run_of(id=6, branch="main", started="2026-12-02T10:25:00Z")]), set())

    def test_a_run_too_old_or_after_the_issue_is_not_the_one_that_opened_it(self):
        self.assertEqual(self.keys([self.run_of(started="2026-12-02T01:00:00Z")]), set())
        self.assertEqual(self.keys([self.run_of(started="2026-12-02T11:00:00Z")]), set())
        self.assertEqual(self.keys([self.run_of(started="2026-12-02T08:00:00Z")], window=120), set())
        self.assertEqual(self.keys([self.run_of(started="2026-12-02T08:00:00Z")], window=200), {("R", 105)})

    def test_the_snapshot_shows_it_as_watch_not_as_a_failed_build(self):
        snap = snapshot([], [self.ISSUE], runs=[self.run_of()])
        self.assertTrue(snap["a1"]["issues"][0]["side_run"])
        self.assertEqual(snap["a1"]["level"], "warn")
        rows = [p for p in sentinel_panels.panels(snap, t) if p["id"] == "a1"][0]["rows"]
        self.assertEqual(rows[0]["level"], "warn")

    def test_with_the_switch_off_it_is_a_failed_build_as_before(self):
        info = {"R": {"branch": "main", "pushed": "2026-12-02T10:00:00Z", "release": None, "vuln_total": 0, "vuln_sev": {}, "prs": [], "rulesets": [], "label_dependencies": True, "files": {}}}
        cfg = {**sl.DEFAULTS, "noise": stuckrule.settings({"ci": {"stuck": {"side_run_issues": False}}})}
        snap = sl.compute_snapshot({"now": NOW, "today": "2026-12-02", "cfg": cfg, "repos": ["R"], "eco": {"R": "armor"}, "repo_info": info, "alerts": {"R": {"at": 1, "codeql": [], "secret": 0}},
                                    "perms": {}, "runs": {"R": [self.run_of()]}, "data": {"active": [], "issues": [dict(self.ISSUE)], "rate": None, "rate_sources": {}}, "history": {"days": {}},
                                    "unreleased": {}, "targets": {}, "errors": {}, "loading": "", "audits": None})
        self.assertFalse(snap["a1"]["issues"][0]["side_run"])
        self.assertEqual(snap["a1"]["level"], "bad")


class TheTransientAnswers(unittest.TestCase):
    def test_a_5xx_of_the_server_and_a_cut_connection_are_transient(self):
        for text in ("HTTP 502: Bad Gateway", "gh: HTTP 500", "HTTP Error 503: Service Unavailable", "500 Server Error: Internal Server Error for url", "OSError: [WinError 10053] connection aborted",
                     "ConnectionResetError: ECONNRESET", "Remote end closed connection without response", "Server returned 504"):
            self.assertEqual(ai_alerts.classify("failure", text)[0], "transient", text)

    def test_a_real_error_is_still_real(self):
        for text in ("AssertionError: expected 5 got 6", "error: 500 lines changed", "Tests failed: 5 failed"):
            self.assertEqual(ai_alerts.classify("failure", text)[0], "real", text)


class TheFlawedRepositories(unittest.TestCase):
    def test_what_counts_as_a_finding(self):
        self.assertTrue(sl.perms_flawed({"sha_pinning_required": False}))
        self.assertTrue(sl.perms_flawed({"wf_manual": ["x"]}))
        self.assertFalse(sl.perms_flawed({"sha_pinning_required": True}))
        self.assertFalse(sl.perms_flawed(None))


class TheCoverageWarning(unittest.TestCase):
    STATUS = {"errors": [], "unavailable_why": {"permission": {"dependabot": 7}}, "unavailable_repos": {"permission": {"dependabot": [f"repo-{i}" for i in range(7)]}}}

    def test_the_warning_names_the_repositories_the_permission_and_what_to_do(self):
        signals = [x for x in signals_module.sentinel_signals({"security": {"status": self.STATUS, "alerts": []}}) if x["id"].endswith(".coverage")]
        self.assertEqual(len(signals), 1)
        self.assertIn("permission dependabot 7", signals[0]["summary"])
        row = [r for r in signals[0]["rows"] if "repo-0" in r["text"]][0]
        self.assertIn("repo-0", row["text"])
        self.assertIn("repo-6", row["text"])
        self.assertIn("Dependabot alerts (read)", row["next"])
        self.assertIn("sentinels.security.signals.dependabot.enabled", row["next"])

    def test_without_the_list_the_warning_is_the_old_one(self):
        status = {"errors": [], "unavailable_why": {"permission": {"dependabot": 7}}}
        signals = [x for x in signals_module.sentinel_signals({"security": {"status": status, "alerts": []}}) if x["id"].endswith(".coverage")]
        self.assertEqual(len(signals[0]["rows"]), 1)


if __name__ == "__main__":
    unittest.main()
