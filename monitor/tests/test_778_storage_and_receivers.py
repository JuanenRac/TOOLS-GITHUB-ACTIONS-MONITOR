# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Nothing is lost on the way out or between storage backends: the mirror of artifacts, the receivers of events, the database backend, the migration, the names a kiosk shows and the
settings that are written in the file only."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.app import configcheck  # noqa: E402
from github_actions_monitor.integrations import event_export, mirror, siem  # noqa: E402
from github_actions_monitor.storage import installation, migrate, state_io  # noqa: E402
from github_actions_monitor.storage.file_storage import FileStorage  # noqa: E402
from github_actions_monitor.surfaces import kiosk  # noqa: E402
from github_actions_monitor.util import paths  # noqa: E402


class TempFolder(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)


class Mirror(TempFolder):
    def test_what_did_not_fit_in_a_cycle_is_copied_in_the_next_one(self):
        config = {"mirror": {"enabled": True, "folder": str(self.folder), "max_per_cycle": 1}}
        runs = [{"id": 5, "repo": "demo", "status": "completed"}]
        listed = {"artifacts": [{"id": 1, "name": "a", "size_in_bytes": 3}, {"id": 2, "name": "b", "size_in_bytes": 3}]}

        def download(_endpoint, destination):
            Path(destination).write_bytes(b"zip")

        first = mirror.cycle(config, runs, "owner", lambda _e: listed, download)
        second = mirror.cycle(config, runs, "owner", lambda _e: listed, download)
        third = mirror.cycle(config, runs, "owner", lambda _e: listed, download)
        self.assertEqual((first["copied"], second["copied"], third["copied"]), (1, 1, 0))

    def test_a_download_that_failed_is_tried_again(self):
        config = {"mirror": {"enabled": True, "folder": str(self.folder)}}
        runs = [{"id": 5, "repo": "demo", "status": "completed"}]
        listed = {"artifacts": [{"id": 1, "name": "a", "size_in_bytes": 3}]}

        def broken(_endpoint, _destination):
            raise OSError("offline")

        mirror.cycle(config, runs, "owner", lambda _e: listed, broken)
        again = mirror.cycle(config, runs, "owner", lambda _e: listed, lambda _e, d: Path(d).write_bytes(b"zip"))
        self.assertEqual(again["copied"], 1)


def sinks(*kinds):
    return {"siem": {"sinks": [{"type": kind, "enabled": True, "url": f"https://{kind}.example.org"} for kind in kinds]}}


