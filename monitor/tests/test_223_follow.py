# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The follower of the runs in progress against a made-up GitHub: nothing is read while it is off or while the page only asks, an answer 304 is not charged, the floor of the allowance and the cap per
hour stop it, a finished run is not read again, the log of a step only exists once its job has ended, and what GitHub writes comes out cleaned. Invented names, no real calls."""
import base64
import json
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.families.follow import follow_engine as engine  # noqa: E402
from github_actions_monitor.families.follow import follow_graph  # noqa: E402

WORKFLOW = """name: CI
on: [push]
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - run: |
          needs: not-this-one
  build:
    name: Build ${{ matrix.os }}
    needs: lint
  test:
    needs: [lint,
            build]
  publish:
    needs:
    - test
  call:
    name: "Reusable"
    needs: [missing, test]
    uses: ./.github/workflows/x.yml
"""

NOW = 1_800_000_000.0
STAMP = "2027-01-15T07:%02d:%02dZ"


def config(**extra):
    return {"follow": dict({"enabled": True}, **extra)}


def step(number, status="completed", conclusion="success", begun=0, ended=1):
    return {"number": number, "name": f"step {number}", "status": status, "conclusion": conclusion, "started_at": STAMP % (0, begun), "completed_at": STAMP % (0, ended) if status == "completed" else None}


def job(job_id, name, status="in_progress", conclusion=None, steps=()):
    return {"id": job_id, "name": name, "status": status, "conclusion": conclusion, "created_at": STAMP % (0, 0), "started_at": STAMP % (0, 1), "completed_at": STAMP % (1, 0) if status == "completed" else None,
            "runner_name": "r-1", "runner_group_name": "Default", "labels": ["ubuntu-latest"], "html_url": "https://github.com/me/app/actions/runs/7/job/%d" % job_id, "steps": list(steps)}


class FakeHost:
    def __init__(self):
        self.active = [{"repo": "app", "id": 7, "name": "CI", "title": "a change", "number": 3, "attempt": 1, "branch": "main", "event": "push", "status": "in_progress", "started": STAMP % (0, 0),
                        "url": "https://github.com/me/app/actions/runs/7"}]
        self.run = {"name": "CI", "status": "in_progress", "conclusion": None, "path": ".github/workflows/ci.yml@main", "head_sha": "a" * 40, "run_number": 3, "run_attempt": 1, "head_branch": "main",
                    "event": "push", "run_started_at": STAMP % (0, 0), "html_url": "https://github.com/me/app/actions/runs/7"}
        self.jobs = [job(11, "lint", "completed", "success", [step(1, begun=1, ended=5), step(2, begun=5, ended=9)]), job(12, "Build linux", steps=[step(1, "in_progress", None, 10)])]
        self.annotations = [{"annotation_level": "warning", "message": "token ghp_" + "a" * 36 + " leaked for someone@example.org", "title": "t", "path": "a.c", "start_line": 4}]
        self.log = "\n".join(["2027-01-15T07:00:01.0000000Z first", "2027-01-15T07:00:05.5000000Z \x1b[31msecond\x1b[0m for someone@example.org", "continued without a time"])
        self.asked, self.remaining, self.fail, self.events, self.count = [], 4000, None, [], 0
        self.data = {"repos": ["app"], "rate": {"remaining": 4000}}

    def snapshot(self):
        return None if self.data is None else dict(self.data, active=self.active)

    def live(self):
        return self.count, list(self.events)

    def demo(self):
        return False

    def offline(self):
        return False

    def owner(self):
        return "me"

    def config(self):
        return config()

    def run_gh(self, args):
        endpoint = args[-1]
        self.asked.append(endpoint)
        if self.fail:
            return 1, "HTTP/2.0 403 Forbidden\nretry-after: 120\n\n{}", self.fail
        if endpoint.endswith("/logs"):
            return 0, self.log, ""
        if "/annotations" in endpoint:
            body = self.annotations
        elif "/jobs?" in endpoint:
            body = {"total_count": len(self.jobs), "jobs": self.jobs}
        elif "/contents/" in endpoint:
            body = {"content": base64.b64encode(WORKFLOW.encode()).decode()}
        else:
            body = self.run
        text = json.dumps(body, sort_keys=True)
        tag = 'W/"%x"' % (abs(hash(text)) % 16 ** 12)
        head = f"x-ratelimit-remaining: {self.remaining}\nx-ratelimit-reset: {int(NOW) + 600}\netag: {tag}"
        if f"If-None-Match: {tag}" in args:
            return 1, f"HTTP/2.0 304 Not Modified\n{head}\n\n", "gh: HTTP 304"
        return 0, f"HTTP/2.0 200 OK\n{head}\n\n{text}", ""


class Graph(unittest.TestCase):
    def test_needs_names_lists_and_matrix(self):
        graph = follow_graph.job_graph(WORKFLOW)
        self.assertEqual(list(graph), ["lint", "build", "test", "publish", "call"])
        self.assertEqual(graph["build"]["needs"], ["lint"])
        self.assertEqual(graph["test"]["needs"], ["lint", "build"])
        self.assertEqual(graph["publish"]["needs"], ["test"])
        self.assertEqual(graph["call"], {"name": "Reusable", "needs": ["test"]})
        self.assertEqual(follow_graph.match("Build linux", graph), "build")
        self.assertEqual(follow_graph.match("test (3.13, ubuntu)", graph), "test")
        self.assertEqual(follow_graph.match("Reusable / inner", graph), "call")
        self.assertIsNone(follow_graph.match("unknown", graph))
        self.assertEqual(follow_graph.depth(graph, "publish"), 3)
        self.assertEqual(follow_graph.job_graph("name: x"), {})
        self.assertEqual(follow_graph.depth({"a": {"needs": ["a"]}}, "a"), 1)

    def test_jobs_that_need_several_earlier_ones_do_not_take_for_ever(self):
        graph = {f"j{n}": {"name": f"j{n}", "needs": [f"j{m}" for m in range(max(0, n - 2), n)]} for n in range(30)}
        started = time.perf_counter()
        self.assertEqual([follow_graph.depth(graph, job_id) for job_id in graph], list(range(30)))
        every = {f"j{n}": {"name": f"j{n}", "needs": [f"j{m}" for m in range(n)]} for n in range(follow_graph.MAX_JOBS)}
        self.assertEqual(follow_graph.depths(every)[f"j{follow_graph.MAX_JOBS - 1}"], follow_graph.MAX_DEPTH)
        self.assertLess(time.perf_counter() - started, 3)

    def test_a_name_made_of_many_expressions_does_not_take_for_ever(self):
        graph = {"a": {"name": "x ${{ a }}-${{ b }}-${{ c }}-${{ d }}-${{ e }}-${{ f }}-${{ g }}-${{ h }} y", "needs": []}}
        started = time.perf_counter()
        self.assertIsNone(follow_graph.match("x " + "-" * 110, graph))
        self.assertLess(time.perf_counter() - started, 1)
        self.assertEqual(follow_graph.match("x 1-2-3-4-5-6-7-8 y", graph), "a")

    def test_the_fixed_parts_of_a_name_are_found_in_order_without_overlapping(self):
        def found(pattern, name):
            return follow_graph.match(name, {"a": {"name": pattern, "needs": []}})

        self.assertEqual(found("${{ a }} on ${{ b }}", "test on linux"), "a")
        self.assertEqual(found("ab${{ x }}ba", "abba"), "a")
        self.assertIsNone(found("ab${{ x }}ba", "aba"))
        self.assertIsNone(found("${{ x }}-a-${{ y }}-b-${{ z }}", "1-b-2-a-3"))

    def test_a_job_that_is_needed_twice_is_listed_once(self):
        graph = follow_graph.job_graph("""jobs:
  a:
    runs-on: x
  b:
    needs: [a, a, a]
