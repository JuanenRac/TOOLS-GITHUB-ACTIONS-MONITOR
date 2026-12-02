# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Regressions: a copy of one account is not a copy of the installation; the body of a message keeps its lines; a digest keeps its newest alerts; a gap in the exported log is counted once."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.integrations import channels, compliance_audit_export, dispatcher  # noqa: E402
from github_actions_monitor.ops import bundle, opsconf, schedule  # noqa: E402
from github_actions_monitor.storage import installation  # noqa: E402
from github_actions_monitor.storage.file_storage import FileStorage  # noqa: E402

NOW = 1780000000.0


class CopiesOfOneAccount(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.root = self.base / "data" / "accounts"
        files = FileStorage(self.root, "accounts")
        files.save_config("alpha", {"github_owner": "alpha"})
        for patch in (mock.patch.object(opsconf.paths, "folder", side_effect=lambda kind, base=None: self.base / kind),
                      mock.patch.object(bundle, "open_installation", side_effect=lambda *a, **k: installation.open_installation("file", self.root))):
            patch.start()
            self.addCleanup(patch.stop)
        self.config = {"ops": {"backup": {"keep": 1}}}

    def test_it_neither_pushes_out_the_complete_copy_nor_counts_as_one(self):
        full = schedule.run(self.config, now=NOW)
        self.assertTrue(full["ok"], full)
        one = schedule.run(self.config, now=NOW + 60, account="alpha")
        two = schedule.run(self.config, now=NOW + 120, account="alpha")
        self.assertTrue(one["ok"] and two["ok"])
        self.assertIn("-account-alpha", two["file"])
        rows = schedule.list_backups(self.config)
        self.assertEqual(sorted((row["name"], row.get("account")) for row in rows), sorted([(full["file"], None), (two["file"], "alpha")]))
        state = schedule.read_status()
        self.assertEqual((state["file"], state["last_ok_epoch"]), (full["file"], NOW), "the recorded copy is still the complete one")

    def test_a_copy_of_one_account_alone_does_not_open_the_purge(self):
        self.assertTrue(schedule.run(self.config, now=NOW, account="alpha")["ok"])
        self.assertIsNone(schedule.age_days(now=NOW + 60))


class Messages(unittest.TestCase):
    def test_the_body_keeps_its_lines_and_loses_other_control_characters(self):
        body = channels._body({"text": "[bad] a: one\r\n[warn] b:\x00 two", "url": "https://example.test/x"})
        self.assertEqual(body, "[bad] a: one\n[warn] b:  two\nhttps://example.test/x")

    def test_a_digest_keeps_the_newest_alerts_when_they_do_not_all_fit(self):
        items = [{"level": "bad", "repo": "r%02d" % n, "text": "x" * 280, "url": None} for n in range(30)]
        text = dispatcher.digest_message(items, "{n} alerts")["text"]
        self.assertLessEqual(len(text), 1500)
        self.assertIn("r29", text)
        self.assertNotIn("r00", text)
        self.assertLess(text.index("r28"), text.index("r29"), "still in order of time")


class AGapInTheExportedLog(unittest.TestCase):
    def test_it_is_counted_once_while_the_destination_is_down(self):
        rows = [{"hash": "h2", "at": "2026-01-01T00:00:00Z"}]

        def down(cfg, part):
            raise OSError("down")

        def pending(cursor, target=None):
            return (rows, False) if not cursor else (rows, True)      # the cursor "gone" has rotated away

        config = {"audit_export": {"enabled": True, "target": "file", "path": "x"}}
        with tempfile.TemporaryDirectory() as tmp:
            where = Path(tmp) / "state.json"
            where.write_text('{"cursor": "gone"}', encoding="utf-8")
            with mock.patch.object(compliance_audit_export, "pending", pending):
                for _pass in range(3):
                    state = compliance_audit_export.run(config, where=where, sender=down)
        self.assertEqual(state["lost"], 1)


if __name__ == "__main__":
    unittest.main()
