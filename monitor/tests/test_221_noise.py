# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Fewer false alarms: "slower than usual" judges the time the jobs ran and needs a real difference, and a repository with an open security alert is read again soon."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401

from github_actions_monitor.data_pipeline import analytics
from github_actions_monitor.security import compliance_guard
from github_actions_monitor.sentinels import sentinel_panels, sentinel_security


def job(start, end, created="2026-01-01T00:00:00Z"):
    return {"created_at": created, "started_at": f"2026-01-01T{start}Z", "completed_at": f"2026-01-01T{end}Z", "conclusion": "success", "steps": []}


class Slower(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = analytics.Store(Path(folder.name) / "history.json")

    def flagged(self, p50, usual=300, now=0.0):
        self.store.data["daily_exec"] = {f"2026-01-0{d}": {"app|ci": usual} for d in range(1, 6)}
        return [r["repo"] for r in self.store.slower([{"repo": "app", "workflow": "ci", "p50": p50}], 1.5, today="2026-02-01", min_days=5, min_seconds=120, kind="daily_exec", now=now)]

    def test_a_wait_between_jobs_is_not_time_of_execution(self):
        self.assertEqual(analytics.execution_sample([job("00:10:00", "00:11:00"), job("00:10:30", "00:12:00"), job("05:00:00", "05:01:00")])[1], 180)

    def test_a_small_difference_is_not_flagged(self):
        self.assertEqual(self.flagged(95, usual=40), [])

    def test_it_stays_until_clearly_back_and_is_quiet_for_a_day(self):
        self.assertEqual(self.flagged(480, now=100000.0), ["app"])
        self.assertEqual(self.flagged(420, now=100100.0), ["app"])      # 1.4 times: not clearly back
        self.assertEqual(self.flagged(300, now=100200.0), [])
        self.assertEqual(self.flagged(600, now=100300.0), [])
        self.assertEqual(self.flagged(600, now=200000.0), ["app"])


class OpenAlertsFirst(unittest.TestCase):
    def test_the_repository_with_an_open_alert_goes_first_when_it_is_due(self):
        sentinel = sentinel_security.SentinelSecurity.__new__(sentinel_security.SentinelSecurity)
        sentinel.cfg = {"refresh_seconds": 1800, "max_repos_per_tick": 5}
        repos = [f"r{n:02d}" for n in range(40)]
        per_repo = {r: {"scanned": 100000.0 + n, "logic": sentinel_security.BRANCH_LOGIC} for n, r in enumerate(repos)}
        sentinel.state = {"per_repo": per_repo, "alerts": {"a": {"repo": "r39"}}}
        self.assertEqual(sentinel._order(repos, now=200000.0)[0], "r39")




class OnePerRepository(unittest.TestCase):
    def test_the_findings_of_a_repository_are_one_alert(self):
        def row(key, level):
            return {"repo": "app", "text": key, "url": "", "level": level, "key": key, "ref": None}
        rows = sentinel_panels.alert_rows([{"id": "a3", "title": "Security", "level": "bad", "rows": [row("security", "warn"), row("codeql:x:a.py", "bad")]}])
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["level"], rows[0]["detail"]), ("bad", "security | codeql:x:a.py"))


class OnlyInforms(unittest.TestCase):
    def test_candidates_and_boards_open_no_alert(self):
        def panel(ident, key, level="warn"):
            return {"id": ident, "title": ident, "level": "warn", "rows": [{"repo": "app", "text": "x", "url": "", "level": level, "key": key, "ref": None}]}
        found = sentinel_panels.alert_rows([panel("a5", "candidate"), panel("a9", "board"), panel("a10", "a10:tag_vs_version"), panel("a5", "pending_sign")])
        self.assertEqual([r["ident_workflow"] for r in found], ["a5[pending_sign]"])

    def test_an_issue_with_no_red_on_the_default_branch_is_not_real(self):
        issues = [{"repo": "app", "number": 1, "title": "Build failed", "url": ""}]
        for red, level in (([], "warn"), ([{"repo": "app", "workflow": "ci"}], "bad")):
            snapshot = {"enabled": True, "a1": {"issues": issues, "level": "bad"}, "a2": {"workflows_checked": 3, "red": red}}
            a1 = next(p for p in sentinel_panels.panels(snapshot, lambda key, **values: key) if p["id"] == "a1")
            self.assertEqual(a1["rows"][0]["level"], level)


class StrictRequests(unittest.TestCase):
    def test_only_a_query_and_an_installation_token_may_be_posted(self):
        with mock.patch.dict(compliance_guard.STATE, {"strict": True, "policy": "default"}):
            ask = compliance_guard.request_refusal
            self.assertEqual(ask("https://api.github.com/graphql", "POST", body=b'{"query":"query { viewer { login } }"}'), "")
            self.assertEqual(ask("https://api.github.com/app/installations/5/access_tokens", "POST"), "")
            for url, method, body in (("https://api.github.com/graphql", "POST", b'{"query":"mutation { x }"}'), ("https://api.github.com/repos/o/r/graphql", "DELETE", None),
                                      ("https://api.github.com/repos/o/r/access_tokens", "POST", None)):
                self.assertEqual(ask(url, method, body=body), "read_only_strict", url)


class OneSummary(unittest.TestCase):
    def test_several_slow_workflows_are_one_alert_with_a_stable_id(self):
        def panel(*repos):
            return {"id": "a12", "title": "t", "level": "warn", "rows": [{"repo": r, "text": "ci is slower", "url": "", "level": "warn", "key": "slow:ci", "ref": None} for r in repos]}
        two, three = sentinel_panels.alert_rows([panel("a", "b")]), sentinel_panels.alert_rows([panel("a", "b", "c")])
        self.assertEqual((len(two), len(three), two[0]["ident_workflow"]), (1, 1, three[0]["ident_workflow"]))


if __name__ == "__main__":
    unittest.main()
