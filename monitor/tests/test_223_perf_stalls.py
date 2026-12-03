# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Causes of the restarts of the watchdog: slow readings under the lock of the picture, a first scan of the clones one at a time, a computer that slept, and optional reads without a time limit."""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from github_actions_monitor.app import actions_monitor as am  # noqa: E402
from github_actions_monitor.app import cycle_watch, toolconfig  # noqa: E402
from github_actions_monitor.delivery import mainsource  # noqa: E402
from github_actions_monitor.integrations import mirror, reports  # noqa: E402
from github_actions_monitor.sentinels import sentinel_local as sl  # noqa: E402

GIT = shutil.which("git")


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *args], cwd=cwd, check=True, capture_output=True)


class SlowReadsOutsideTheLock(unittest.TestCase):
    def test_the_lock_is_free_while_the_files_are_read(self):
        ctx = {"repos_fn": lambda: ["a"], "runs_fn": dict, "eco_fn": lambda r: "other", "data_fn": lambda: None, "gh": None, "run_gh": None, "sample_fn": dict}
        sentinel = sl.Sentinel(ctx, {})
        free = {}

        def probe(name, value):
            def run(*_args, **_kwargs):
                def look():
                    got = sentinel.lock.acquire(timeout=2)
                    free[name] = got
                    if got:
                        sentinel.lock.release()
                other = threading.Thread(target=look, daemon=True)
                other.start()
                other.join(5)
                return value
            return run

        with mock.patch.object(sentinel, "_lint_view", side_effect=probe("lint", None)), mock.patch.object(sentinel, "_pins", side_effect=probe("pins", {})), \
                mock.patch.object(sentinel, "_local", side_effect=probe("local", {})), mock.patch.object(sentinel, "_audits", side_effect=probe("audits", {})), \
                mock.patch.object(sl, "compute_snapshot", return_value=None):
            sentinel.snapshot()
        self.assertEqual(free, {"lint": True, "pins": True, "local": True, "audits": True})


@unittest.skipUnless(GIT, "git is needed")
class WarmClones(unittest.TestCase):
    def test_the_scan_after_warm_starts_no_git_process(self):
        tmp = tempfile.mkdtemp(prefix="warm_")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        clones = []
        for name in ("one", "two"):
            origin, clone = Path(tmp) / f"{name}.git", Path(tmp) / name
            git(tmp, "init", "-q", "--bare", "-b", "main", str(origin))
            git(tmp, "clone", "-q", str(origin), str(clone))
            git(clone, "checkout", "-q", "-b", "main")
            (clone / ".github" / "workflows").mkdir(parents=True)
            (clone / ".github" / "workflows" / "ci.yml").write_text(f"name: {name}\n", encoding="utf-8", newline="")
            git(clone, "add", ".")
            git(clone, "commit", "-q", "-m", "ci")
            git(clone, "push", "-q", "origin", "main")
            clones.append(clone)
        mainsource._KEPT_TEXTS.clear()
        self.addCleanup(mainsource._KEPT_TEXTS.clear)
        self.assertEqual(mainsource.warm(clones), 2)
        self.assertEqual(mainsource.warm(clones), 0)
        with mock.patch.object(mainsource, "_git") as spy:
            self.assertEqual([mainsource.workflow_texts(c)[0]["ci.yml"] for c in clones], ["name: one\n", "name: two\n"])
        spy.assert_not_called()


class SleptComputer(unittest.TestCase):
    def watch(self):
        now = [1000.0]
        watch = cycle_watch.CycleWatch(clock=lambda: now[0])
        watch.begin()
        return watch, now

    def test_the_time_asleep_is_not_a_stuck_cycle(self):
        watch, now = self.watch()
        now[0] += 8 * 3600
        self.assertEqual(cycle_watch.forgive_sleep(watch, 1010.0, 30), 8 * 3600 - 40)
        self.assertEqual(cycle_watch.check(watch, 600, True), "")

    def test_a_cycle_that_is_really_stuck_is_still_seen(self):
        watch, now = self.watch()
        last = now[0]
        for _look in range(25):
            now[0] += 30
            self.assertEqual(cycle_watch.forgive_sleep(watch, last, 30), 0)
            last = now[0]
        self.assertEqual(cycle_watch.check(watch, 600, True), "stuck")

    def test_a_cycle_that_began_after_the_sleep_never_starts_in_the_future(self):
        watch, now = self.watch()
        cycle_watch.forgive_sleep(watch, now[0] - 5000, 30)
        self.assertEqual(watch.running_seconds(), 0)


class UpkeepTime(unittest.TestCase):
    def test_a_third_of_the_time_of_the_watchdog(self):
        with mock.patch.object(am, "LIVE_CONFIG", None):
            self.assertEqual(am.upkeep_budget({"watchdog_minutes": 9}), 180)
            self.assertEqual(am.upkeep_budget({"watchdog_minutes": 0}), 200)

    def test_reports_read_nothing_once_the_time_is_used_up(self):
        read = mock.Mock()
        config = {"reports": {"queue": True, "supply_chain": True, "workflow_hygiene": True}}
        self.assertEqual(reports.cycle(config, "owner", ["a"], [{"status": "completed", "queued": 100, "id": 1, "repo": "a"}], read, stop=lambda: True), 0)
        read.assert_not_called()

    def test_the_mirror_lists_nothing_once_the_time_is_used_up(self):
        lister = mock.Mock()
        tmp = tempfile.mkdtemp(prefix="mirror_")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        with mock.patch.object(mirror, "settings", return_value={"enabled": True, "folder": tmp, "max_per_cycle": 5, "max_mb": 10, "keep_days": 1}):
            mirror.cycle({}, [{"status": "completed", "repo": "a", "id": 1}], "owner", lister, mock.Mock(), stop=lambda: True)
        lister.assert_not_called()


class EcosystemFile(unittest.TestCase):
    def test_it_is_read_once_until_it_changes(self):
        tmp = tempfile.mkdtemp(prefix="eco_")
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        path = Path(tmp) / "ecosystems.json"
        path.write_text(json.dumps({"ecosystems": {"one": {"prefixes": ["A-"]}}}), encoding="utf-8")
        with mock.patch.dict("os.environ", {"MONITOR_ECOSYSTEMS_FILE": str(path)}), mock.patch.dict(toolconfig._ecosystems_override, {"value": None}):
            with mock.patch.object(toolconfig, "_read_json", wraps=toolconfig._read_json) as spy:
                self.assertEqual(list(toolconfig.ecosystems({})), ["one"])
                self.assertEqual(list(toolconfig.ecosystems({})), ["one"])
                self.assertEqual(spy.call_count, 1)
                path.write_text(json.dumps({"ecosystems": {"second": {"prefixes": ["B-"]}}}), encoding="utf-8")
                self.assertEqual(list(toolconfig.ecosystems({})), ["second"])


if __name__ == "__main__":
    unittest.main()
