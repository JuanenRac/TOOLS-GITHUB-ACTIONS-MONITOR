# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What is left of the review of the 2.2.3 branch: the automatic re-run does not hold the lock of the state while it talks to GitHub, the log of a step needs a maintainer, the line patterns of the
linter and of the schedule reader stay fast on a hostile line, the cache of artifacts never deletes outside its folder, a release key can end (expiry, revocation) in the standalone updater and the unit
of systemd is closed to what the service does not need. Invented names, no real calls."""
import importlib.util
import tempfile
import threading
import time
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import sys

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.app import surface  # noqa: E402
from github_actions_monitor.cli import lint_workflows  # noqa: E402
from github_actions_monitor.families import follow  # noqa: E402
from github_actions_monitor.families.actions import actions_engine as engine  # noqa: E402
from github_actions_monitor.integrations import ghactions, mirror  # noqa: E402
from github_actions_monitor.security import keyring, lint_attack  # noqa: E402

NOW = 1_800_000_000.0


def load_updater():
    spec = importlib.util.spec_from_file_location("monitor_updater_rest", HERE / "tools" / "monitor_updater.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AutoRerunLock(unittest.TestCase):
    def test_the_lock_is_free_while_the_calls_to_github_are_made(self):
        seen = []

        def other_thread_can_take_the_lock():
            got = []

            def take():
                got.append(engine.LOCK.acquire(timeout=2))
                if got[0]:
                    engine.LOCK.release()
            thread = threading.Thread(target=take)
            thread.start()
            thread.join(5)
            return bool(got and got[0])

        def run_gh(args, timeout=0):
            seen.append(other_thread_can_take_the_lock())
            return (0, '{"status": "completed", "conclusion": "timed_out"}', "")
        config = {"teamwork": {"enabled": True, "auto_rerun": True},
                  "github_actions": {"enabled": True, "allowed": ["rerun_failed"], "writer_lock": False, "preflight": False, "require_reason": True}}
        runs = [{"repo": "app", "id": 21, "name": "CI", "path": "ci.yml", "branch": "main", "status": "completed", "conclusion": "timed_out", "started": "2027-01-15T07:00:00Z",
                 "attempt": 1, "fork": False, "event": "push", "url": "", "actor": "a"}]
        with mock.patch.object(engine, "state_file", return_value=Path(tempfile.mkdtemp()) / "s.json"), mock.patch.object(ghactions, "log"):
            self.assertEqual(engine.auto_rerun(config, "me", runs, run_gh, NOW), [21])
            done = engine.load()["rerun"]
        self.assertTrue(seen and all(seen), "the monitor held the lock of the state during the call")
        self.assertEqual(done["21"]["status"], "done")


class FollowLog(unittest.TestCase):
    def test_the_log_of_a_step_asks_for_a_maintainer(self):
        routes = {route.path: route for route in follow.FAMILY.routes}
        self.assertEqual(routes["/api/follow/log"].role, "maintainer")
        self.assertEqual(routes["/api/follow"].role, "")


class FastPatterns(unittest.TestCase):
    HOSTILE = " " * 40000 + "x"

    def timed(self, call):
        start = time.perf_counter()
        call()
        return time.perf_counter() - start

    def test_a_long_line_of_blanks_does_not_stall_the_readers(self):
        for pattern in (lint_workflows.USES_RE, lint_attack.USES_RE):
            self.assertLess(self.timed(lambda p=pattern: p.match(self.HOSTILE)), 1.0)
        self.assertLess(self.timed(lambda: surface.CRON.findall("on:\n  schedule:\n" + self.HOSTILE)), 1.0)
        self.assertLess(self.timed(lambda: lint_workflows.lint_text("jobs:\n  a:\n    steps:\n" + self.HOSTILE + "\n" * 3)), 3.0)

    def test_the_patterns_still_read_what_they_read(self):
        for text in ("- uses: actions/checkout@v4", "  uses: 'actions/checkout@v4'", "      -   uses: a/b@c"):
            self.assertTrue(lint_workflows.USES_RE.match(text), text)
        self.assertEqual(lint_workflows.USES_RE.match("- uses: a/b@c # note").group(1), "a/b@c")
        self.assertEqual(surface.CRON.findall("on:\n  schedule:\n    - cron: '0 3 * * 1'\n    -   cron: \"5 4 * * *\" # night\n"), ["0 3 * * 1", "5 4 * * *"])
        found = lint_workflows.lint_text("jobs:\n  a:\n    steps:\n      - run: echo ${{ github.event.issue.title }}\n")
        self.assertTrue(any(f["rule"] == "injection" for f in found), found)


class MirrorPrune(unittest.TestCase):
    def test_a_path_that_leaves_the_folder_is_forgotten_and_never_deleted(self):
        root = Path(tempfile.mkdtemp())
        folder = root / "mirror"
        folder.mkdir()
        outside = root / "precious.zip"
        outside.write_bytes(b"keep")
        inside = folder / "app" / "1" / "a.zip"
        inside.parent.mkdir(parents=True)
        inside.write_bytes(b"old")
        index = {"app/1/1": {"path": "../precious.zip", "bytes": 4, "at": 1}, "app/1/2": {"path": "app/1/a.zip", "bytes": 3, "at": 1}, "app/1/3": {"bytes": 1, "at": 1}}
        removed = mirror.prune(folder, index, {"keep_days": 1, "max_mb": 10}, now=NOW)
        self.assertEqual(removed, 3)
        self.assertTrue(outside.is_file())
        self.assertFalse(inside.exists())
        self.assertEqual(index, {})


class ReleaseKeyEnds(unittest.TestCase):
    def setUp(self):
        self.mu = load_updater()
        self.key = self.mu.RELEASE_KEYS[0]

    def test_by_default_nothing_ends(self):
        self.assertEqual(self.mu.RELEASE_KEY_LIMITS, {})
        self.assertEqual(self.mu.release_keys(), self.mu.RELEASE_KEYS)
        for key in keyring.builtin_keys():
            self.assertEqual((key["expires"], key["revoked"]), ("", False))

    def test_an_expired_or_revoked_key_no_longer_counts(self):
        with mock.patch.dict(self.mu.RELEASE_KEY_LIMITS, {self.key: {"expires": "2030-01-01"}}):
            self.assertEqual(self.mu.release_keys(date(2030, 1, 1)), (self.key,))
            self.assertEqual(self.mu.release_keys(date(2030, 1, 2)), ())
        with mock.patch.dict(self.mu.RELEASE_KEY_LIMITS, {self.key: {"revoked": True}}):
            self.assertEqual(self.mu.release_keys(date(2020, 1, 1)), ())


@unittest.skipUnless((HERE.parent / ".github" / "workflows").is_dir(), "needs the repository root (deploy/), not part of the installed zip")
class Unit(unittest.TestCase):
    def test_the_unit_of_systemd_closes_what_the_service_does_not_need(self):
        text = (HERE.parent / "deploy" / "github-actions-monitor.service").read_text(encoding="utf-8")
        for needle in ("RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX AF_NETLINK", "SystemCallFilter=@system-service", "SystemCallFilter=~@privileged @resources", "ProtectProc=invisible",
                       "ProtectClock=true", "ProtectKernelLogs=true", "RestrictRealtime=true", "UMask=0077", "NoNewPrivileges=true"):
            self.assertIn(needle, text)

    def test_the_compose_file_says_to_pin_the_image_of_a_server(self):
        text = (HERE.parent / "deploy" / "compose.yaml").read_text(encoding="utf-8")
        self.assertIn("pin a version and its digest", text)


if __name__ == "__main__":
    unittest.main()
