# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What the AI is sent and asked: file and test names survive the cleaner, opaque strings do not; the advisor gives the monitor's own advice to the model; a single busy day is not urgent."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from github_actions_monitor.families.advisor import advisor_engine as engine      # noqa: E402
from github_actions_monitor.families.advisor.tasks import usage      # noqa: E402
from github_actions_monitor.security import redactor      # noqa: E402
from github_actions_monitor.sentinels import ai_form, sentinel_ai      # noqa: E402


class Names(unittest.TestCase):
    def test_paths_and_test_names_reach_the_model(self):
        for text in ("LOW src/mcu_stm32g474/boot/boot_update_core_impl.h: 98.6%",
                     "test_every_route_of_the_contract_has_a_client_call_or_a_reason ... FAILED",
                     "tests/test_common_copy.py::test_the_vendored_copy_is_the_same_as_the_source"):
            self.assertEqual(text, sentinel_ai.sanitize_text(text, 500, keep="head"))

    def test_opaque_strings_are_still_hidden(self):
        for text in ("wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "q7Rk2_Zp9Xv4-LmT8aQe3nB6yHj1cW5dF0gS2kU7iO9pA4sD", "dGhpcyBpcyBhIGxvbmcgb3BhcXVlIHN0cmluZyB3aXRob3V0IHNlcGFyYXRvcnM"):
            self.assertNotIn(text, sentinel_ai.sanitize_text("value " + text, 500, keep="head"))

    def test_a_version_of_four_parts_is_not_an_address(self):
        self.assertEqual("version_name 0.3.7.0 built", redactor.redact("version_name 0.3.7.0 built"))
        self.assertEqual("listening on [ip]", redactor.redact("listening on 192.168.1.20"))
        self.assertEqual("bound to [ip]", redactor.redact("bound to 0.0.0.0"))


class Advice(unittest.TestCase):
    def test_the_question_carries_what_the_page_already_says(self):
        item = {"id": "a6:label", "panel": "a6", "kind": "label", "task": "hygiene", "count": 1, "repos": ["one"], "findings": [{"repo": "one", "text": "the label is missing", "url": ""}], "facts": []}
        self.assertIn("gh label create", engine.question(item))
        self.assertFalse(engine.call_config({"ai": {"provider": "none"}})["skill"])

    def test_a_single_busy_day_is_not_urgent_and_a_loop_is(self):
        rows = [{"repo": "release", "min24": 200, "min7d": 210, "runs24": 12}, {"repo": "loop", "min24": 600, "min7d": 620, "runs24": 200}]
        levels = {f["repo"]: f["level"] for f in usage.findings({"snapshot": {"a7": {"rows": rows}}}) if f["kind"] == "spike"}
        self.assertEqual({"release": "warn", "loop": "bad"}, levels)

    def test_the_form_asks_for_the_root_cause(self):
        self.assertIn("root cause", ai_form.task("English"))


if __name__ == "__main__":
    unittest.main()
