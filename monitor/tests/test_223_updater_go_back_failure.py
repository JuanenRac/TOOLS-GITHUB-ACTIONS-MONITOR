# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Going back by hand with a copy that is incomplete (a file of it is missing, cut short or cannot be read): every source is checked BEFORE anything is moved, the answer is ROLLBACK_FAILED with the
reason (never an exception that leaves the work half done), the history says so, the installation is exactly what it was and the monitor that was stopped for the return starts again."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))
sys.path.insert(0, str(HERE / "tools"))

import _testenv  # noqa: F401,E402
import monitor_updater as mu  # noqa: E402
from test_66_updater_engine import Base, config_from_defaults, make_install, tree_hash  # noqa: E402


class GoBackWithABrokenCopy(Base):
    def setUp(self):
        super().setUp()
        self.root = make_install(self.tmp / "i", "2.0.1", config_from_defaults("2.0.1"))
        self.up = self.updater(self.root)
        self.assertTrue(self.up.apply("2.0.8", {})["ok"])
        self.copy = self.up.backups / self.up.previous()["backup"]
        self.files = sorted(p for p in (self.copy / "files" / "product").rglob("*") if p.is_file())
        self.assertTrue(self.files, "the copy holds the files of the old version")

    def history(self):
        return [entry.get("result") for entry in self.up.history()]

    def test_a_missing_file_of_the_copy_stops_the_return_before_anything_is_moved(self):
        self.files[-1].unlink()
        before = tree_hash(self.root)
        report = self.up.go_back(confirm=lambda entry: True)      # it used to raise in the middle of the restore, with the new files already moved aside
        self.assertFalse(report["ok"])
        self.assertEqual(report["code"], mu.ROLLBACK_FAILED)
        self.assertEqual(report["reason"], "back_failed")
        self.assertIn(self.files[-1].relative_to(self.copy / "files").as_posix().split("/", 1)[1], report["error"].replace("\\", "/"))
        self.assertEqual(tree_hash(self.root), before, "the installation is untouched")
        self.assertEqual(mu.read_tool_version(self.root), "2.0.8")
        self.assertFalse((self.copy / "rolled_back").exists(), "nothing was moved aside")
        self.assertEqual(self.history()[-1], "rollback_failed")
        self.assertFalse((self.up.backups / ".lock").exists(), "the lock is released")
        self.assertIn(report["error"], mu.render_result(report))

    def test_a_copy_that_was_cut_short_is_found_too(self):
        victim = self.files[0]
        victim.write_bytes(victim.read_bytes()[:-1] + b"")
        before = tree_hash(self.root)
        report = self.up.go_back(confirm=lambda entry: True)
        self.assertEqual(report["code"], mu.ROLLBACK_FAILED)
        self.assertEqual(tree_hash(self.root), before)

    def test_a_file_that_cannot_be_read_while_staging_leaves_the_installation_and_no_stray_files(self):
        before = tree_hash(self.root)
        real = mu.shutil.copyfile
        count = {"n": 0}

        def fail_on_the_third(src, dst, *args, **kwargs):
            count["n"] += 1
            if count["n"] == 3:
                raise OSError("disk full")
            return real(src, dst, *args, **kwargs)
        with mock.patch.object(mu.shutil, "copyfile", fail_on_the_third):
            report = self.up.go_back(confirm=lambda entry: True)
        self.assertEqual(report["code"], mu.ROLLBACK_FAILED)
        self.assertIn("disk full", report["error"])
        self.assertEqual(tree_hash(self.root), before)
        self.assertEqual([p for p in self.root.rglob("*.upd*") if p.is_file()], [], "no half-written file stays next to the real ones")

    def test_the_monitor_that_was_stopped_for_the_return_starts_again_in_the_installed_version(self):
        self.files[0].unlink()
        started = []
        with mock.patch.object(self.up, "handover_wait"), mock.patch.object(self.up, "_start", lambda plan, to, journal, holder, opts: started.append((to, opts.get("systemd_unit")))):
            report = self.up.go_back(confirm=lambda entry: True, handover=True)
        self.assertEqual(report["code"], mu.ROLLBACK_FAILED)
        self.assertEqual(started, [("2.0.8", None)])

    def test_a_good_copy_still_goes_back_and_leaves_no_stray_file(self):
        report = self.up.go_back(confirm=lambda entry: True)
        self.assertTrue(report["ok"], report)
        self.assertEqual(mu.read_tool_version(self.root), "2.0.1")
        self.assertEqual([p for p in self.root.rglob("*.upd*") if p.is_file()], [])
        self.assertEqual(self.history()[-1], "manual_rollback")

    def test_the_new_texts_exist_in_the_eight_languages(self):
        for key in ("r.copy_incomplete", "r.copy_incomplete_why", "r.back_failed"):
            for lang in mu.LANGS:
                text = mu.tr(key, lang, count=1, first="x", why="y", error="e", backup="b")
                self.assertTrue(text and "{" not in text, (key, lang))
        json.dumps(mu.tr("r.back_failed", "pt", error="e", backup="b"))


if __name__ == "__main__":
    unittest.main()
