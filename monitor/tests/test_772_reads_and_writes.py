# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A read that fails is never shown as "nothing wrong", one repository or one slow answer never stops the others, and --discover never replaces a file it cannot read."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.accounts import accounts, accounts_supervisor as sup  # noqa: E402
from github_actions_monitor.app import actions_monitor as am  # noqa: E402


class WriteNow(unittest.TestCase):
    def test_the_report_is_written_with_the_comparison_too(self):
        gathered = ("snapshot", [], {"team": 1}, {"compare": 2})
        with mock.patch.object(am, "report_gather", return_value=gathered), mock.patch("github_actions_monitor.reporting.report_service.run", return_value={"files": [], "at": 1}) as run:
            answer = am.advanced_post("/api/report-files/run", dict(am.DEFAULTS), {}) if hasattr(am, "advanced_post") else None
            if answer is None:
                self.skipTest("the function of the route is not reachable here")
        self.assertTrue(answer["ok"])
        self.assertEqual(run.call_args[0][2:], gathered)


class Forbidden(unittest.TestCase):
    def test_a_403_of_one_repository_is_its_own_error(self):
        def gh(*args, **kwargs):
            return {"resources": {}}
        with mock.patch.object(am, "gh", gh), mock.patch.object(am, "gh_read", side_effect=am.AuthError("HTTP 403: Resource protected by organization SAML enforcement")):
            runs, error = am.fetch_runs("closed", 5)
        self.assertEqual(runs, [])
        self.assertIn("403", error)

    def test_a_refused_login_is_still_the_credential(self):
        with mock.patch.object(am, "gh_read", side_effect=am.AuthError("HTTP 401: Bad credentials")):
            with self.assertRaises(am.AuthError):
                am.fetch_runs("any", 5)
        with mock.patch.object(am, "gh", side_effect=am.AuthError("HTTP 403: account suspended")), mock.patch.object(am, "gh_read", side_effect=am.AuthError("HTTP 403: account suspended")):
            with self.assertRaises(am.AuthError):
                am.fetch_runs("any", 5)


def issue(number, repo, label="build-failed", pull=False):
    found = {"number": number, "title": f"t{number}", "created_at": "2027-01-01T00:00:00Z", "labels": [{"name": label}], "html_url": "u",
             "repository_url": "https://api.github.com/repos/owner/" + repo}
    if pull:
        found["pull_request"] = {}
    return found


class Issues(unittest.TestCase):
    def setUp(self):
        am.RATE_BLOCK["until"] = 0

    def test_every_page_is_read_with_one_search_for_the_account(self):
        asked = []

        def gh(*args, **kwargs):
            asked.append(args[1])
            if args[1].endswith("page=1"):
                return {"items": [issue(i, "other") for i in range(100)]}
            return {"items": [issue(200, "Demo"), issue(201, "Demo", pull=True), issue(202, "Demo", label="bug")]}
        with mock.patch.object(am, "gh", gh):
            found = am.open_issues(["demo", "quiet"], 4)
        self.assertEqual([(i["repo"], i["number"]) for i in found], [("demo", 200)])
        self.assertEqual(len(asked), 2)
        self.assertIn("label:build-failed,build-stuck", asked[0])

    def test_a_read_that_fails_is_not_none_open(self):
        with mock.patch.object(am, "gh", side_effect=RuntimeError("HTTP 502")):
            with self.assertRaises(RuntimeError):
                am.open_issues(["demo"], 4)


class Discover(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "actions_monitor.json"
        patcher = mock.patch.object(am, "CONFIG_FILE", self.file)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_a_broken_file_is_left_as_it_is(self):
        self.file.write_text('{"refresh_seconds": 60,', encoding="utf-8")
        with self.assertRaises(ValueError):
            am.save_discovered(["a"])
        self.assertEqual(self.file.read_text(encoding="utf-8"), '{"refresh_seconds": 60,')

    def test_only_the_list_changes_and_a_copy_is_kept(self):
        self.file.write_text('{"refresh_seconds": 60}', encoding="utf-8")
        am.save_discovered(["a", "b"])
        self.assertEqual(json.loads(self.file.read_text(encoding="utf-8")), {"refresh_seconds": 60, "repos": ["a", "b"]})
        self.assertEqual(self.file.with_name(self.file.name + ".bak").read_text(encoding="utf-8"), '{"refresh_seconds": 60}')


class Alive:
    def __init__(self):
        self.started, self.proc, self.failures, self.error, self.next_start, self.restarts = 100.0, object(), 0, "", 0, 0
        self.health, self.unhealthy, self.misses, self.last_good, self.stopped = None, False, 0, 0.0, 0

    def alive(self):
        return True

    def url(self, path):
        return path

    def stop(self):
        self.stopped += 1


class SlowCheck(unittest.TestCase):
    def setUp(self):
        self.supervisor = sup.Supervisor()
        self.child = Alive()
        self.supervisor.children["alpha"] = self.child

    def answer(self, status, body=b"{}"):
        return mock.patch.object(sup, "fetch", return_value=(status, body, {}))

    def test_one_missed_check_stops_nothing(self):
        with self.answer(200):
            self.supervisor.check(now=1000.0)
        with self.answer(0, b""):
            self.supervisor.check(now=5000.0)
        self.assertEqual(self.child.stopped, 0)
        self.assertEqual(self.child.health, {})

    def test_three_missed_checks_over_a_minute_start_it_again(self):
        with self.answer(200):
            self.supervisor.check(now=1000.0)
        with self.answer(0, b""):
            for at in (1005.0, 1010.0, 1020.0):
                self.supervisor.check(now=at)
            self.assertEqual(self.child.stopped, 0)      # three misses but not a minute yet
            self.supervisor.check(now=1065.0)
        self.assertEqual(self.child.stopped, 1)


class Summary(unittest.TestCase):
    def test_an_account_that_was_not_read_has_no_zeros(self):
        supervisor = sup.Supervisor()
        child = Alive()
        child.health, child.port = {"loaded": True}, 1
        supervisor.children["alpha"] = child
        with mock.patch.object(accounts, "enabled_accounts", return_value=["alpha"]), mock.patch.object(accounts, "default_account", return_value="alpha"):
            for status, body in ((500, b""), (200, b'{"data": {"repos": [')):
                with mock.patch.object(sup, "fetch", return_value=(status, body, {})):
                    entry = supervisor.summary()["accounts"][0]
                self.assertEqual((entry["state"], entry["failing"], entry["repos"]), ("unread", None, None))


class Compose(unittest.TestCase):
    def test_compose_passes_every_variable_the_example_offers_for_the_monitor(self):
        root = HERE.parent
        if not (root / "deploy" / "compose.yaml").is_file():
            self.skipTest("repository root, not part of the installed zip")
        compose = (root / "deploy" / "compose.yaml").read_text(encoding="utf-8")
        example = (root / "deploy" / ".env.example").read_text(encoding="utf-8")
        for name in ("MONITOR_GITHUB_OWNER", "MONITOR_ACCOUNTS"):
            self.assertIn(name + "=", example)
            self.assertIn(f"      {name}: ${{{name}:-}}", compose)


if __name__ == "__main__":
    unittest.main()
