# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A batched read that does not carry every check suite is not an answer, and the SQLite storage does not keep a connection per finished thread."""
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.data_pipeline import graphql_checks  # noqa: E402
from github_actions_monitor.storage import sqlite_storage  # noqa: E402


def answer(total):
    nodes = [{"conclusion": "SUCCESS", "status": "COMPLETED", "workflowRun": {"databaseId": n, "workflow": {"name": "w"}}} for n in range(30)]
    return {"data": {"r0": {"defaultBranchRef": {"name": "main", "target": {"oid": "a" * 40, "checkSuites": {"totalCount": total, "nodes": nodes}}}}}}


class CutRead(unittest.TestCase):
    def test_more_suites_than_the_answer_carries_goes_to_rest(self):
        self.assertIn("totalCount", graphql_checks.query("acme", ["r"]))
        self.assertIn("r", graphql_checks.parse(answer(30), ["r"]))
        self.assertEqual(graphql_checks.parse(answer(31), ["r"]), {})
        found, rest = graphql_checks.read_batches("acme", ["r"], 20, lambda text: answer(31))
        self.assertEqual((found, rest), ({}, ["r"]))


class Connections(unittest.TestCase):
    def test_sixty_finished_threads_do_not_leave_sixty_connections(self):
        tmp = Path(tempfile.mkdtemp(prefix="sql_"))
        self.addCleanup(shutil.rmtree, str(tmp), True)
        store = sqlite_storage.SqliteStorage(tmp / "s.sqlite3")
        self.addCleanup(store.close)
        for _ in range(60):
            worker = threading.Thread(target=store.schema_version)
            worker.start()
            worker.join()
        self.assertLessEqual(len(store._all), 2)


if __name__ == "__main__":
    unittest.main()
