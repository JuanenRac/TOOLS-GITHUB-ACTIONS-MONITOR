# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The way back after an update that did not end well: a process that died half way, files changed since the copy, and a flat installation of an old version."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
import monitor_updater as mu  # noqa: E402
from test_66_updater_engine import Base, config_from_defaults, make_install, tree_hash  # noqa: E402


def dead_pid():
    done = subprocess.Popen([sys.executable, "-c", "pass"])
    done.wait()
    return done.pid


class Interrupted(Base):
    def install(self):
        return make_install(self.tmp / "i", "2.0.1", config_from_defaults("2.0.1"))

    def killed_during(self, up, step):
        """Runs `apply`, stops it at `step` with no automatic return, and leaves the journal as a killed process does: still saying that it is applying."""
        def fail(*args, **kwargs):
            raise RuntimeError("stopped")
        with mock.patch.object(up, step, fail), mock.patch.object(up, "restore", lambda *a, **k: None), mock.patch.object(up, "_history"):
            up.apply("2.0.8", {})
        journal = next(up.backups.glob("*_to_*")) / "journal.json"
        data = json.loads(journal.read_text(encoding="utf-8"))
        data["status"] = "applying"
        journal.write_text(json.dumps(data), encoding="utf-8")

    def test_the_way_back_undoes_an_update_whose_process_died(self):
        root = self.install()
        before = tree_hash(root)
        up = self.updater(root)
        self.killed_during(up, "_retire")
        self.assertNotEqual(mu.read_tool_version(root), "2.0.1")
        self.assertIsNotNone(up.pending())
        report = up.go_back()
        self.assertTrue(report["ok"], report)
        self.assertEqual(mu.read_tool_version(root), "2.0.1")
        self.assertEqual(tree_hash(root), before)
        self.assertIsNone(up.pending())
        self.assertNotIn("pending", [c["code"] for c in up.plan("2.0.8", {})["checks"]])

    def test_a_process_that_died_before_the_copy_ended_left_nothing_to_undo(self):
        root = self.install()
        before = tree_hash(root)
        up = self.updater(root)
        self.killed_during(up, "_snapshot")
        report = up.go_back()
        self.assertTrue(report["ok"], report)
        self.assertTrue(report["abandoned"])
        self.assertEqual(tree_hash(root), before)
        self.assertIsNone(up.pending())

    def test_the_lock_of_a_process_that_no_longer_exists_does_not_block(self):
        up = self.updater(self.install())
        up.backups.mkdir(parents=True)
        lock = up.backups / ".lock"
        lock.write_text(json.dumps(dict(mu.lock_owner(), pid=dead_pid())), encoding="utf-8")
        self.assertIsNone(up.lock_state())
        up._take_lock(lock)
        self.assertEqual(json.loads(lock.read_text(encoding="utf-8"))["pid"], os.getpid())

    def test_a_running_process_or_another_computer_keeps_its_lock(self):
        up = self.updater(self.install())
        up.backups.mkdir(parents=True)
        lock = up.backups / ".lock"
        for owner in (mu.lock_owner(), dict(mu.lock_owner(), host="another-computer", pid=dead_pid())):
            lock.write_text(json.dumps(owner), encoding="utf-8")
            self.assertIsNotNone(up.lock_state())
            with self.assertRaises(mu.UpdaterError):
                up._take_lock(lock)


class LeftBehind(Base):
    def test_what_changed_since_the_copy_is_kept_when_going_back(self):
        root = make_install(self.tmp / "i", "2.0.1", config_from_defaults("2.0.1"))
        up = self.updater(root)
        self.assertTrue(up.apply("2.0.8", {})["ok"])
        config = root / "config" / "actions_monitor.json"
        changed = json.loads(config.read_text(encoding="utf-8"))
        changed["refresh_seconds"] = 123
        config.write_text(json.dumps(changed), encoding="utf-8")
        report = up.go_back()
        self.assertTrue(report["ok"], report)
        self.assertIn("config/actions_monitor.json", report["left_behind"])
        kept = Path(report["backup"]) / "left_behind" / "config" / "actions_monitor.json"
        self.assertEqual(json.loads(kept.read_text(encoding="utf-8"))["refresh_seconds"], 123)


class FlatLayout(Base):
    def test_a_failed_update_of_a_flat_installation_brings_the_program_back(self):
        root = self.tmp / "i"
        root.mkdir()
        (root / "tool_version.py").write_text('TOOL_VERSION = "1.7.9"\n', encoding="utf-8")
        (root / "actions_monitor.py").write_text("print('flat')\n", encoding="utf-8")
        (root / "locales").mkdir()
        (root / "locales" / "es.json").write_text("{}", encoding="utf-8")
        (root / "actions_monitor.json").write_text("{}", encoding="utf-8")
        before = tree_hash(root)
        layout = ('import pathlib, shutil, sys\nroot = pathlib.Path(sys.argv[1])\nold = root / "layout_backup_x" / "old_code"\nold.mkdir(parents=True)\n'
                  'for name in ("actions_monitor.py", "tool_version.py", "locales"):\n    shutil.move(str(root / name), str(old / name))\n')
        source_zip = self.zip_of("2.0.8", extra={"tools/migrate_layout.py": layout.encode()})
        up = self.updater(root)
        up.source.zips["2.0.8"] = source_zip

        def fails(*args, **kwargs):
            raise RuntimeError("the check after the layout fails")
        with mock.patch.object(up, "_verify", fails):
            report = up.apply("2.0.8", {})
        self.assertTrue(report["rolled_back"], report)
        self.assertEqual(mu.read_tool_version(root), "1.7.9")
        after = {k: v for k, v in tree_hash(root).items() if not k.startswith("layout_backup_")}
        self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
