# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The snapshot of the Sentinel never waits for the scan of the workflow files of the clones, and the page never waits for ever for a Sentinel view: a scan that is due runs in a thread of its own,
whoever asks gets the last picture at once, and the views of the page are cut after a time limit and not asked again while one is in flight."""
import json
import re
import sys
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
from github_actions_monitor.app import actions_monitor as am  # noqa: E402
from github_actions_monitor.sentinels import sentinel_local as sl  # noqa: E402

PAGE = (HERE / "assets" / "static" / "actions_monitor.html").read_text(encoding="utf-8")
LANGS = ("en", "es", "de", "fr", "it", "ja", "zh", "pt")
REPOS = [f"repo-{n:03d}" for n in range(131)]      # the size of the account where the page stood still


def sentinel():
    ctx = {"repos_fn": lambda: list(REPOS), "runs_fn": dict, "eco_fn": lambda r: "other", "data_fn": lambda: None, "gh": None, "run_gh": None, "sample_fn": dict}
    return sl.Sentinel(ctx, {})


class SlowScan:
    """A scan of the clones that does not end until the test says so."""

    def __init__(self):
        self.started, self.release, self.calls = threading.Event(), threading.Event(), 0

    def __call__(self, sentinel_self, repos):
        self.calls += 1
        self.started.set()
        self.release.wait(30)
        value = {"by_repo": {}, "summary": {"findings": 0, "repos": 0, "bad": 0, "warn": 0, "info": 0, "by_rule": {}, "top": []}, "in_report": True}
        sentinel_self.lint_cache = {"at": time.time(), "value": value, "version": (sentinel_self.remote.version, sentinel_self.sparse["version"])}
        return value


class SnapshotDoesNotWait(unittest.TestCase):
    def run_snapshot(self, s, seconds=10):
        out = []
        runner = threading.Thread(target=lambda: out.append(s.snapshot()), daemon=True)
        began = time.time()
        runner.start()
        runner.join(seconds)
        return (out[0] if out else None), time.time() - began

    def test_a_scan_that_takes_minutes_does_not_hold_the_snapshot(self):
        s, scan = sentinel(), SlowScan()
        self.addCleanup(scan.release.set)
        with mock.patch.object(sl.workspace, "has_workspace", return_value=True), mock.patch.object(sl.Sentinel, "_lint", lambda self, repos: scan(self, repos)):
            snap, seconds = self.run_snapshot(s)
            self.assertIsNotNone(snap, "the snapshot waited for the scan of the clones")
            self.assertLess(seconds, 8)
            self.assertTrue(scan.started.wait(5), "the scan is due and runs in its own thread")
            again, seconds = self.run_snapshot(s)
            self.assertIsNotNone(again)
            self.assertEqual(scan.calls, 1, "one scan at a time, however many readers ask meanwhile")
            scan.release.set()
            s.lint_thread.join(10)
            self.assertIsNotNone(s.lint_cache["value"], "the scan that ended left its picture")

    def test_a_stale_picture_is_served_at_once_while_the_new_one_is_read(self):
        s, scan = sentinel(), SlowScan()
        self.addCleanup(scan.release.set)
        old = {"by_repo": {"repo-001": []}, "summary": {"findings": 0, "repos": 1}}
        s.lint_cache = {"at": 1.0, "value": old, "version": (s.remote.version, s.sparse["version"])}
        with mock.patch.object(sl.workspace, "has_workspace", return_value=True), mock.patch.object(sl.Sentinel, "_lint", lambda self, repos: scan(self, repos)):
            started = time.time()
            self.assertIs(s._lint_view(list(REPOS)), old)
            self.assertLess(time.time() - started, 2)
            self.assertTrue(scan.started.wait(5))

    def test_a_fresh_picture_starts_no_scan(self):
        s = sentinel()
        value = {"by_repo": {}, "summary": {}}
        s.lint_cache = {"at": time.time(), "value": value, "version": (s.remote.version, s.sparse["version"])}
        with mock.patch.object(sl.workspace, "has_workspace", return_value=True), mock.patch.object(sl.Sentinel, "_lint") as scan:
            self.assertIs(s._lint_view(list(REPOS)), value)
        scan.assert_not_called()

    def test_without_workspace_there_is_nothing_to_scan(self):
        s = sentinel()
        with mock.patch.object(sl.workspace, "has_workspace", return_value=False), mock.patch.object(sl.Sentinel, "_lint") as scan:
            self.assertIsNone(s._lint_view(list(REPOS)))
        scan.assert_not_called()

    def test_the_views_that_read_the_snapshot_do_not_wait_for_the_scan(self):
        """The panels, the health of the team and the alerts of the page all read the snapshot: none of them waits for a scan that is running."""
        s, scan = sentinel(), SlowScan()
        self.addCleanup(scan.release.set)
        s.loading = ""
        calls = {"panels": lambda: am.panel_list("en"), "health": lambda: am.health_views(), "red": lambda: am.actions_red_rows({})}
        with mock.patch.object(sl.workspace, "has_workspace", return_value=True), mock.patch.object(sl.Sentinel, "_lint", lambda self, repos: scan(self, repos)),                 mock.patch.dict(am.SENTINEL, {"obj": s, "registry": None}), mock.patch.dict(am.LITE, {"on": False}):
            for name, call in calls.items():
                done = []
                runner = threading.Thread(target=lambda c=call: done.append(c()), daemon=True)
                runner.start()
                runner.join(10)
                self.assertTrue(done, f"{name} waited for the scan of the clones")


class PageDoesNotWaitForEver(unittest.TestCase):
    def body(self, name):
        start = PAGE.index(f"async function {name}(")
        return PAGE[start:PAGE.index("\nasync function ", start + 10) if "\nasync function " in PAGE[start + 10:] else start + 3000]

    def test_every_view_of_the_sentinel_has_a_time_limit_and_one_round_at_a_time(self):
        self.assertRegex(PAGE, r"const SENT_FETCH_MS=\d+")
        self.assertIn("AbortController", PAGE[PAGE.index("async function fetchJ("):][:400])
        for name in ("alertsTick", "diffTick", "sentTick"):
            text = self.body(name)
            self.assertNotIn('await fetch("/api/', text, f"{name} asks without a time limit")
            self.assertIn("roundFree(", text, f"{name} may start while the last round still runs")

    def test_the_tab_says_it_is_loading_and_draws_each_part_as_it_arrives(self):
        text = self.body("sentTick")
        self.assertIn('T("ui.sent_wait")', text)
        self.assertIn('T("ui.sent_slow"', text)
        self.assertLess(text.index("renderSent()"), text.index('"/api/sentinel/collab"'), "the tab is drawn before the other views are asked")

    def test_the_new_words_exist_in_the_eight_languages(self):
        for lang in LANGS:
            keys = json.loads((HERE / "assets" / "locales" / f"{lang}.json").read_text(encoding="utf-8"))
            for key in ("ui.sent_wait", "ui.sent_slow"):
                self.assertTrue(str(keys.get(key, "")).strip(), (lang, key))
            self.assertEqual(sorted(re.findall(r"\{(\w+)\}", keys["ui.sent_slow"])), ["n", "s"], lang)


if __name__ == "__main__":
    unittest.main()
