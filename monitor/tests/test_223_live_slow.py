# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""More failures seen on a monitor that runs all day: a failure swallowed thousands of times that nobody was told about, log lines out of order, a sample of jobs that held the cycle for minutes
and a count of workflows that changed from one cycle to the next."""
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from github_actions_monitor.app import actions_monitor, degraded      # noqa: E402
from github_actions_monitor.sentinels import sentinel_local      # noqa: E402


class RepeatedFailureT(unittest.TestCase):
    def setUp(self):
        degraded.reset()
        self.addCleanup(degraded.reset)

    def fail(self, origin, times):
        for _ in range(times):
            degraded.note(origin, KeyError("what"))

    def test_only_a_failure_repeated_enough_and_still_happening_is_listed(self):
        self.fail("lessons.record", 5)
        self.fail("sound.watch", 2)
        self.assertEqual([(r["origin"], r["kind"], r["count"]) for r in degraded.repeated(5)], [("lessons.record", "KeyError", 5)])
        self.assertEqual(degraded.repeated(0), [])
        self.assertEqual(degraded.repeated(5, now=time.time() + degraded.REPEAT_WINDOW + 5), [])

    def test_it_is_a_warning_of_the_system_with_the_place(self):
        self.fail("lessons.record", 3)
        with mock.patch.object(actions_monitor, "LIVE_CONFIG", {"selfwatch": {"repeated_failure_after": 3}}):
            alerts = actions_monitor.repeated_failure_alerts()
        self.assertEqual([(a["code"], a["level"], a["sentinel"], a["id"]) for a in alerts], [("system.repeated_failure", "warning", "system", "system.repeated_failure:main:lessons.record")])
        self.assertIn("lessons.record", alerts[0]["title"])
        with mock.patch.object(actions_monitor, "LIVE_CONFIG", {"selfwatch": {"repeated_failure_after": 0}}):
            self.assertEqual(actions_monitor.repeated_failure_alerts(), [])


class CycleLogT(unittest.TestCase):
    def test_the_line_carries_the_moment_it_is_written(self):
        data = {"updated": "2020-01-01T00:00:00Z", "repos": [], "hot": 0, "refreshed": 0, "active": [], "issues": [], "rate": None}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "log.txt"
            with mock.patch.object(actions_monitor, "LOG_FILE", path), mock.patch.dict(actions_monitor.ETAG, {"cache": None}):
                actions_monitor.write_cycle_log(data)
            line = path.read_text(encoding="utf-8")
        self.assertNotIn("2020", line.split(" repos=")[0])
        self.assertIn("read=", line)

    def test_a_slow_step_is_named_and_a_quick_one_is_not(self):
        said = []
        with mock.patch.object(actions_monitor, "degraded_line", said.append):
            with actions_monitor.timed_step("quick"):
                pass
            with actions_monitor.timed_step("slow", limit=0):
                pass
        self.assertEqual(said, ["slow step=slow took=0s"])


class Store:
    def __init__(self):
        self.added = []

    def seen(self, run_id):
        return any(i == run_id for i, _jobs in self.added)

    def add_jobs(self, repo, name, run_id, jobs, steps):
        self.added.append((run_id, jobs))


class JobSampleT(unittest.TestCase):
    CFG = {"jobs_per_cycle": 6, "jobs_budget_s": 90, "steps": True}

    def setUp(self):
        actions_monitor.JOB_FAILURES.clear()
        self.addCleanup(actions_monitor.JOB_FAILURES.clear)
        self.runs = [{"id": n, "repo": "r", "name": "CI", "status": "completed", "conclusion": "success", "started": f"2026-01-0{n}"} for n in range(1, 7)]
        self.asked = []

    def sample(self, read, clock=time.monotonic):
        store = getattr(self, "store", None) or Store()
        self.store = store
        with mock.patch.object(actions_monitor, "source_runs", lambda config, data: self.runs), mock.patch.object(actions_monitor, "gh_read", read), \
                mock.patch.object(actions_monitor.toolconfig, "github_owner", lambda *a: "o"):
            actions_monitor.sample_jobs({}, {}, store, self.CFG, clock=clock)
        return store

    def test_no_new_read_starts_after_the_time_of_the_cycle(self):
        now = [0.0]

        def slow(endpoint, retries=0):
            self.asked.append(endpoint)
            now[0] += 55
            return {"jobs": []}
        self.sample(slow, clock=lambda: now[0])
        self.assertEqual(len(self.asked), 2)

    def test_a_passing_failure_stops_the_sample_and_the_third_one_skips_the_run(self):
        def timeout(endpoint, retries=0):
            self.asked.append(endpoint)
            raise RuntimeError("timeout")
        self.assertEqual(self.sample(timeout).added, [])
        self.assertEqual(len(self.asked), 1)
        self.sample(timeout)
        self.asked.clear()
        store = self.sample(timeout)
        self.assertEqual([i for i, _jobs in store.added], [6])      # the newest one, given up for good; the sample went on to the next and stopped there
        self.assertEqual(len(self.asked), 2)

    def test_a_run_github_refuses_for_good_is_skipped_at_once(self):
        def missing(endpoint, retries=0):
            raise RuntimeError("HTTP 404: Not Found")
        self.assertEqual(len(self.sample(missing).added), 6)


class WorkflowCountT(unittest.TestCase):
    def test_a_workflow_that_leaves_the_sample_still_counts_for_a_while(self):
        memory = {}
        both = {"r": [{"path": "a.yml"}, {"path": "b.yml"}]}
        self.assertEqual(sentinel_local.seen_workflows(memory, ["r"], both, 1000.0), 2)
        self.assertEqual(sentinel_local.seen_workflows(memory, ["r"], {"r": [{"path": "a.yml"}]}, 2000.0), 2)
        later = 2000.0 + sentinel_local.SEEN_WORKFLOW_DAYS * 86400
        self.assertEqual(sentinel_local.seen_workflows(memory, ["r"], {"r": [{"path": "a.yml"}]}, later), 1)
        self.assertEqual(sentinel_local.seen_workflows(memory, [], {}, later), 0)


if __name__ == "__main__":
    unittest.main()