""")
        self.assertEqual(graph["b"]["needs"], ["a"])


class Follow(unittest.TestCase):
    def setUp(self):
        self.host, self.now = FakeHost(), [NOW]
        self.follower = engine.Follower(self.host, clock=lambda: self.now[0], threads=False)

    def view(self, **extra):
        return self.follower.view(config(**extra))

    def test_a_run_github_no_longer_has_is_not_asked_again(self):
        self.follower.read = mock.Mock(side_effect=engine.Refused("missing"))
        self.follower.tick(config())
        self.follower.tick(config())
        self.follower.tick(config())
        self.assertEqual(self.follower.read.call_count, 1)
        self.assertEqual(self.view()["runs"], [])

    def test_off_reads_nothing(self):
        self.assertEqual(self.follower.tick({}), "off")
        self.assertEqual(self.follower.view({})["enabled"], False)
        self.assertEqual(self.host.asked, [])

    def test_asking_for_the_list_reads_nothing_by_itself(self):
        out = self.view()
        self.assertEqual((out["state"], out["runs"], self.host.asked), ("starting", [], []))

    def test_the_tree_with_what_each_job_waits_for(self):
        self.assertEqual(self.follower.tick(config()), "")
        out = self.view()
        self.assertEqual(out["state"], "following")
        run = out["runs"][0]
        jobs = {row["name"]: row for row in run["jobs"]}
        self.assertEqual(jobs["Build linux"]["needs"], ["lint"])
        self.assertEqual(jobs["Build linux"]["waiting_for"], [])
        self.assertEqual(jobs["test"]["status"], "pending")
        self.assertEqual(jobs["test"]["waiting_for"], ["Build ${{ matrix.os }}"])
        self.assertEqual(jobs["lint"]["runner"], "r-1")
        self.assertEqual(len(jobs["lint"]["steps"]), 2)
        self.assertIsNone(jobs["lint"]["annotations"])

    def test_only_runs_in_progress_are_asked_for(self):
        self.host.active = []
        self.follower.tick(config())
        self.assertEqual(self.host.asked, [])

    def test_an_answer_304_is_not_charged_and_a_full_read_comes_back_after_a_while(self):
        self.follower.tick(config(dependencies=False))
        self.assertEqual(self.follower.charged(), 2)      # the run and its jobs
        for _turn in range(engine.FULL_EVERY):
            self.follower.tick(config(dependencies=False))
        self.assertEqual(self.follower.charged(), 2)
        self.follower.tick(config(dependencies=False))
        self.assertEqual(self.follower.charged(), 3)
        self.assertEqual(sum(1 for e in self.host.asked if e.endswith("/runs/7")), 1)      # while a job runs, only the jobs are asked for

    def test_the_workflow_file_is_read_once(self):
        for _turn in range(3):
            self.follower.tick(config())
        self.assertEqual(sum(1 for e in self.host.asked if "/contents/" in e), 1)

    def test_the_floor_of_the_allowance_stops_it(self):
        self.host.remaining = 900
        self.follower.tick(config(dependencies=False))
        asked = len(self.host.asked)
        self.assertEqual(self.follower.tick(config()), "quota_floor")
        self.assertEqual(len(self.host.asked), asked)
        self.assertEqual(self.view()["state"], "quota_floor")
        self.now[0] += 700      # the allowance was renewed
        self.host.remaining = 5000
        self.assertEqual(self.follower.tick(config()), "")

    def test_the_cap_per_hour_stops_it(self):
        for _call in range(60):
            self.follower._charge()
        self.assertEqual(self.follower.tick(config(max_calls_per_hour=60)), "hour_cap")
        self.assertEqual(self.host.asked, [])
        self.now[0] += 3601
        self.assertEqual(self.follower.tick(config(max_calls_per_hour=60)), "")

    def test_a_rate_limit_makes_it_wait_what_github_says(self):
        self.host.fail = "gh: API rate limit exceeded (HTTP 403)"
        self.assertEqual(self.follower.tick(config()), "rate_limited")
        asked = len(self.host.asked)
        self.now[0] += 100
        self.assertEqual(self.follower.tick(config()), "rate_limited")
        self.assertEqual(len(self.host.asked), asked)
        self.assertTrue(self.view()["resume_at"])
        self.now[0] += 30
        self.host.fail = None
        self.assertEqual(self.follower.tick(config()), "")

    def test_a_finished_run_is_read_to_the_end_and_then_left_alone(self):
        self.follower.tick(config())
        self.host.active = []
        self.host.run.update(status="completed", conclusion="success")
        self.host.jobs = [job(11, "lint", "completed", "success"), job(12, "Build linux", "completed", "success")]
        self.follower.tick(config())
        out = self.view()
        self.assertEqual((out["runs"][0]["status"], out["runs"][0]["conclusion"]), ("completed", "success"))
        self.assertNotIn("pending", [row["status"] for row in out["runs"][0]["jobs"]])
        asked = len(self.host.asked)
        self.follower.tick(config())
        self.assertEqual(len(self.host.asked), asked)
        self.now[0] += engine.KEEP_DONE_S + 1
        self.follower.tick(config())
        self.assertEqual(self.view()["runs"], [])

    def test_no_more_than_the_chosen_number_of_runs_and_the_rest_is_said(self):
        self.host.active = [dict(self.host.active[0], id=number) for number in range(1, 5)]
        self.follower.tick(config(max_runs=2, dependencies=False))
        out = self.view()
        self.assertEqual((len(out["runs"]), out["more"]), (2, 2))

    def test_a_webhook_event_adds_a_run_the_cycle_has_not_seen(self):
        self.host.active = []
        self.host.events = [{"event": "workflow_run", "repo": "app", "run_id": 7, "status": "queued", "workflow": "CI", "branch": "main", "attempt": 1},
                            {"event": "workflow_run", "repo": "not-watched", "run_id": 8, "status": "queued"}]
        self.follower.tick(config())
        self.assertEqual([(r["repo"], r["id"]) for r in self.view()["runs"]], [("app", 7)])

    def test_annotations_are_off_by_default_and_come_out_cleaned(self):
        self.follower.tick(config())
        self.assertFalse(any("/annotations" in e for e in self.host.asked))
        self.follower.tick(config(annotations=True))
        self.follower.tick(config(annotations=True))
        self.assertEqual(sum(1 for e in self.host.asked if "/annotations" in e), 1)      # once for each job that ended
        text = json.dumps(self.view()["runs"])
        self.assertNotIn("ghp_", text)
        self.assertNotIn("someone@example.org", text)

    def test_the_log_of_a_step_only_once_the_job_has_ended(self):
        self.follower.tick(config())
        self.assertEqual(self.follower.step_log(config(), "app", 7, 11, 1), {"ok": False, "error": "off"})
        on = config(step_logs=True)
        self.assertEqual(self.follower.step_log(on, "app", 7, 12, 1)["error"], "running")
        self.assertEqual(self.follower.step_log(on, "app", 7, 99, 1)["error"], "request")
        self.assertEqual(self.follower.step_log(on, "other", 7, 11, 1)["error"], "request")
        self.assertEqual(self.follower.step_log(on, "app", "7", 11, 1)["error"], "request")
        first = self.follower.step_log(on, "app", 7, 11, 1)
        second = self.follower.step_log(on, "app", 7, 11, 2)
        self.assertEqual(first["lines"], ["first"])
        self.assertEqual(second["lines"][1], "continued without a time")
        self.assertNotIn("someone@example.org", second["lines"][0])
        self.assertNotIn("\x1b", second["lines"][0])
        self.assertEqual(sum(1 for e in self.host.asked if e.endswith("/logs")), 1)

    def test_check_now_is_refused_twice_in_a_row(self):
        self.assertEqual(self.follower.check_now({})["error"], "off")
        self.assertTrue(self.follower.check_now(config())["ok"])
        self.assertEqual(self.follower.check_now(config())["error"], "too_soon")

    def test_before_the_first_cycle_nothing_is_read(self):
        self.host.data = None
        self.assertEqual(self.follower.tick(config()), "waiting_cycle")
        self.assertEqual(self.host.asked, [])

    def test_the_demonstration_is_invented_and_reads_nothing(self):
        self.host.demo = lambda: True
        out = self.view()
        self.assertEqual(out["state"], "demo")
        self.assertEqual(len(out["runs"]), 2)
        self.assertEqual(self.host.asked, [])


class Page(unittest.TestCase):
    PAGE = (HERE / "src" / "github_actions_monitor" / "families" / "follow" / "page.js").read_text(encoding="utf-8")

    def test_nothing_of_github_is_written_as_markup_and_only_the_monitor_is_asked(self):
        for forbidden in ("innerHTML", "insertAdjacentHTML", "api.github.com"):
            self.assertNotIn(forbidden, self.PAGE)

    def test_it_stops_when_hidden_and_only_state_changes_are_spoken(self):
        for needle in ("document.hidden", "visibilitychange", '"aria-live","polite"', 'CURTAB==="now"'):
            self.assertIn(needle, self.PAGE)


if __name__ == "__main__":
    unittest.main()
