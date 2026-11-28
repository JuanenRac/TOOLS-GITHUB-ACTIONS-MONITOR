# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The version of a local zip only names a version, and an answer that drips is cut as a whole."""
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import _testenv  # noqa: F401

import monitor_updater as updater
from github_actions_monitor.integrations.external_ci import extci_fetch


class LocalZip(unittest.TestCase):
    def test_a_version_with_a_path_is_not_a_zip_of_the_monitor(self):
        with tempfile.TemporaryDirectory() as folder:
            for text in ("2.1.0/../../x", "C:/elsewhere", "..", "2.2.1"):
                path = Path(folder) / "monitor.zip"
                with zipfile.ZipFile(path, "w") as zf:
                    zf.writestr("monitor/src/github_actions_monitor/tool_version.py", f'TOOL_VERSION = "{text}"\n')
                if text == "2.2.1":
                    self.assertEqual(updater.LocalZipSource(path).releases()[0]["version"], text)
                else:
                    with self.assertRaises(updater.UpdaterError):
                        updater.LocalZipSource(path).releases()


class Dripping(unittest.TestCase):
    def test_the_whole_answer_has_a_limit(self):
        reader = extci_fetch.Reader.__new__(extci_fetch.Reader)
        reader.cfg = {"timeout_s": 5, "max_bytes": 100}
        clock = iter(range(0, 1000, 4))

        class Answer:
            def read(self, size):
                return b"x"
        with mock.patch.object(extci_fetch.time, "monotonic", lambda: next(clock)):
            with self.assertRaises(extci_fetch.Failed):
                reader._read_all(Answer(), 101)


if __name__ == "__main__":
    unittest.main()
