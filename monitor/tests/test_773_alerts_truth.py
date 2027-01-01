# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What an alert, a notice or an AI is told is what happened: a mark matches its run, a failed test is not "transient", a part that was not read solves nothing, a digest that nobody received is kept,
and old or missing data are never said as "nothing is red"."""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.data_pipeline import expected_red  # noqa: E402
from github_actions_monitor.integrations import ai_alerts, ai_hook, channels, dispatcher, mcp_server  # noqa: E402


class ExpectedRed(unittest.TestCase):
    def test_a_mark_with_owner_covers_the_run_that_carries_the_name_alone(self):
        rows = [{"repo": "me/demo", "workflow": "ci.yml", "until": time.time() + 100, "reason": "r", "owner": "p"}]
        with mock.patch.object(expected_red, "_load", return_value=rows), mock.patch.dict(expected_red._CONFIG, {"enabled": True, "owner": "me"}):
            self.assertIsNotNone(expected_red.lookup("demo", "ci.yml"))
            self.assertIsNone(expected_red.lookup("other", "ci.yml"))
            self.assertIsNone(expected_red.lookup("someone/demo", "ci.yml"))
        with mock.patch.object(expected_red, "_load", return_value=rows), mock.patch.dict(expected_red._CONFIG, {"enabled": True, "owner": "elsewhere"}):
            self.assertIsNone(expected_red.lookup("demo", "ci.yml"))

    def test_the_name_alone_is_completed_with_the_watched_account(self):
        saved = []
        with mock.patch.object(expected_red, "_load", return_value=[]), mock.patch.object(expected_red, "_save", saved.extend), mock.patch.dict(expected_red._CONFIG, {"owner": "me"}):
            entry, why = expected_red.add("demo", "ci.yml", "reason", "person", 3, 30)
        self.assertEqual((why, entry["repo"]), ("", "me/demo"))


class Classification(unittest.TestCase):
    def test_a_failed_test_is_real_with_the_default_list_too(self):
        for text in ("AssertionError: expected 200, got HTTP 500", "FAILED test_x - the call timed out"):
            self.assertEqual(ai_alerts.classify("failure", text, list(ai_alerts.TRANSIENT_DEFAULT))[0], "real", text)
        self.assertEqual(ai_alerts.classify("failure", "AssertionError in my flaky box", [*ai_alerts.TRANSIENT_DEFAULT, "flaky box"])[0], "transient")      # a pattern of the person still counts

    def test_tls_is_a_word(self):
        self.assertEqual(ai_alerts.classify("failure", "error: undefined reference to settlsState", list(ai_alerts.TRANSIENT_DEFAULT))[0], "real")
        self.assertEqual(ai_alerts.classify("failure", "net/http: TLS handshake broke", list(ai_alerts.TRANSIENT_DEFAULT))[0], "transient")

    def test_a_run_that_did_not_start_is_real(self):
        alert = ai_alerts.build_alert({"repo": "demo", "workflow": "ci.yml", "conclusion": "startup_failure", "streak": 1}, list(ai_alerts.TRANSIENT_DEFAULT))
        self.assertEqual(alert["class"], "real")
        self.assertNotEqual(alert["severity"], "info")
        self.assertIn("--startup", alert["action"])


class Feed(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.config = {"ai_alerts": {"enabled": True, "folder": str(self.folder)}}
        self.panel = {"repo": "demo", "workflow": "stuck", "conclusion": "panel", "streak": 1, "since": None, "url": "", "panel": "a1", "level": "bad", "detail": "queued"}

    def test_panels_that_were_not_read_solve_nothing(self):
        ai_alerts.update(self.config, [], extra_rows=[self.panel])
        self.assertEqual(ai_alerts.update(self.config, [], keep_panels=True)["resolved"], [])
        self.assertEqual(len(ai_alerts.update(self.config, [])["resolved"]), 1)      # read and absent: solved

    def test_a_status_note_keeps_the_age_of_the_data(self):
        past = int(time.time()) - 72 * 3600
        ai_alerts.update(self.config, [], now=past)
        ai_alerts.monitor_status(self.config, "no connection")
        self.assertGreater(ai_alerts.brief_info(self.config)["age_seconds"], 71 * 3600)
        out = self.hook()
        self.assertIn("old", out)

    def hook(self):
        config = self.folder / "config.json"
        config.write_text(json.dumps(self.config), encoding="utf-8")
        return ai_hook.run(["SessionStart", "--config", str(config)], "", env={"MONITOR_LANG": "en"})

    def test_a_recent_brief_with_nothing_red_says_nothing(self):
        ai_alerts.update(self.config, [])
        self.assertEqual(self.hook(), "")

    def test_mcp_says_when_there_are_no_data(self):
        answer = json.loads(mcp_server.call("get_red_repos", {}, self.config))
        self.assertEqual((answer["state"], answer["stale"], answer["repos"]), ("no_data", True, []))
        self.assertEqual(json.loads(mcp_server.call("get_alerts", {}, {"ai_alerts": {"enabled": False, "folder": str(self.folder)}}))["state"], "off")
        ai_alerts.update(self.config, [])
        answer = json.loads(mcp_server.call("get_alerts", {}, self.config))
        self.assertEqual((answer["state"], answer["stale"], answer["alerts"]), ("ok", False, []))


class Accounts(unittest.TestCase):
    def test_the_hook_and_the_tools_read_the_feed_of_every_account(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict("os.environ", {"MONITOR_AI_DIR": tmp}):
            config = {"ai_alerts": {"enabled": True}}
            red = {"repo": "demo", "workflow": "ci.yml", "conclusion": "failure", "streak": 1}
            for name, rows in (("first", [red]), ("second", [])):
                with mock.patch.dict(ai_alerts.ACCOUNT, {"id": name}):
                    ai_alerts.update(config, rows)
            self.assertEqual([a["repo"] for a in ai_alerts.alerts(config)], ["demo"])
            count, lines, _age = ai_hook.read_feed(Path(tmp), time.time())
            self.assertEqual(count, 1)
            shown = ai_hook.closed_lines(lines)
            self.assertIn("account: first", shown)
            self.assertTrue(any("demo / ci.yml" in line for line in shown))


class Digest(unittest.TestCase):
    def test_a_digest_that_nobody_received_stays(self):
        class Storage:
            docs = {"default": {"items": {"ann": [{"level": "bad", "repo": "demo", "text": "red", "url": None}]}}}

            def load_doc(self, account, name, default):
                return json.loads(json.dumps(self.docs.get(account, default)))

            def save_doc(self, account, name, doc):
                self.docs[account] = doc

            def get_record(self, kind, user):
                return {"role": "viewer", "notify": {}}

        storage = Storage()
        prefs = {"enabled": True, "digest": "hourly", "channels": ["ntfy"], "destinations": {}}
        config = {"notify": {"users": {"enabled": True}}}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(dispatcher, "clean_prefs", return_value=prefs), mock.patch.object(dispatcher, "_lock_path", return_value=Path(tmp) / "lock"):
            with mock.patch.object(dispatcher, "_send", return_value=[{"channel": "ntfy", "ok": False, "reason": "offline"}]):
                dispatcher.run_digests(config, storage=storage, account_id="default")
            self.assertEqual(len(storage.docs["default"]["items"]["ann"]), 1)
            with mock.patch.object(dispatcher, "_send", return_value=[{"channel": "ntfy", "ok": True, "reason": ""}]):
                dispatcher.run_digests(config, storage=storage, account_id="default", now=time.time() + 7200)
            self.assertEqual(storage.docs["default"]["items"]["ann"], [])


class Ntfy(unittest.TestCase):
    def test_a_title_in_japanese_fits_in_a_header(self):
        sent = []

        class Reply:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        def opener(request, timeout):
            sent.append(request.get_header("Title"))
            return Reply()

        result = channels.deliver("ntfy", {"enabled": True, "server": "https://ntfy.sh"}, {"topic": "abc"}, "", {"title": "3 件", "text": "x"}, opener=opener)
        self.assertTrue(result["ok"], result)
        sent[0].encode("latin-1")
        from email.header import decode_header
        self.assertEqual(str(decode_header(sent[0])[0][0], "utf-8"), "3 件")


if __name__ == "__main__":
    unittest.main()
