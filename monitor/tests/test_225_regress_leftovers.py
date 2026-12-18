# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Regression tests that named no case before: a source of external CI that drips its answer is cut by the time of the whole answer and not only by the time of each read of the socket, a source that was
read well long ago is shown as stale, the history of a version does not announce as coming later what that version already carries, and the transient failures of the network are told apart from the real ones."""
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))
sys.path.insert(0, str(HERE / "tools"))

import _testenv  # noqa: F401,E402
import extci_fake_servers as fake  # noqa: E402
from github_actions_monitor.integrations.external_ci import extci_engine as engine  # noqa: E402
from github_actions_monitor.integrations.external_ci.extci_fetch import Failed, Reader  # noqa: E402


class Drip:
    """An answer that gives one byte at a time and never ends."""

    def __init__(self, clock):
        self.clock, self.reads = clock, 0

    def read1(self, size):
        self.reads += 1
        self.clock[0] += 1.0
        return b"x"


class WholeAnswerTime(unittest.TestCase):
    def reader(self, timeout_s=2):
        source = {"kind": "gitlab", "url": "http://127.0.0.1:1", "repo": "r", "id": "gitlab:r"}
        return Reader(source, {"timeout_s": timeout_s, "max_bytes": 10 ** 9, "allow_private_targets": True})

    def test_a_server_that_drips_is_cut_when_the_time_of_the_whole_answer_is_over(self):
        clock = [1000.0]
        drip = Drip(clock)
        with mock.patch("github_actions_monitor.integrations.external_ci.extci_fetch.time.monotonic", lambda: clock[0]):
            with self.assertRaises(Failed) as caught:
                self.reader(2)._read_all(drip, 10 ** 6)
        self.assertEqual(caught.exception.reason, "timeout")
        self.assertLessEqual(drip.reads, 6, "twice the time of one read, not an endless wait")

    def test_a_quick_answer_is_read_whole(self):
        class Quick:
            def __init__(self):
                self.parts = [b"ab", b"cd", b""]

            def read1(self, size):
                return self.parts.pop(0)
        self.assertEqual(self.reader()._read_all(Quick(), 100), b"abcd")


class StaleSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server, cls.base = fake.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        engine.forget()
        self.addCleanup(engine.forget)

    def test_a_source_not_read_well_for_a_long_time_is_stale_not_current(self):
        config = {"external_ci": {"enabled": True, "sources": [fake.sources(self.base)[1]], "allow_private_targets": True, "refresh_seconds": 300}}
        engine.refresh(config, now=1000.0)
        row = engine.status(config)["sources"][0]
        self.assertEqual(row["state"], "red")
        with engine.LOCK:
            entry = engine.STATE[row["id"]]
            entry["last_try"] = entry["last_ok"] + 5 * 300 + 1
        row = engine.status(config)["sources"][0]
        self.assertEqual((row["state"], row["reason"]), ("degraded", "stale"))


class HistoryOfAVersion(unittest.TestCase):
    def test_2_2_0_does_not_announce_as_coming_later_the_keyring_and_the_check_it_carries(self):
        text = (HERE / "CHANGELOG.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        start = text.index("## [2.2.0]")
        section = text[start:text.index("\n## [", start + 5)]
        self.assertIn("keyring of public keys", section)
        self.assertIsNone(re.search(r"(keyring|verify-release)[^\n]{0,120}(arrive|come|follow)[^\n]{0,20}separately", section, re.I))


class TransientFailures(unittest.TestCase):
    def test_a_failure_of_the_network_is_not_a_real_red_and_a_real_one_still_is(self):
        from github_actions_monitor.integrations import ai_alerts
        for text in ("HTTP 502: Bad Gateway", "ConnectionResetError: ECONNRESET", "OSError: [WinError 10053] connection aborted", "Server returned 504"):
            self.assertEqual(ai_alerts.classify("failure", text)[0], "transient", text)
        for text in ("AssertionError: expected 5 got 6", "Tests failed: 5 failed"):
            self.assertEqual(ai_alerts.classify("failure", text)[0], "real", text)


if __name__ == "__main__":
    unittest.main()