class Receivers(unittest.TestCase):
    def setUp(self):
        siem.QUEUE.clear()
        siem.TAKEN.clear()
        self.addCleanup(siem.QUEUE.clear)
        self.addCleanup(siem.TAKEN.clear)
        self.status = dict(siem.STATUS)
        self.addCleanup(lambda: siem.STATUS.update(self.status))
        siem.STATUS.update(sent=0, failed=0, dropped=0, last_error="")

    def test_a_receiver_that_took_the_rows_is_not_sent_them_again_for_another_that_is_down(self):
        config, calls = sinks("http", "loki"), []

        def post(request, _private):
            calls.append(request.full_url)
            if urlsplit(request.full_url).hostname == "loki.example.org":
                raise OSError("down")
            return b""

        siem.enqueue(config, [{"kind": "red_new", "repo": "demo"}])
        siem.flush(config, post=post)
        siem.flush(config, post=post)
        hosts = [urlsplit(url).hostname for url in calls]
        self.assertEqual(hosts.count("http.example.org"), 1)
        self.assertEqual(hosts.count("loki.example.org"), 2)
        self.assertEqual(len(siem.QUEUE), 1)

    def test_two_flushes_at_once_send_each_row_once(self):
        config, calls, gate = sinks("http"), [], threading.Event()

        def post(request, _private):
            calls.append(request.data)
            gate.wait(0.3)
            return b""

        siem.enqueue(config, [{"kind": "red_new", "repo": "demo"}])
        threads = [threading.Thread(target=siem.flush, args=(config,), kwargs={"post": post}) for _ in range(2)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(len(calls), 1)

    def test_a_row_refused_inside_a_200_answer_stays_and_is_counted(self):
        config = sinks("elasticsearch")
        answer = json.dumps({"errors": True, "items": [{"index": {"status": 201}}, {"index": {"status": 400, "error": {"type": "x"}}}]}).encode()
        siem.enqueue(config, [{"kind": "red_new", "repo": "one"}, {"kind": "red_new", "repo": "two"}])
        siem.flush(config, post=lambda _r, _p: answer)
        self.assertEqual([row["repo"] for row in siem.QUEUE], ["two"])
        self.assertEqual((siem.STATUS["sent"], siem.STATUS["failed"]), (1, 1))


class DatabaseBackend(TempFolder):
    def test_a_module_loaded_later_writes_to_the_database_too(self):
        code = ("import sys\n"
                "from github_actions_monitor.storage import runtime, state_io\n"
                "runtime.bind({'storage': {'backend': 'sqlite'}}, None, base_dir=sys.argv[1])\n"
                "print(len(state_io._BOUND['routes']), len(state_io.ROUTES))\n")
        done = subprocess.run([sys.executable, "-B", "-c", code, str(self.folder)], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(HERE / "src")), timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        held, wanted = done.stdout.split()
        self.assertEqual(held, wanted)

    def test_the_events_are_read_from_where_they_are_kept(self):
        from github_actions_monitor.data_pipeline import events
        from github_actions_monitor.storage.sqlite_storage import SqliteStorage
        storage = SqliteStorage(self.folder / "state.sqlite3")
        self.addCleanup(storage.close)
        with mock.patch.object(events, "EVENTS_FILE", self.folder / "events.jsonl"):
            state_io.bind(storage, "default")
            self.addCleanup(state_io.unbind)
            storage.append_events("default", [{"at": "2026-06-01T00:00:00Z", "kind": "red_new"}])
            rows = event_export.read_events(events.EVENTS_FILE)
        self.assertEqual([row["kind"] for row in rows], ["red_new"])


class Migration(TempFolder):
    def setUp(self):
        super().setUp()
        self.root = self.folder / "accounts"
        self.files = FileStorage(self.root, "accounts")
        self.files.save_config("alpha", {"github_owner": "alpha"})
        self.files.save_doc("alpha", "alert_mutes", {"active": [], "history": []})
        self.files.put_record("users", "ana", {"role": "admin"})
        self.source = installation.open_installation("file", self.root)
        self.target = installation.open_installation("sqlite", self.root)
        self.addCleanup(self.source.close)
        self.addCleanup(self.target.close)
        first = migrate.migrate(self.source, self.target, apply=True)
        self.assertTrue(first["verified"], first)

    def test_what_was_changed_in_the_target_is_not_overwritten(self):
        self.target.account_storage("alpha").save_doc("alpha", "alert_mutes", {"active": [{"key": "kept"}], "history": []})
        self.assertEqual([row["status"] for row in migrate.plan(self.source, self.target)], ["target_newer"])
        again = migrate.migrate(self.source, self.target, apply=True)
        self.assertEqual(again["refused"], ["alpha"])
        self.assertEqual(self.target.account_storage("alpha").load_doc("alpha", "alert_mutes")["active"], [{"key": "kept"}])

    def test_a_damaged_source_is_never_copied_over_the_good_target(self):
        damaged = [path for path in self.root.rglob("alert_mutes.json")]
        self.assertTrue(damaged)
        damaged[0].write_text("{broken", encoding="utf-8")
        again = migrate.migrate(self.source, self.target, apply=True, force=True)
        self.assertTrue(again["problems"])
        self.assertEqual(again["copied"], 0)
        self.assertEqual(self.target.account_storage("alpha").load_doc("alpha", "alert_mutes"), {"active": [], "history": []})

    def test_a_record_changed_in_the_target_stays_without_force(self):
        self.target.global_storage().put_record("users", "ana", {"role": "disabled"})
        again = migrate.migrate(self.source, self.target, apply=True)
        self.assertFalse(again["verified"])
        self.assertTrue(any(item.startswith("records users") for item in again["refused"]), again)
        self.assertEqual(self.target.get_record("users", "ana"), {"role": "disabled"})



class Kiosk(unittest.TestCase):
    def setUp(self):
        from github_actions_monitor.app import screens
        self.names = screens.Names(["me/secret-radio"], {"me/secret-radio": {"private": True}}, "public", key="k")
        self.alias = self.names.name("me/secret-radio")

    def test_a_name_next_to_other_writing_or_after_a_line_break_is_hidden_too(self):
        picture = {"parte": [{"text": "first line\nsecret-radio is red"}, {"text": "仓库secret-radio失败"}, {"text": '"secret-radio" quoted'}]}
        out = kiosk.redact(picture, self.names)
        self.assertNotIn("secret-radio", out)
        self.assertIn(self.alias, out)
        json.loads(out)

    def test_a_frame_of_a_stream_hides_the_name_inside_its_data(self):
        frame = "event: note\ndata: " + json.dumps({"text": "line\nsecret-radio", "note": "库secret-radio"}) + "\n\n"
        out = kiosk.Hider(self.names).frame(frame)
        self.assertNotIn("secret-radio", out)


class Settings(unittest.TestCase):
    def test_the_database_files_are_known_files_of_the_installation(self):
        for name in ("storage.sqlite3", "storage.sqlite3-wal", "storage.sqlite3-shm", "storage.sqlite3-journal"):
            self.assertEqual(paths.kind_of(name), "data", name)

    def test_the_storage_block_is_not_an_unknown_setting(self):
        found = configcheck.check({"storage": {"backend": "sqlite", "path": ""}})
        self.assertEqual([row for row in found if str(row.get("path", "")).startswith("storage")], [])


if __name__ == "__main__":
    unittest.main()
