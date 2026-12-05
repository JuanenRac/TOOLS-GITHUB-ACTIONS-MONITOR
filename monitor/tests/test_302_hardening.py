# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Corner cases of privacy, backups, the proxy, the log of actions, the sentinels and the configuration: what was not looked at is not green, what was revoked does not come back, one visitor does not
take every place and a mistake in the file does not stop the monitor."""
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from github_actions_monitor.accounts import accounts_supervisor as supervisor  # noqa: E402
from github_actions_monitor.app import actions_monitor, configcheck, toolconfig  # noqa: E402
from github_actions_monitor.cli import doctor  # noqa: E402
from github_actions_monitor.data_pipeline import alert_noise  # noqa: E402
from github_actions_monitor.data_pipeline import etagcache  # noqa: E402
from github_actions_monitor.families import actions as actions_family  # noqa: E402
from github_actions_monitor.families.fleet import fleet_views  # noqa: E402
from github_actions_monitor.families.follow import follow_engine  # noqa: E402
from github_actions_monitor.families.traffic import traffic_engine  # noqa: E402
from github_actions_monitor.integrations import ai_actions, ai_alerts, ai_report, compliance_audit_export  # noqa: E402
from github_actions_monitor.ops import bundle, egress  # noqa: E402
from github_actions_monitor.security import audit_log, compliance_checkpoints, compliance_guard, envguard, localguard, netguard, redactor, viewer_privacy  # noqa: E402
from github_actions_monitor.sentinels import sentinel_base, sentinel_security  # noqa: E402
from github_actions_monitor.util import exclusive  # noqa: E402


class TheWebhook(unittest.TestCase):
    def test_a_full_list_stays_full_after_an_event(self):
        runs = [{"id": n, "started": "2027-01-01T00:%02d:00Z" % n, "status": "completed", "conclusion": "success"} for n in range(50)]
        with mock.patch.dict(actions_monitor.SAMPLE_INFO, {"big": {"asked": 50, "total": 400, "probe": 0}}, clear=True):
            actions_monitor.keep_sample_full("big", runs, runs[:20], {"cold_runs_per_repo": 10})
            self.assertEqual(actions_monitor.SAMPLE_INFO["big"]["asked"], 20)


class TheCongestion(unittest.TestCase):
    def test_a_run_of_hours_is_never_part_of_a_busy_queue(self):
        def queued(repo, minutes):
            return {"repo": repo, "status": "queued", "seconds": minutes * 60}
        stuck = [queued("own", 480)] + [queued("r%d" % n, 31) for n in range(4)]
        self.assertIsNone(alert_noise.congestion(stuck, 5, 120))
        stuck.append(queued("r9", 31))
        jam = alert_noise.congestion(stuck, 5, 120)
        self.assertEqual(jam["repos"], 5)
        self.assertNotIn("congested", alert_noise.mark_congested(stuck, jam, 120)[0])
        self.assertIsNone(alert_noise.congestion([queued("r%d" % n, 1440) for n in range(5)], 5, 120))


class WhatWasNeverRead(unittest.TestCase):
    def test_it_is_not_healthy(self):
        self.assertEqual(sentinel_base.lifecycle({"enabled": True, "level": "ok", "unchecked_count": 3}), "degraded")
        self.assertEqual(sentinel_base.never_looked(["a", "b", "c"], {"a": {"scanned": 1}, "b": {"unread_since": {"x": 1}}}), ["c"])


class TheConfiguration(unittest.TestCase):
    def test_a_block_of_the_wrong_type_is_left_out_and_named(self):
        for name, value in (("sentinel", []), ("webhook", "x"), ("listen", None)):
            clean, dropped = configcheck.readable({name: value, "repos": "all"}, actions_monitor.DEFAULTS)
            self.assertEqual((name in clean, dropped, clean["repos"]), (False, [name], "all"))
            self.assertIn({"path": name, "problem": "type", "hint": ""}, configcheck.check({name: value}))

    def test_the_doctor_names_a_value_out_of_range(self):
        with tempfile.TemporaryDirectory() as folder:
            where = Path(folder) / "actions_monitor.json"
            where.write_text(json.dumps({"listen": {"max_failed_attempts": 100000}}), encoding="utf-8")
            with mock.patch.object(toolconfig, "CONFIG_FILE", where):
                level, detail = doctor.config_values({})
        self.assertEqual(level, "warn")
        self.assertIn("listen.max_failed_attempts", detail)

    def test_the_defaults_of_the_code_are_those_of_the_example(self):
        example = json.loads((Path(__file__).resolve().parents[1] / "assets" / "examples" / "actions_monitor.example.json").read_text(encoding="utf-8"))
        for key in ("refresh_seconds", "cold_refresh_seconds", "cold_runs_per_repo", "max_workers", "min_rate_remaining"):
            self.assertEqual(actions_monitor.DEFAULTS[key], example[key], key)


class TheBackup(unittest.TestCase):
    def test_the_paired_phones_never_travel(self):
        self.assertNotIn("devices.json", bundle.OPTIONAL_FILES + bundle.GLOBAL_FILES + bundle.LISTS)


class TheProxy(unittest.TestCase):
    def test_one_visitor_does_not_take_every_place(self):
        class Server(exclusive.BoundedThreads):
            pass
        server = Server()
        with mock.patch.dict(localguard.STATE, {"visitor_connections": 3}):
            self.assertEqual([server.take_visitor_place("fwd:a") for _ in range(4)], [True, True, True, False])
            self.assertTrue(server.take_visitor_place("fwd:b"))
            server.leave_visitor_place("fwd:a")
            self.assertTrue(server.take_visitor_place("fwd:a"))
        with mock.patch.dict(localguard.STATE, {"visitor_connections": 64}):
            taken = sum(server.take_visitor_place("fwd:%d" % (n % 100)) for n in range(400))
        self.assertLessEqual(taken + 4, server.max_connections - exclusive.LOCAL_RESERVE)


class TheViewer(unittest.TestCase):
    def test_a_hidden_name_is_asked_as_a_name_that_does_not_exist(self):
        hider = viewer_privacy.Hider(["zz-secret"])
        for path in ("/api/data?repo=zz-secret", "/api/runs/zz-secret/x", "/api/data?repo=ZZ-Secret&n=1"):
            self.assertNotIn("secret", hider.unname(path).lower())
        self.assertEqual(hider.unname("/api/data?repo=other"), "/api/data?repo=other")


class TheLogOfActions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.log = Path(self.tmp) / "logs" / "audit.jsonl"
        env = mock.patch.dict(os.environ, {compliance_checkpoints.KEY_ENV: str(Path(self.tmp) / "keys" / "k")})
        env.start()
        self.addCleanup(env.stop)
        where = mock.patch.object(audit_log, "path", lambda: self.log)
        where.start()
        self.addCleanup(where.stop)
        self.config = {"audit_checkpoints": {"enabled": True}}

    def write(self, count):
        for _ in range(count):
            self.assertIsNotNone(audit_log.record(self.config, "start"))

    def cut(self, keep):
        lines = self.log.read_text(encoding="utf-8").splitlines(True)
        self.log.write_text("".join(lines[:keep]), encoding="utf-8")

    def test_a_cut_end_without_its_anchor_stays_noticed_after_the_next_line(self):
        self.write(5)
        self.cut(2)
        audit_log.anchor_path(self.log).unlink()
        self.assertFalse(compliance_checkpoints.verify(config=self.config)["ok"])
        self.write(1)
        self.assertFalse(compliance_checkpoints.verify(config=self.config)["ok"])

    def test_an_older_anchor_put_back_is_noticed(self):
        self.write(3)
        old = audit_log.anchor_path(self.log).read_bytes()
        self.write(3)
        self.assertTrue(compliance_checkpoints.verify(config=self.config)["ok"])
        self.cut(3)
        audit_log.anchor_path(self.log).write_bytes(old)
        self.assertFalse(compliance_checkpoints.verify(config=self.config)["ok"])


class Secrets(unittest.TestCase):
    def test_the_logins_of_other_programs_are_refused(self):
        self.assertTrue(envguard.forbidden_name("AWS_SECRET_ACCESS_KEY"))
        self.assertTrue(envguard.forbidden_name("GH_ENTERPRISE_TOKEN"))
        self.assertFalse(envguard.forbidden_name("VAULT_TOKEN", own=("VAULT_TOKEN",)))
        self.assertFalse(envguard.forbidden_name("OPENAI_API_KEY", own=envguard.AI_KEY_NAMES))

    def test_a_user_with_a_dot_is_redacted_and_a_scoped_path_is_not(self):
        for text in ("https://ci.bot:12345/abcDEFx@fileserver/x", "https://john.doe:2024/zzz@host.example/x.git"):
            self.assertIn("[credentials]@", redactor.redact(text))
        self.assertNotIn("[credentials]", redactor.redact("https://registry.example.com:8443/v2/@scope/pkg"))

    def test_a_bare_www_address_is_shown_as_text(self):
        self.assertTrue(ai_report._line("see www.e.example/p").startswith("`"))


class TwoPersons(unittest.TestCase):
    def test_a_person_who_cannot_decide_is_not_one_of_the_two(self):
        actions = ai_actions.Actions.__new__(ai_actions.Actions)
        rules = {"second_person": "other_user", "second_wait_seconds": 0}
        for decides, enough in ((False, False), (True, True)):
            proposal = {"creator": "vic", "creator_decides": decides, "approvers": []}
            self.assertEqual(actions._second(proposal, "ana", "", 2, rules), ("", enough))


class TheClasses(unittest.TestCase):
    def test_a_failed_assertion_is_real(self):
        self.assertEqual(ai_alerts.classify("failure", "AssertionError: expected HTTP 200, got HTTP 500")[0], "real")
        self.assertEqual(ai_alerts.classify("failure", "##[error]HTTP 502: Bad Gateway (actions/checkout)")[0], "transient")


class SmallThings(unittest.TestCase):
    def test_two_groups_never_share_an_address(self):
        view = {"rows": [{"repo": "a", "group": "Beta.Team", "state": "ok"}, {"repo": "b", "group": "beta team", "state": "red"}]}
        self.assertEqual(len({g["slug"] for g in fleet_views.groups(view)}), 2)

    def test_the_policy_judges_the_private_addresses(self):
        config = {"security": {"egress_policy": "github_only"}, "otlp": {"enabled": True, "endpoint": "https://192.168.1.20:4318"}}
        bad = compliance_guard.violations(config, egress.table(config))
        self.assertIn(("otlp", "192.168.1.20"), bad)


class TheListing(unittest.TestCase):
    def test_a_passing_failure_never_forgets_which_repositories_are_private(self):
        def gh(*args, **kwargs):
            if "isPrivate" in args[-1] and failing:
                raise RuntimeError("HTTP 502")
            if "isPrivate" in args[-1]:
                return [{"name": "alpha", "isPrivate": False}, {"name": "zz-private", "isPrivate": True}]
            return [{"name": "alpha"}, {"name": "zz-private"}]

        config = dict(actions_monitor.DEFAULTS, repos="all", github_owner="me", ecosystems="all")
        failing = False
        with mock.patch.object(actions_monitor, "gh", gh), mock.patch.object(actions_monitor, "PRIVATE", set()), mock.patch.dict(actions_monitor.VISIBILITY, {"known": {}}), \
                mock.patch.dict(actions_monitor.DISCOVERED, {"names": [], "at": 0.0, "snapshot": None}):
            actions_monitor.watched_repos(config, force=True)
            failing = True
            actions_monitor.watched_repos(config, force=True)
            self.assertIn("zz-private", actions_monitor.PRIVATE)
            self.assertIn("zz-private", actions_monitor.hidden_repo_names())


class TheFollower(unittest.TestCase):
    def test_no_read_passes_the_hourly_cap(self):
        host = mock.Mock()
        follower = follow_engine.Follower(host, clock=lambda: 1000.0, threads=False)
        follower.cap = 60
        follower.spent.extend([999.0] * 60)
        with self.assertRaises(follow_engine.Refused) as raised:
            follower.read("repos/o/r/actions/runs/1")
        self.assertEqual(raised.exception.reason, "hour_cap")
        host.run_gh.assert_not_called()

    def test_only_the_end_of_a_huge_log_is_kept(self):
        process = mock.Mock(stdout=io.BytesIO(b"x" * 3_000_000 + b"the end"), wait=mock.Mock(return_value=0))
        with mock.patch.object(actions_monitor.subprocess, "Popen", return_value=process), mock.patch.object(actions_monitor.secretstore, "gh_kwargs", return_value={}):
            code, out, _err = actions_monitor.run_gh_tail(["api", "x"], 100_000)
        self.assertEqual((code, len(out), out[-7:]), (0, 100_000, "the end"))


class TheTokenOfTheExport(unittest.TestCase):
    def test_a_name_never_gets_the_token_without_tls(self):
        cfg = {"url": "http://collector.example/x", "token_env": "MY_EXPORT_TOKEN", "allow_private_targets": True}
        with mock.patch.object(netguard, "only_private", return_value=True), self.assertRaises(ValueError):
            compliance_audit_export.send_http(cfg, [], env={"MY_EXPORT_TOKEN": "invented"})


class TheTeamwork(unittest.TestCase):
    def test_nothing_is_read_before_the_list_is_known(self):
        request = mock.Mock(config={"repos": "all"}, query={"repo": "other"})
        with mock.patch.object(actions_family, "_monitor_data", return_value={}):
            self.assertEqual(actions_family._not_watched(request)[0], 409)


class SeveralAccounts(unittest.TestCase):
    def test_the_team_mode_off_means_one_person(self):
        with mock.patch.object(ai_actions.ACTIONS, "run", return_value={}) as run, mock.patch.object(actions_monitor, "ai_people", return_value=2):
            actions_monitor.handle_action_post("/api/ai/actions/confirm", {}, "", team_off=True)
        self.assertEqual(run.call_args.kwargs["people"], 1)

    def test_the_page_keeps_the_script_policy_of_the_account(self):
        handler = mock.Mock(path="/", headers={})
        sup = mock.Mock()
        sup.child.return_value = mock.Mock(port=1, health={}, url=lambda path: "http://127.0.0.1:1" + path)
        sup.summary.return_value = {"accounts": []}
        policy = "script-src 'nonce-abc'"
        with mock.patch.object(supervisor.accounts, "default_account", return_value="a"), mock.patch.object(supervisor, "account_of", return_value="a"), \
                mock.patch.object(supervisor, "fetch", return_value=(200, b"<html></html>", {"Content-Security-Policy": policy})), \
                mock.patch.object(supervisor.auth_http, "visible_accounts", return_value=[]), mock.patch.dict(localguard.STATE, {"network": False}):
            supervisor.Handler.page(handler, sup)
        self.assertEqual(handler.reply.call_args.args[3], {"Content-Security-Policy": policy})


class TheCopies(unittest.TestCase):
    def test_no_copy_is_discarded_while_the_lock_is_held(self):
        try:
            import monitor_updater
        except ImportError:
            self.skipTest("the tools of the repository are not in this folder")
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "one"
            copy.mkdir()
            updater = monitor_updater.Updater.__new__(monitor_updater.Updater)
            updater.backups = Path(folder)
            with mock.patch.object(updater, "copies", return_value=[{"name": "one", "reason": "way_back"}]), mock.patch.object(updater, "lock_state", return_value={"pid": 1}):
                report = updater.discard("one", force=True)
            self.assertEqual((report["ok"], report["reason"], copy.is_dir()), (False, "running", True))


class TheFigures(unittest.TestCase):
    def test_damaged_download_figures_do_not_break_the_report(self):
        for value in ("7", None, [1]):
            with mock.patch.object(traffic_engine, "load", return_value={"repos": {"o/r": {"latest": {"v/a": value}}}}), mock.patch.object(traffic_engine, "selected", return_value=["o/r"]):
                self.assertTrue(traffic_engine.report({}, "o")["ok"])

    def test_more_releases_than_are_read_is_said(self):
        cut = []
        traffic_engine.read_assets(lambda path: [{"tag_name": "v"}] * 100, "o/r", cut)
        self.assertEqual(cut, ["releases"])


class TheReadCache(unittest.TestCase):
    def test_an_entry_dropped_before_the_304_is_read_again(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = etagcache.EtagCache(Path(folder) / "c.json", identity=lambda: "me")
            full = 'HTTP/2.0 200 OK\r\netag: "abc"\r\n\r\n{"a": 1}'
            cache.fetch("repos/o/r", lambda args: (0, full, ""))

            def run(args):
                if "-H" in args:
                    cache.entries.clear()
                    return 1, "HTTP/2.0 304 Not Modified\r\n\r\n", "HTTP 304"
                return 0, full, ""

            self.assertEqual(cache.fetch("repos/o/r", run)[0], {"a": 1})


class TheSecurityAlert(unittest.TestCase):
    def test_it_says_when_it_was_last_read(self):
        sentinel = sentinel_security.SentinelSecurity.__new__(sentinel_security.SentinelSecurity)
        sentinel.lock = threading.RLock()
        code, signal = next(iter(sentinel_security.SIGNAL_OF.items()))
        sentinel.state = {"alerts": {"x": {"id": "x", "code": code, "level": "error", "repo": "r", "created_at": "2027-01-01T00:00:00Z"}}, "per_repo": {"r": {"scanned": 1800000000}}}
        with mock.patch.object(sentinel_security.SentinelSecurity, "enabled", True), mock.patch.object(sentinel_security.SentinelSecurity, "account_id", ""), mock.patch.object(sentinel, "_title", return_value="t"):
            details = sentinel.get_alerts()[0]["details"]
        self.assertEqual(details["opened_at"], "2027-01-01T00:00:00Z")
        self.assertTrue(details["read_at"].startswith("2027-01-15"))


if __name__ == "__main__":
    unittest.main()
