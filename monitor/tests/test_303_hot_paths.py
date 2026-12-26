# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The page asks several times a second for the same lessons, alerts and picture of the sentinel: the work is done once, and nothing that changed is answered from memory."""
import _testenv  # noqa: F401
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from github_actions_monitor import i18n
from github_actions_monitor.app import actions_monitor as am
from github_actions_monitor.integrations import lessons
from github_actions_monitor.security import redactor

#: built at run time: no file of the tree holds something that looks like a token
SAMPLE = "ghp_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6"


def counted(owner, name):
    return mock.patch.object(owner, name, wraps=getattr(owner, name))


class TheCleaner(unittest.TestCase):
    def setUp(self):
        redactor._DONE.clear()

    def test_the_same_text_is_cleaned_once_and_stays_clean(self):
        with counted(redactor, "_clean") as work:
            first = redactor.redact("push with " + SAMPLE)
            done = work.call_count
            second = redactor.redact("push with " + SAMPLE)
        self.assertEqual(first, second)
        self.assertNotIn(SAMPLE, second)
        self.assertEqual(done, work.call_count)

    def test_a_changed_text_is_cleaned_again_and_the_limit_is_of_the_call(self):
        self.assertEqual("run the tests", redactor.redact("run the tests"))
        self.assertEqual("run the tools", redactor.redact("run the tools"))
        self.assertEqual("run", redactor.redact("run the tests", 3))
        self.assertEqual("run the tests", redactor.redact("run the tests"))

    def test_the_text_as_it_was_is_not_kept(self):
        redactor.redact("push with " + SAMPLE)
        self.assertNotIn(SAMPLE, repr(redactor._DONE))

    def test_another_home_folder_is_another_answer(self):
        text = "open /srv/people/one/notes"
        with mock.patch.object(Path, "home", return_value=Path("/srv/people/two")):
            self.assertIn("/srv/people/one", redactor.redact(text).replace("\\", "/"))
        with mock.patch.object(Path, "home", return_value=Path("/srv/people/one")):
            self.assertNotIn("/srv/people/one", redactor.redact(text).replace("\\", "/"))

    def test_a_long_text_is_not_kept_and_the_memory_is_bounded(self):
        redactor.redact("word " * 1000)
        self.assertEqual({}, redactor._DONE)
        with mock.patch.object(redactor, "_DONE_ENTRIES", 3):
            for number in range(10):
                redactor.redact(f"line {number}")
            self.assertLessEqual(len(redactor._DONE), 3)


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def same_stamp(self, path, text):
        """Writes `text` and gives the file the times it had: only its content says that it changed."""
        before = os.stat(path)
        path.write_text(text, encoding="utf-8")
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))

    def test_an_edited_lesson_is_read_at_once(self):
        path = self.folder / "lessons.json"

        def document(todo):
            return json.dumps({"lessons": [{"id": "L-1", "category": "test", "what": "w", "do": todo}]})

        path.write_text(document("run one"), encoding="utf-8")
        self.assertEqual("run one", lessons.load_library(path)["test"]["do"])
        self.same_stamp(path, document("run two"))
        self.assertEqual("run two", lessons.load_library(path)["test"]["do"])
        self.same_stamp(path, document(SAMPLE))
        self.assertNotIn(SAMPLE, lessons.load_library(path)["test"]["do"])

    def test_the_built_in_lessons_follow_the_language(self):
        path = self.folder / "none.json"
        english = lessons.load_library(path)["test"]["what"]
        with i18n.use_language("es"):
            spanish = lessons.load_library(path)["test"]["what"]
        self.assertNotEqual(english, spanish)
        self.assertEqual(english, lessons.load_library(path)["test"]["what"])

    def test_only_the_new_lines_of_the_book_are_cleaned(self):
        path = self.folder / "failures.jsonl"

        def line(repo, cause="c"):
            return json.dumps({"ts": 1000, "repo": repo, "root_cause": cause}) + "\n"

        path.write_text(line("one") + "damaged\n" + line("two"), encoding="utf-8")
        self.assertEqual(["one", "two"], [e["repo"] for e in lessons.read_book(path)])
        with counted(lessons, "valid_entry") as work:
            lessons.read_book(path)[0]["repo"] = "changed by the caller"
            self.assertEqual(["one", "two"], [e["repo"] for e in lessons.read_book(path)])
            self.assertEqual(0, work.call_count)
            with open(path, "a", encoding="utf-8") as handle:
                handle.write(line("three"))
            self.assertEqual(["one", "two", "three"], [e["repo"] for e in lessons.read_book(path)])
            self.assertEqual(1, work.call_count)
        self.same_stamp(path, line("one", "d") + line("one", "d"))
        self.assertEqual(["d", "d"], [e["root_cause"] for e in lessons.read_book(path)])

    def test_the_library_is_read_once_for_all_the_open_alerts(self):
        rows = [{"repo": f"demo-{number}", "workflow": "ci", "conclusion": "failure", "cause": "pytest failed"} for number in range(20)]
        with mock.patch.object(lessons.ai_alerts, "alerts", return_value=rows), counted(lessons, "load_library") as work:
            found = lessons.open_categories({})
        self.assertEqual(20, len(found["test"]))
        self.assertEqual(1, work.call_count)


class OnePicture(unittest.TestCase):
    class Sentinel:
        asked = 0

        def snapshot(self):
            self.asked += 1
            return {"a2": {"red": []}}

    def test_one_picture_for_each_refresh(self):
        sentinel = self.Sentinel()
        for turn in (1, 2):
            with am.one_picture():
                with am.one_picture():
                    am.sentinel_picture(sentinel)
                am.sentinel_picture(sentinel)
            self.assertEqual(turn, sentinel.asked)
        am.sentinel_picture(sentinel)
        am.sentinel_picture(sentinel)
        self.assertEqual(4, sentinel.asked)


if __name__ == "__main__":
    unittest.main()
