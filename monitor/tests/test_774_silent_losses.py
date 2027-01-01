# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Nothing is lost or run by mistake without a word: the notify command, the first security alert, missed webhooks, the read limit, a linter that fails, an outside CI and the brief before a push."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.data_pipeline import backpressure, events, redeliver  # noqa: E402
from github_actions_monitor.integrations import external_linters, lessons  # noqa: E402
from github_actions_monitor.integrations.external_ci import extci_engine  # noqa: E402

PROGRAM = "C:\\tools\\notify" if sys.platform == "win32" else "/opt/tools/notify"


class NotifyCommand(unittest.TestCase):
    def test_a_batch_file_is_not_run(self):
        for name in (".bat", ".cmd", ".CMD", ".bat."):
            self.assertIsNone(events.valid_notify_command([PROGRAM + name]), name)
        self.assertIsNotNone(events.valid_notify_command([PROGRAM + ".exe"]))


class FirstAlert(unittest.TestCase):
    def test_the_first_alert_of_a_clean_repository_is_announced(self):
        clean = events.summarize({"a3": {"rows": [], "clean": ["demo"]}})
        dirty = events.summarize({"a3": {"rows": [{"repo": "demo", "codeql": 1, "sev": {"critical": 1}}], "clean": []}})
        self.assertIn("alerts_up", [e["kind"] for e in events.diff(clean, dirty, True)])
        self.assertNotIn("alerts_up", [e["kind"] for e in events.diff(events.summarize({}), dirty, True)])      # never read: its alerts are not new


class Redeliver(unittest.TestCase):
    def test_the_second_page_is_read(self):
        pages = {"first": 'HTTP/2.0 200 OK\nLink: <https://api.github.com/repos/me/demo/hooks/1/deliveries?cursor=v1_9&per_page=100>; rel="next"\n\n' + json.dumps([{"id": 1, "guid": "a" * 36, "status_code": 200}]),
                 "second": "HTTP/2.0 200 OK\n\n" + json.dumps([{"id": 2, "guid": "b" * 36, "status_code": 502}])}
        asked = []

        def run_gh(args):
            if args[1] == "-X":
                asked.append(args[-1])
                return 0, "", ""
            return 0, pages["second" if "cursor=" in args[-1] else "first"], ""

        recovery = redeliver.Recovery()
        config = {"webhook_redelivery": {}}
        with mock.patch.object(redeliver, "settings", return_value={"enabled": True, "hooks": ["repo:me/demo#1"], "max_per_run": 20, "max_age_hours": 24, "interval_minutes": 60}):
            self.assertEqual(recovery.run(config, run_gh), 1)
        self.assertIn("/deliveries/2/attempts", asked[0])

    def test_an_answer_that_cannot_be_read_is_an_error(self):
        items, problem = redeliver.Recovery().deliveries("repos/me/demo/hooks/1", lambda args: (0, "<html>", ""), 0)
        self.assertEqual(items, [])
        self.assertTrue(problem)


class Backpressure(unittest.TestCase):
    def test_the_limit_of_a_slow_cycle_goes_away(self):
        backpressure.reset()
        self.addCleanup(backpressure.reset)
        config = {"backpressure": {"enabled": True}}
        todo = [(f"r{i}", 5) for i in range(200)]
        backpressure.plan(todo, config)
        self.assertEqual(len(backpressure.plan(todo, config, last_seconds=900, interval=60)[0]), 100)
        for _ in range(30):
            read, waiting = backpressure.plan(todo, config, last_seconds=1, interval=60)
        self.assertEqual((len(read), waiting), (200, []))


class Linter(unittest.TestCase):
    def test_a_failure_without_output_is_not_clean(self):
        self.assertIsNone(external_linters._run([sys.executable, "-c", "import sys; sys.stderr.write('bad option'); sys.exit(3)"]))
        self.assertEqual(external_linters._run([sys.executable, "-c", "pass"]), [])


class OutsideCi(unittest.TestCase):
    @staticmethod
    def build(ident, branch, conclusion):
        return {"name": "ci", "id": ident, "branch": branch, "conclusion": conclusion, "status": "completed", "started": f"2026-01-0{ident}T00:00:00Z", "event": "push", "url": "", "sha": "", "source": ""}

    def test_a_red_stays_while_no_build_of_its_branch_is_seen(self):
        branches = {}
        reds, _ = extci_engine.verdicts([self.build(1, "main", "failure")], branches)
        self.assertEqual(len(reds), 1)
        kept, _ = extci_engine.verdicts([self.build(2, "feature", "success"), self.build(3, "feature", "success")], branches, reds)
        self.assertEqual(kept, reds)
        fixed, _ = extci_engine.verdicts([self.build(4, "main", "success")], branches, kept)
        self.assertEqual(fixed, [])


class Brief(unittest.TestCase):
    def test_without_a_feed_nothing_is_called_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = {"lessons": {"enabled": True}, "ai_alerts": {"enabled": False, "folder": tmp}}
            with mock.patch.object(lessons, "apply_now", return_value=[]), mock.patch.object(lessons, "analyze", return_value=[]):
                brief = lessons.pre_push_brief(config)
                book = lessons.render_markdown(config)
        self.assertIn("NOT KNOWN", brief)
        self.assertNotIn("Nothing open", brief)
        self.assertNotIn("No failure", book)


if __name__ == "__main__":
    unittest.main()
