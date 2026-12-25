# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The automatic analysis of the new red runs: what of a log is sent, the fixed form of the answer with its quoted line, one call for one failure, the caps, the votes and the lessons.
`gh` is a fake runner and the model a fake local server; nothing leaves 127.0.0.1."""
import json
import os
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401
from github_actions_monitor import families
from github_actions_monitor.families.triage import triage_engine as triage
from github_actions_monitor.integrations import ai_alerts, ai_excerpt, lessons
from github_actions_monitor.security.redactor import redact
from github_actions_monitor.sentinels import ai_form, ai_models, sentinel_ai

CAUSE_LINE = "ERROR: the file firmware/size.txt differs from the committed one"
STAMP = "2026-03-01T10:00:00.0000000Z "


def log_of(*messages, job="build", step="Check"):
    return "".join(f"{job}\t{step}\t{STAMP}{m}\n" for m in messages)


def long_log(cause=CAUSE_LINE):
    """The line that matters is early; hundreds of lines of figures and clean up come after it."""
    return log_of("starting", "comparing the outputs", cause, *[f"figure {i}: value {i * 7} ok" for i in range(900)], "##[error]Process completed with exit code 1.")


ANSWER = f"CAUSE: the size file was not regenerated\nWHERE: firmware/size.txt\nDO: run the generator and commit it\nCONFIDENCE: high\nQUOTE: {CAUSE_LINE}"


class Fake(BaseHTTPRequestHandler):
    seen, answer = [], ANSWER

    def do_POST(self):
        Fake.seen.append(json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}"))
        raw = json.dumps({"choices": [{"message": {"content": Fake.answer}}], "usage": {"prompt_tokens": 1000, "completion_tokens": 100}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass


class Gh:
    """A fake of the read only calls to `gh`: the log of each run."""

    def __init__(self, logs=None, actor="JuanenRac", green=""):
        self.logs, self.actor, self.green, self.calls = logs or {}, actor, green, []

    def __call__(self, args, timeout=60):
        self.calls.append(args)
        if args[0] == "run":
            return 0, self.logs.get(int(args[2]), ""), ""
        path = args[1]
        if "/workflows/" in path:
            return 0, json.dumps({"workflow_runs": [{"id": 10 ** 9, "head_sha": self.green}] if self.green else []}), ""
        if path.endswith("per_page=100"):
            return 0, json.dumps({"jobs": [{"name": "build", "steps": [{"name": "Check", "conclusion": "failure"}]}]}), ""
        return 0, json.dumps({"actor": {"login": self.actor}, "head_branch": "main", "head_sha": "a" * 40, "workflow_id": 5, "name": "CI", "event": "push", "conclusion": "failure"}), ""


def red(repo, run, workflow="CI"):
    return {"repo": repo, "workflow": workflow, "conclusion": "failure", "streak": 1, "since": None, "url": f"https://github.com/JuanenRac/{repo}/actions/runs/{run}"}


class Excerpt(unittest.TestCase):
    def test_the_line_that_says_what_went_wrong_is_sent_even_when_hundreds_of_lines_follow_it(self):
        text = ai_excerpt.excerpt(long_log(), 5000)
        self.assertIn(CAUSE_LINE, text)
        self.assertLessEqual(len(text), 5000)
        self.assertNotIn(STAMP.strip(), text)
        self.assertIn("exit code 1", text)

    def test_a_short_log_goes_whole(self):
        self.assertNotIn(ai_excerpt.MARK_ERRORS, ai_excerpt.excerpt(log_of("one", CAUSE_LINE), 5000))

    def test_the_fingerprint_ignores_times_numbers_folders_and_the_repository(self):
        one = ai_excerpt.fingerprint("build: Check", ["ERROR in /home/runner/work/alpha/alpha/src/a.py line 12: run 123456 failed after 3.2 s"], "alpha")
        two = ai_excerpt.fingerprint("build: Check", ["ERROR in /home/runner/work/beta/beta/src/a.py line 90: run 999999 failed after 41 s"], "beta")
        self.assertEqual(one, two)
        self.assertNotEqual(one, ai_excerpt.fingerprint("build: Check", ["ERROR: another thing is missing"], "alpha"))
        self.assertEqual("", ai_excerpt.fingerprint("build: Check", ["##[error]Process completed with exit code 1."], "alpha"))


class Form(unittest.TestCase):
    def test_the_quoted_line_must_be_in_what_was_sent(self):
        good = ai_form.parse(ANSWER, "a\n" + CAUSE_LINE + "\nb")
        self.assertTrue(good["proof"])
        self.assertEqual("high", good["confidence"])
        invented = ai_form.parse(ANSWER, "nothing of the kind")
        self.assertFalse(invented["proof"])
        self.assertEqual("unknown", invented["confidence"])
        self.assertIsNone(ai_form.parse("I think the build broke.", "x"))


class Cleaner(unittest.TestCase):
    def test_the_folder_of_the_runner_is_not_a_persons_home(self):
        with mock.patch.object(Path, "home", return_value=Path("/home/someone")):      # on a hosted runner /home/runner IS the own home, and then it is hidden
            self.assertIn("/home/runner/work", redact("path /home/runner/work/x/y missing"))
            self.assertNotIn("/home/another", redact("path /home/another/x missing"))


class Prices(unittest.TestCase):
    def test_the_published_price_of_a_model_is_known(self):
        found = ai_models.published("anthropic", "claude-haiku-5-5")
        self.assertIsNotNone(found)

    def test_the_dated_name_and_the_openai_style_address_of_anthropic_have_the_same_price(self):
        plain = ai_models.published("anthropic", "claude-haiku-4-5")
        self.assertEqual({"in_per_mtok": 1.0, "out_per_mtok": 5.0}, plain)
        self.assertEqual(plain, ai_models.published("anthropic", "claude-haiku-4-5-20251001"))
        self.assertEqual(plain, ai_models.published("api.anthropic.com", "claude-haiku-4-5"))
        self.assertEqual({}, ai_models.published("api.example.com", "claude-haiku-4-5"))

    def test_a_name_without_the_date_of_the_listed_snapshot_exists(self):
        cfg = {"provider": "anthropic", "model": "claude-haiku-4-5"}
        listed = [{"id": "claude-haiku-4-5-20251001"}]
        self.assertEqual("exists", ai_models.check_model(cfg, listed)["state"])
        self.assertEqual("missing", ai_models.check_model(cfg, listed, model="claude-haiku-4")["state"])
        self.assertEqual("missing", ai_models.check_model({"provider": "ollama", "model": "claude-haiku-4-5"}, listed)["state"])


class Pass(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        Fake.seen, Fake.answer = [], ANSWER
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        env = mock.patch.dict(os.environ, {"FAKE_AI_KEY": "sk-test-" + "R" * 30, "MONITOR_DATA_DIR": str(root / "data"), "MONITOR_AI_DIR": str(root / "ai"), "MONITOR_CONFIG_DIR": str(root / "config")})
        env.start()
        self.addCleanup(env.stop)
        store = sentinel_ai.Store(root / "cache.json")
        patch = mock.patch.object(triage, "_store", lambda: store)
        patch.start()
        self.addCleanup(patch.stop)
        self.store = store

    def config(self, **auto):
        return {"github_owner": "JuanenRac", "ai_alerts": {"enabled": True}, "lessons": {"enabled": True, "allow_write": True},
                "ai": {"provider": "openai-compatible", "base_url": f"http://127.0.0.1:{self.server.server_address[1]}/v1", "model": "m-ok", "api_key_env": "FAKE_AI_KEY", "skill": False,
                       "auto": {"enabled": True, "notify": False, **auto}}}

    def turn_on(self, config, gh):
        self.assertEqual([], triage.run_once(config, gh, now=1000))

    def test_off_by_default_nothing_is_read_or_asked(self):
        config = self.config()
        del config["ai"]["auto"]
        ai_alerts.update(config, [red("alpha", 1)], now=1100)
        gh = Gh({1: long_log()})
        self.assertEqual([], triage.run_once(config, gh, now=1200))
        self.assertEqual(([], []), (gh.calls, Fake.seen))
        self.assertEqual(100, families.default_of("ai.auto.daily_limit"))

    def test_the_backlog_of_before_the_switch_is_left_alone(self):
        config = self.config()
        ai_alerts.update(config, [red("alpha", 1)], now=500)
        gh = Gh({1: long_log()})
        self.turn_on(config, gh)
        self.assertEqual([], Fake.seen)

    def test_one_failure_in_two_repositories_is_one_call_and_shows_in_the_brief_and_the_feed(self):
        config, gh = self.config(), Gh({1: long_log(), 2: long_log()})
        self.turn_on(config, gh)
        ai_alerts.update(config, [red("alpha", 1), red("beta", 2)], now=1100)
        done = triage.run_once(config, gh, now=1200)
        self.assertEqual(2, len(done))
        self.assertEqual(1, len(Fake.seen))
        self.assertIn(CAUSE_LINE, json.dumps(Fake.seen[0]))
        kept = {a["repo"]: a["ia"] for a in ai_alerts.alerts(config)}
        self.assertTrue(kept["alpha"]["proof"])
        self.assertIn("same_as", kept["beta"])
        brief = ai_alerts.read_brief(config)
        self.assertIn("the size file was not regenerated", brief)
        self.assertEqual(1, triage.load()["calls"])
        self.assertEqual([], triage.run_once(config, gh, now=1300))
        self.assertEqual(1, len(Fake.seen))
        ai_alerts.update(config, [red("alpha", 1), red("beta", 2)], now=1350)
        self.assertIn("Same cause (one analysis): beta", ai_alerts.read_brief(config))
        ai_alerts.update(config, [red("alpha", 1), red("beta", 2)], now=1400)
        self.assertTrue(all(a.get("ia") for a in ai_alerts.alerts(config)), "the answer stays while the red run is the same")

    def test_an_invented_line_is_marked_as_no_proof(self):
        config, gh = self.config(), Gh({1: long_log()})
        self.turn_on(config, gh)
        Fake.answer = ANSWER.replace(CAUSE_LINE, "the path does not exist")
        ai_alerts.update(config, [red("alpha", 1)], now=1100)
        triage.run_once(config, gh, now=1200)
        ia = ai_alerts.alerts(config)[0]["ia"]
        self.assertEqual((False, "unknown"), (ia["proof"], ia["confidence"]))

    def test_transient_failures_and_runs_of_other_people_are_never_sent(self):
        config = self.config()
        gh = Gh({1: log_of("fetching", "error: The requested URL returned 503 Service Unavailable")})
        self.turn_on(config, gh)
        ai_alerts.update(config, [red("alpha", 1)], now=1100)
        triage.run_once(config, gh, now=1200)
        stranger = Gh({2: long_log()}, actor="somebody")
        ai_alerts.update(config, [red("beta", 2)], now=1100)
        triage.run_once(config, stranger, now=1200)
        self.assertEqual([], Fake.seen)

    def test_the_caps_stop_the_calls_and_do_not_take_from_the_questions_of_a_person(self):
        config = self.config(daily_limit=1)
        config["ai"]["daily_limit"] = 1
        gh = Gh({1: long_log("ERROR: first thing is missing"), 2: long_log("ERROR: second thing is missing")})
        self.turn_on(config, gh)
        ai_alerts.update(config, [red("alpha", 1), red("beta", 2)], now=1100)
        self.assertEqual(1, len(triage.run_once(config, gh, now=1200)))
        self.assertEqual(1, len(Fake.seen))
        self.assertEqual(0, self.store.used_today())

    def test_too_few_useful_answers_stop_it(self):
        config, gh = self.config(), Gh({1: long_log()})
        self.turn_on(config, gh)
        ai_alerts.update(config, [red("alpha", 1)], now=1100)
        ident = triage.run_once(config, gh, now=1200)[0]
        self.assertTrue(triage.vote(config, ident, False)["ok"])
        triage.change(lambda s: s.__setitem__("votes", [{"key": str(i), "useful": False} for i in range(10)]))
        self.assertEqual("not_useful", triage.view(config)["state"])
        triage.vote(config, "", True, reset=True)
        self.assertEqual("on", triage.view(config)["state"])

    def test_a_later_green_commit_proposes_a_lesson_that_waits_for_a_person(self):
        config, gh = self.config(), Gh({1: long_log()}, green="b" * 40)
        self.turn_on(config, gh)
        ai_alerts.update(config, [red("alpha", 1)], now=1100)
        ident = triage.run_once(config, gh, now=1200)[0]
        ai_alerts.update(config, [], now=1300)
        triage.run_once(config, gh, now=1400)
        proposals = triage.view(config)["proposals"]
        self.assertEqual([ident], [p["id"] for p in proposals])
        self.assertFalse(lessons.library_path().exists(), "nothing is written before the approval")
        self.assertTrue(triage.decide_lesson(config, ident, "approve")["ok"])
        self.assertTrue(lessons.library_path().exists())
        self.assertEqual([], triage.view(config)["proposals"])

    def test_the_command_asks_about_one_run_and_reuses_the_answer(self):
        config, gh = self.config(), Gh({7: long_log()})
        config["repos"] = ["alpha"]
        first = triage.explain_now(config, "alpha", 7, gh)
        second = triage.explain_now(config, "alpha", 7, gh)
        self.assertEqual((True, False, True), (first["ok"], first["cached"], second["cached"]))
        self.assertEqual(1, len(Fake.seen))
        self.assertEqual(403, triage.explain_now(config, "unwatched", 7, gh)[0])
        self.assertEqual(400, triage.explain_now(config, "a/b", 7, gh)[0])


class Retry(unittest.TestCase):
    def test_a_log_that_was_not_there_is_asked_again_a_few_times_only(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"MONITOR_AI_DIR": folder}):
            config = {"ai_alerts": {"enabled": True, "diagnose": {"enabled": True}}}
            with mock.patch.object(ai_alerts, "diagnose", return_value={"run": 1, "log_unavailable": True, "lines": []}) as read:
                for n in range(6):
                    ai_alerts.update(config, [red("alpha", 1)], now=100 + n, runner=object(), owner="JuanenRac")
            self.assertEqual(ai_alerts.DIAGNOSE_TRIES, read.call_count)


if __name__ == "__main__":
    unittest.main()
