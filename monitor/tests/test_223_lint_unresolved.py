# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rule of the workflow linter that says why a red run could not find an action: from the log, and, when GitHub may be asked, whether the repository moved or is gone."""
import datetime
import sys
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
import _timing  # noqa: E402
from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_online, lint_runlog  # noqa: E402

STAMP = "2026-01-05T10:00:00.1234567Z "
LOG = (STAMP + "Error: Unable to resolve action `a/b@v9`, unable to find version `v9`\n"
       + STAMP + "Error: Unable to resolve action `c/d@v1`, repository not found\n"
       + STAMP + "Error: Can't find 'action.yml', 'action.yaml' or 'Dockerfile' under '/home/runner/work/_actions/e/f/v2'. Did you forget to run actions/checkout before running your local action?\n"
       + STAMP + "Failed to download action 'https://api.github.com/repos/g/h/tarball/v3'. Error: Response status code does not indicate success: 404 (Not Found).\n"
       + STAMP + "Failed to download action 'https://api.github.com/repos/i/j/tarball/v4'. Error: Response status code does not indicate success: 403 (Forbidden).\n"
       + STAMP + "Error: Unable to resolve action `a/b@v9`, unable to find version `v9`\n")


def rules_on():
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        rules[name]["enabled"] = name == "unresolved_action"
    return rules


def reader(asked):
    def read(endpoint):
        asked.append(endpoint)
        if endpoint == "repos/c/d":
            return {"full_name": "c2/d2", "id": 1}
        if endpoint == "repos/e/f":
            return {"full_name": "e/f", "id": 2}
        raise RuntimeError("HTTP 404: Not Found")
    return read


class Unresolved(unittest.TestCase):
    def test_the_log_alone_says_what_it_says_and_asks_nothing(self):
        found = lint_runlog.lint_log(LOG, "red.txt", rules_on())
        self.assertEqual([(f["line"], f["detail"], f["kind"]) for f in found], [
            (1, "a/b@v9", "ref_not_found"), (2, "c/d@v1", "repository_not_found"), (3, "e/f@v2", "no_action_file"), (4, "g/h@v3", "download_failed"), (5, "i/j@v4", "download_blocked")])
        self.assertTrue(all(f["rule"] == "unresolved_action" and f["file"] == "red.txt" for f in found))

    def test_with_the_reader_of_github_it_tells_moved_from_gone(self):
        asked = []
        rules = rules_on()
        rules["_online"] = lint_online.Online(reader(asked), 40, 14, datetime.date(2026, 1, 10))
        found = lint_runlog.lint_log(LOG, "red.txt", rules)
        self.assertEqual([(f["detail"], f["kind"]) for f in found], [
            ("a/b@v9", "ref_not_found"), ("c/d@v1 c2/d2", "moved"), ("e/f@v2", "no_action_file"), ("g/h@v3", "repository_gone"), ("i/j@v4", "repository_gone")])
        self.assertNotIn("repos/a/b", asked)      # a reference that is not there needs no question
        self.assertEqual(len(asked), len(set(asked)))      # each question once

    def test_the_limit_of_calls_is_kept_and_what_was_not_asked_stays_as_the_log_says(self):
        rules = rules_on()
        online = lint_online.Online(reader([]), 1, 14, datetime.date(2026, 1, 10))
        rules["_online"] = online
        found = lint_runlog.lint_log(LOG, "red.txt", rules)
        self.assertLessEqual(online.calls, 1)
        self.assertGreater(online.unread, 0)
        self.assertEqual({f["kind"] for f in found} & {"repository_not_found", "download_failed", "download_blocked", "no_action_file", "moved", "repository_gone"} != set(), True)

    def test_off_by_default_and_a_strange_reference_is_never_asked(self):
        self.assertFalse(lw.settings(None)["rules"]["unresolved_action"]["enabled"])
        self.assertEqual(lint_runlog.lint_log(LOG, "red.txt", lw.settings(None)["rules"]), [])
        text = STAMP + "Error: Unable to resolve action `../x@v1`, repository not found\n" + STAMP + "Error: Unable to resolve action `a/b`, repository not found\n"
        self.assertEqual(lint_runlog.lint_log(text, "red.txt", rules_on()), [])

    def test_a_hostile_log_does_not_hold_the_reader(self):
        text = LOG * 500 + ("Unable to resolve action `" + "a" * 100000 + "\n") * 2000
        start = time.perf_counter()
        found = lint_runlog.lint_log(text, "red.txt", rules_on())
        self.assertLess(time.perf_counter() - start, _timing.limit(10))
        self.assertEqual(len(found), 5)


if __name__ == "__main__":
    unittest.main()
