# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Regression tests of small corrections: what the help promises, the lint rules and the live view."""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402

LANGUAGES = ("en", "es", "de", "fr", "it", "ja", "pt", "zh")


class AssistantHelp(unittest.TestCase):
    def test_the_help_about_proposals_says_who_can_approve_them(self):
        folder = HERE / "src" / "github_actions_monitor" / "families" / "assistant" / "i18n"
        for language in LANGUAGES:
            text = json.loads((folder / f"{language}.json").read_text(encoding="utf-8"))["cfg.h.ai.assistant.can_propose"]
            for name in ("ai.actions.second_person", "other_user", "same_user_again"):
                self.assertIn(name, text, language)


class LiveView(unittest.TestCase):
    def test_only_the_status_of_an_answer_is_taken_for_a_refusal(self):
        from github_actions_monitor.families.follow import follow_engine as engine
        self.assertEqual(engine._refusal("gh: Not Found (HTTP 404)", {}).reason, "missing")
        self.assertEqual(engine._refusal("gh: Bad credentials (HTTP 401)", {}).reason, "auth")
        self.assertEqual(engine._refusal("HTTP/2.0 429 Too Many Requests", {}).reason, "rate_limited")
        self.assertEqual(engine._refusal("dial tcp: connection reset reading repos/o/r/actions/runs/4045678901/jobs", {}).reason, "failed")
        self.assertEqual(engine._refusal("error on run 1429 of repos/o/r/actions/runs/1401", {}).reason, "failed")

    def test_a_job_named_only_with_an_expression_is_not_listed_twice(self):
        from github_actions_monitor.families.follow import follow_engine as engine
        from github_actions_monitor.families.follow import follow_graph
        text = "jobs:\n  build:\n    name: ${{ matrix.name }}\n  deploy:\n    needs: build\n    name: Deploy\n"
        graph = follow_graph.job_graph(text)
        self.assertEqual(follow_graph.label(graph, "build"), "build")
        follower = engine.Follower(object(), threads=False)
        entry = {"graph": graph, "jobs": [{"id": 1, "name": "linux-x64", "status": "in_progress", "conclusion": "", "steps": []}],
                 "info": {"status": "in_progress"}, "read_at": 0, "error": None}
        rows = follower._run_view(("o/r", 7), entry)["jobs"]
        self.assertEqual([row["name"] for row in rows], ["linux-x64", "Deploy"])
        self.assertEqual(rows[1]["needs"], ["build"])


class RepeatedFailures(unittest.TestCase):
    def test_failures_far_apart_do_not_add_up_to_an_alert(self):
        from github_actions_monitor.app import degraded
        degraded.reset()
        error = ValueError("x")
        start = 1_800_000_000
        with mock.patch.object(degraded.time, "time", return_value=start):
            degraded.note("review.test", error)
            degraded.note("review.test", error)
        with mock.patch.object(degraded.time, "time", return_value=start + 2 * degraded.REPEAT_WINDOW):
            degraded.note("review.test", error)
            degraded.note("review.test", error)
            self.assertEqual(degraded.repeated(3, now=start + 2 * degraded.REPEAT_WINDOW), [])
            degraded.note("review.test", error)
            self.assertEqual([row["count"] for row in degraded.repeated(3, now=start + 2 * degraded.REPEAT_WINDOW)], [3])
        degraded.reset()


if __name__ == "__main__":
    unittest.main()
