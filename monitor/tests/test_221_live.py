# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The files for an AI keep the language of the monitor, and nothing read yet is not shown as zero of zero."""
import unittest
from unittest import mock

import _testenv  # noqa: F401

from github_actions_monitor import i18n
from github_actions_monitor.app import actions_monitor as am
from github_actions_monitor.sentinels import sentinel_panels


class Language(unittest.TestCase):
    def test_a_viewer_of_another_language_does_not_change_the_files(self):
        seen = []
        with mock.patch.object(am, "_feed_alerts", lambda *a: seen.append(i18n.language())):
            with i18n.use_language("es"):
                am.feed_alerts({}, {})
        self.assertEqual(seen, [i18n.process_language()])


class NothingRead(unittest.TestCase):
    def test_zero_of_zero_is_loading(self):
        rows, summary = sentinel_panels._a2({}, "me", lambda key, **values: key)
        self.assertEqual((rows, summary), ([], "ui.loading"))


if __name__ == "__main__":
    unittest.main()
