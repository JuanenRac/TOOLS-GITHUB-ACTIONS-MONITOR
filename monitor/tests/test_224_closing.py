# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A file with more findings than are kept is never clean, an open security alert is read again on its own, the browser check loads only its own files and every setting is either on the page or
checked as a setting of the file. Every read of GitHub is a double."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor import families  # noqa: E402
from github_actions_monitor.app import configcheck, settings_api  # noqa: E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.delivery import supply  # noqa: E402
from github_actions_monitor.data_pipeline import quotawatch, signals  # noqa: E402
from github_actions_monitor.integrations import ai_alerts  # noqa: E402
from github_actions_monitor.scoring import engine  # noqa: E402
from github_actions_monitor.security import lint_cap  # noqa: E402
from github_actions_monitor.sentinels import sentinel_panels, sentinel_security  # noqa: E402

HEAD = "on: [push]\npermissions: {}\njobs:\n  t:\n    runs-on: x\n    timeout-minutes: 5\n    steps:\n"
MANY = HEAD + "".join("      - uses: o%d/r@v1\n" % n for n in range(lint_cap.MAX_PER_RULE + 50))
NOW = 1780000000.0


class TooManyFindings(unittest.TestCase):
    def folder(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        flows = Path(tmp.name) / ".github" / "workflows"
        flows.mkdir(parents=True)
        (flows / "ci.yml").write_text(MANY, encoding="utf-8", newline="\n")
        return Path(tmp.name)

    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = lw.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_the_findings_of_one_file_are_limited_and_the_file_is_named(self):
        cut = []
        found = lw.lint_text(MANY, "ci.yml", cut=cut)
        self.assertEqual(sum(f["rule"] == "unpinned_uses" for f in found), lint_cap.MAX_PER_RULE)
        self.assertEqual(cut, ["ci.yml"])
        small = []
        lw.lint_text(HEAD + "      - uses: o/r@v1\n", "ok.yml", cut=small)
        self.assertEqual(small, [])

    def test_many_of_one_level_never_push_out_a_more_serious_one(self):
        text = MANY + "      - run: echo ${{ github.event.issue.title }}\n"
        self.assertIn("injection", {f["rule"] for f in lw.lint_text(text, "ci.yml")})

    def test_a_baseline_that_hides_everything_kept_never_reads_as_clean(self):
        root = self.folder()
        base = root / "base.json"
        self.run_main(str(root), "--write-baseline", str(base))
        code, _out, err = self.run_main(str(root), "--baseline", str(base), "--decision")
        self.assertEqual(code, lw.EXIT_NOT_READ)
        self.assertIn("unknown", err)
        self.assertNotIn("clear", err)

    def test_an_exemption_never_removes_the_mark(self):
        cut = []
        lw._lint_repo("repo", {"ci.yml": MANY}, None, ["repo:*:*"], None, cut=cut)
        self.assertEqual(cut, ["repo/.github/workflows/ci.yml"])

    def test_the_supply_sentinel_is_told(self):
        unlintable = []
        supply.findings("repo", {"ci.yml": MANY}, unlintable=unlintable)
        self.assertEqual(unlintable, ["ci.yml"])


class OpenAlerts(unittest.TestCase):
    def make(self, remaining=5000, **cfg):
        ctx = {"repos_fn": lambda: ["a"], "data_fn": lambda: {"rate": {"remaining": remaining}}}
        sentinel = sentinel_security.SentinelSecurity(ctx, {"sentinels": {"security": {"enabled": True, **cfg}}})
        old = NOW - 7200
        sentinel.state = {"per_repo": {"a": {"scanned": old, "logic": sentinel_security.BRANCH_LOGIC, "facts": {"default_branch": "main", "code_scanning": {"items": [{}], "cut": False}}}},
                          "alerts": {"security.code_scanning:a": {"id": "security.code_scanning:a", "code": "security.code_scanning", "repo": "a", "level": "error", "created_at": sentinel_security.stamp(old), "detail": {"n": 1}}},
                          "last_full_scan": None}
        self.asked = []

        def fetch(endpoint, etag=""):
            self.asked.append(endpoint)
            sentinel.last_link = ""
            return 200, [], "tag"
        sentinel.fetch, sentinel.persist = fetch, lambda: None
        sentinel.feed = mock.Mock()
        return sentinel

    def test_a_dismissed_alert_leaves_with_one_request(self):
        sentinel = self.make()
        sentinel._recheck_open(NOW, set(), None)
        self.assertEqual(len(self.asked), 1)
        self.assertIn("code-scanning/alerts", self.asked[0])
        self.assertEqual(sentinel.state["alerts"], {})
        self.assertEqual(sentinel.state["per_repo"]["a"]["scanned"], NOW - 7200)      # the repository was not read whole
        self.assertEqual(sentinel.state["per_repo"]["a"]["source_read"], {"code_scanning": NOW})

    def test_it_can_be_switched_off_and_waits_for_its_time(self):
        for cfg in ({"open_alert_recheck_seconds": 0}, {"open_alert_calls_per_hour": 0}, {"open_alert_recheck_seconds": 86400}):
            self.make(**cfg)._recheck_open(NOW, set(), None)
            self.assertEqual(self.asked, [], cfg)

    def test_the_calls_of_an_hour_are_limited(self):
        sentinel = self.make(open_alert_calls_per_hour=1)
        sentinel.rechecks = [NOW - 10]
        sentinel._recheck_open(NOW, set(), None)
        self.assertEqual(self.asked, [])

    def test_the_alert_says_when_it_was_read(self):
        sentinel = self.make()
        sentinel._title = lambda alert: "t"
        details = sentinel.get_alerts()[0]["details"]
        self.assertEqual(details["read_at"], sentinel_security.stamp(NOW - 7200))
        self.assertEqual(details["updated"], details["opened_at"])


class TheSettings(unittest.TestCase):
    def setUp(self):
        self.example = json.loads((HERE / "assets" / "examples" / "actions_monitor.example.json").read_text(encoding="utf-8"))

    def has(self, dotted):
        node = self.example
        for part in dotted.split("."):
            if not isinstance(node, dict) or part not in node:
                return False
            node = node[part]
        return True

    def test_every_setting_of_the_page_is_written_or_listed_with_its_default(self):
        listed = self.example["_available_settings"]
        for key, row in settings_api.FIELDS.items():
            if row[2] == "status" or self.has(key):
                continue
            self.assertIn(key, listed)
            self.assertEqual(listed[key], families.default_of(key), key)

    def test_the_list_freezes_nothing(self):
        self.assertTrue(all(key.startswith("_") or not self.has(key) for key in self.example["_available_settings"]))
        self.assertEqual(configcheck.check({"_available_settings": self.example["_available_settings"]}), [])

    def test_settings_that_were_file_only_are_checked(self):
        self.assertEqual(settings_api.check_value("modes.fast.refresh_seconds", 1), (False, "range"))
        self.assertEqual(settings_api.check_value("score.limits.reliability.good", 2), (False, "range"))
        self.assertEqual(settings_api.check_value("sentinels.security.penalty.high", "10"), (False, "type"))
        self.assertEqual(settings_api.check_value("sentinels.security.signals.branch.require", ["pull_request"])[0], True)
        for bad in ({"sentinel": {"notify_command": "rm"}}, {"sentinel": {"signature_pubkeys": {"x": "short"}}}, {"siem": {"sinks": {}}}, {"notify": {"report_schedule": {"max_items": 1}}}):
            self.assertEqual([p["problem"] for p in configcheck.check(bad)], ["type"], bad)
        self.assertEqual(configcheck.check({"sentinel": {"surface": {"checks": {"release_assets": {"required": {"other.yml": ["sha256"]}}}}}}), [])

    def test_one_limit_of_the_score_written_alone_counts(self):
        self.assertEqual(engine.settings({"score": {"limits": {"speed": {"good": 60}}}})["limits"]["speed"], {"good": 60, "bad": 3600})
        self.assertEqual(engine.settings({"score": {"limits": {"speed": {"good": 3600}}}})["limits"]["speed"], engine.DEFAULTS["limits"]["speed"])

    def test_a_command_and_a_trust_anchor_are_not_on_the_page(self):
        for key in configcheck.FILE_ONLY:
            self.assertNotIn(key, settings_api.FIELDS)



class LiveFigures(unittest.TestCase):
    def test_the_account_never_spends_less_than_the_monitor(self):
        quotawatch.reset()
        quotawatch.note(5000, 5000, "r1", 0, 0)
        quotawatch.note(4500, 5000, "r1", 3000, 1800)
        trend = quotawatch.trend()
        self.assertEqual((trend["all_per_hour"], trend["own_per_hour"], trend["others_per_hour"]), (1000, 1000, 0))
        quotawatch.reset()
        for name, left in (("user", 5000), ("app", 9000)):
            quotawatch.note(left, 9000, "r1", 0, 0, name)
        quotawatch.note(4900, 9000, "r1", 300, 1800, "user")
        quotawatch.note(8700, 9000, "r1", 300, 1800, "app")
        self.assertEqual(quotawatch.trend()["all_per_hour"], 800)
        quotawatch.reset()

    def test_the_answers_304_are_those_of_the_same_run_as_the_calls(self):
        doc = signals.state({"figures": {}, "etag": {"calls": 100, "saved": 5000, "saved_run": 60, "hit_pct": 60.0}}, [], "complete")
        text = next(s for s in doc["signals"] if s["id"] == "quota.accounting")["summary"]
        self.assertIn("100 conditional calls, 60 answered 304", text)

    def test_a_notice_of_a_panel_is_not_red_because_of_another(self):
        notice = {"id": "p", "repo": "monitor", "workflow": "supply", "conclusion": "panel", "state": "open", "cause": ""}
        other = {"id": "q", "repo": "corpus", "workflow": "A6", "conclusion": "panel", "state": "open", "cause": "the monitor never changes it"}
        run = {"id": "r", "repo": "client", "workflow": "CI", "conclusion": "failure", "state": "open", "cause": "see monitor and corpus"}
        ai_alerts.group_cascades([notice, other, run])
        self.assertEqual([a["origin"] for a in (notice, other, run)], [None, None, None])

    def test_an_unknown_red_panel_says_why(self):
        t = lambda key, **kw: key + str(sorted(kw.items()))      # noqa: E731
        snap = {"red": [], "workflows_checked": 806, "level": "unknown", "unchecked": ["repo-a"], "inconclusive_workflows": []}
        self.assertIn("ui.a2_unchecked", sentinel_panels._a2(snap, "o", t)[1])
        self.assertNotIn("ui.a2_unchecked", sentinel_panels._a2(dict(snap, level="ok"), "o", t)[1])


if __name__ == "__main__":
    unittest.main()
