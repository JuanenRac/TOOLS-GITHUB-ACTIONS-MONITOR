# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Regression tests that were still missing: what the changelog announces about commands is true, a source of the external CI that has not been read for long is shown as stale and one that drips its answer
cannot hold the others, and a transient answer of GitHub is told from a real failure also inside a log."""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.families import supply  # noqa: E402
from github_actions_monitor.integrations import ai_alerts  # noqa: E402
from github_actions_monitor.integrations.external_ci import extci_engine as engine  # noqa: E402
from github_actions_monitor.integrations.external_ci import extci_fetch  # noqa: E402

SUFFIXES = ("", "_spa", "_deu", "_fra", "_ita", "_jpn", "_zho", "_por")
LATER = re.compile(r"\b(?:arrives?|comes?|come|will arrive|will come)\s+(?:separately|later)\b", re.IGNORECASE)


class AnnouncedCommands(unittest.TestCase):
    def test_a_command_is_not_announced_as_coming_later_when_it_exists(self):
        names = {command.name for command in supply.FAMILY.commands}
        self.assertTrue({"keyring", "verify-release"} <= names)
        text = (HERE / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertEqual(LATER.findall(text), [], "an entry says that commands arrive separately or later")

    def test_the_update_guide_names_both_commands_in_the_eight_languages(self):
        for suffix in SUFFIXES:
            text = (HERE / "docs" / f"UPDATE{suffix}.md").read_text(encoding="utf-8")
            self.assertIn("verify-release", text, suffix)
            self.assertIn("keyring", text, suffix)

    def test_every_word_of_keyring_is_a_word_of_the_command(self):
        command = next(c for c in supply.FAMILY.commands if c.name == "keyring")
        self.assertEqual(set(command.words), {"list", "add", "revoke", "verify", "check-rotation"})


class SourceAge(unittest.TestCase):
    LINE = "gitlab;repo=mirror;url=http://127.0.0.1:9;project=group/app"

    def setUp(self):
        engine.forget()
        self.addCleanup(engine.forget)
        self.config = {"external_ci": {"enabled": True, "sources": [self.LINE], "allow_private_targets": True, "refresh_seconds": 300}}
        self.source = engine.configured(self.config)[0]

    def status(self, last_ok, last_try):
        entry = engine._entry(self.source)
        entry.update(last_ok=last_ok, last_try=last_try, judged=1)
        return engine.status(self.config)["sources"][0]

    def test_a_source_not_read_for_four_intervals_is_stale_and_degraded(self):
        row = self.status(1000.0, 1000.0 + 4 * 300 + 1)
        self.assertEqual((row["state"], row["reason"]), ("degraded", "stale"))

    def test_a_source_read_within_four_intervals_is_not_stale(self):
        row = self.status(1000.0, 1000.0 + 4 * 300)
        self.assertEqual((row["state"], row["reason"]), ("ok", ""))

    def test_the_interval_is_the_one_of_the_settings_with_a_floor_of_five_minutes(self):
        self.config["external_ci"]["refresh_seconds"] = 60
        self.assertEqual(self.status(1000.0, 1000.0 + 4 * 300 - 1)["state"], "ok")
        self.config["external_ci"]["refresh_seconds"] = 3600
        self.assertEqual(self.status(1000.0, 1000.0 + 4 * 300 + 1)["state"], "ok")
        self.assertEqual(self.status(1000.0, 1000.0 + 4 * 3600 + 1)["state"], "degraded")


class Drip(unittest.TestCase):
    class Answer:
        def read1(self, size):
            return b"x"

    def reader(self):
        config = {"external_ci": {"enabled": True, "sources": [SourceAge.LINE], "allow_private_targets": True, "timeout_s": 2}}
        return extci_fetch.Reader(engine.configured(config)[0], engine.settings(config))

    def test_an_answer_that_drips_stops_at_twice_the_timeout(self):
        ticks = iter(range(0, 1000))
        with mock.patch.object(extci_fetch.time, "monotonic", lambda: float(next(ticks))):
            with self.assertRaises(extci_fetch.Failed) as caught:
                self.reader()._read_all(self.Answer(), 10_000)
        self.assertEqual(caught.exception.reason, "timeout")

    def test_an_answer_that_ends_in_time_is_read_whole(self):
        pieces = [b"abc", b"def", b""]

        class Whole:
            def read1(self, size):
                return pieces.pop(0)

        self.assertEqual(self.reader()._read_all(Whole(), 10_000), b"abcdef")


class TransientInsideALog(unittest.TestCase):
    def test_a_server_error_in_the_middle_of_a_log_is_transient(self):
        log = "Run actions/checkout\nfetching\ngh: HTTP 502: Bad Gateway\nError: Process completed with exit code 1.\n"
        self.assertEqual(ai_alerts.classify("failure", log)[0], "transient")

    def test_a_cut_connection_with_a_real_assertion_is_still_looked_at_by_its_text(self):
        for text in ("OSError: [WinError 10053] connection aborted", "ConnectionResetError: ECONNRESET"):
            self.assertEqual(ai_alerts.classify("failure", text)[0], "transient", text)
        self.assertEqual(ai_alerts.classify("failure", "FAILED tests/test_x.py::test_a - AssertionError")[0], "real")


if __name__ == "__main__":
    unittest.main()
