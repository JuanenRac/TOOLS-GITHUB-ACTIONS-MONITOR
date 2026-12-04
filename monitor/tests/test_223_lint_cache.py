# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The linter reads the workflows of a clone again only when a reference of its origin changed, and one scan runs at a time. Real git, in temporary folders."""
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
from github_actions_monitor.delivery import mainsource  # noqa: E402
from github_actions_monitor.sentinels import sentinel_local as sl  # noqa: E402

GIT = shutil.which("git")


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.autocrlf=false", *args], cwd=cwd, check=True, capture_output=True)


@unittest.skipUnless(GIT, "git is needed")
class KeptTexts(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="lintkept_")
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        root = Path(self.tmp)
        self.origin, self.clone = root / "origin.git", root / "clone"
        git(root, "init", "-q", "--bare", "-b", "main", str(self.origin))
        git(root, "clone", "-q", str(self.origin), str(self.clone))
        git(self.clone, "checkout", "-q", "-b", "main")
        (self.clone / ".github" / "workflows").mkdir(parents=True)
        self.write("ci.yml", "name: one\n")
        git(self.clone, "push", "-q", "origin", "main")
        mainsource._KEPT_TEXTS.clear()
        self.addCleanup(mainsource._KEPT_TEXTS.clear)

    def write(self, name, text):
        (self.clone / ".github" / "workflows" / name).write_text(text, encoding="utf-8", newline="")
        git(self.clone, "add", ".")
        git(self.clone, "commit", "-q", "-m", name)

    def read(self):
        with mock.patch.object(mainsource, "_git", wraps=mainsource._git) as spy:
            texts, note = mainsource.workflow_texts(self.clone)
        return texts, note, spy.call_count

    def test_an_unchanged_clone_costs_no_git_process(self):
        first, _note, calls = self.read()
        self.assertGreater(calls, 0)
        self.assertEqual(self.read(), (first, "", 0))

    def test_a_new_reference_of_origin_is_read_again(self):
        self.read()
        self.write("release.yml", "name: two\n")
        self.assertEqual(sorted(self.read()[0]), ["ci.yml"], "only committed here: origin did not move")
        git(self.clone, "push", "-q", "origin", "main")
        self.assertEqual(sorted(self.read()[0]), ["ci.yml", "release.yml"])

    def test_packed_references_are_followed_too(self):
        git(self.clone, "pack-refs", "--all")
        self.read()
        self.write("ci.yml", "name: changed\n")
        git(self.clone, "push", "-q", "origin", "main")
        self.assertEqual(self.read()[0]["ci.yml"], "name: changed\n")

    def test_a_clone_without_a_remote_is_never_kept(self):
        git(self.clone, "remote", "remove", "origin")
        self.read()
        self.assertGreater(self.read()[2], 0)
        self.assertEqual(mainsource._KEPT_TEXTS, {})

    def test_a_read_that_failed_is_tried_again(self):
        real = mainsource._git
        with mock.patch.object(mainsource, "_git", side_effect=lambda clone, *a: (False, "") if a[0] == "show" else real(clone, *a)):
            self.assertEqual(mainsource.workflow_texts(self.clone), ({}, ""))
        self.assertEqual(sorted(self.read()[0]), ["ci.yml"])


class OneScanAtATime(unittest.TestCase):
    def sentinel(self, value):
        fake = sl.Sentinel.__new__(sl.Sentinel)
        fake.config = {}
        fake.remote = mock.Mock(version=2)
        fake.sparse = {"version": 0}
        fake.lint_busy = threading.Lock()
        fake.lint_cache = {"at": 0.0, "value": value, "version": (1, 0)}
        return fake

    def test_while_a_scan_runs_the_previous_picture_is_answered(self):
        fake = self.sentinel({"by_repo": {}})
        with mock.patch.object(sl.lint_workflows, "settings", return_value={"enabled": True, "source": "auto", "refresh_seconds": 3600}), \
                mock.patch.object(sl.lint_workflows, "scan_clones") as scan:
            with fake.lint_busy:
                self.assertEqual(fake._lint(["a"]), {"by_repo": {}})
        scan.assert_not_called()

    def test_the_first_caller_of_nothing_waits_for_the_running_scan(self):
        fake = self.sentinel(None)
        got = []
        with mock.patch.object(sl.lint_workflows, "settings", return_value={"enabled": True, "source": "auto", "refresh_seconds": 3600}), \
                mock.patch.object(sl.lint_workflows, "scan_clones") as scan:
            fake.lint_busy.acquire()
            waiter = threading.Thread(target=lambda: got.append(fake._lint(["a"])), daemon=True)
            waiter.start()
            waiter.join(0.2)
            self.assertTrue(waiter.is_alive())
            fake.lint_cache = {"at": 1.0, "value": {"by_repo": {"a": []}}, "version": (2, 0)}
            fake.lint_busy.release()
            waiter.join(10)
        self.assertEqual(got, [{"by_repo": {"a": []}}])
        scan.assert_not_called()


if __name__ == "__main__":
    unittest.main()
