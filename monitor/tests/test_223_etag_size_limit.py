# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The size limit of the file of the conditional reads (`cache.etag.max_mb`): the oldest entries go first, what the limit costs is counted, 0 means no limit, a bad value falls back to the default."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))

import _testenv  # noqa: F401,E402
from github_actions_monitor.app import actions_monitor as am  # noqa: E402
from github_actions_monitor.app import settings_api  # noqa: E402
from github_actions_monitor.data_pipeline import etagcache  # noqa: E402

KEY = "00000000|"


def cache(folder, max_mb=1, **extra):
    return etagcache.EtagCache(path=Path(folder) / "etag.json", max_mb=max_mb, **extra)


def fill(c, count, size=20_000, start=1000):
    for number in range(count):
        c.entries[f"{KEY}repos/o/r/{number}"] = {"etag": f'"e{number}"', "at": start + number, "data": {"blob": "x" * size}}
    c.dirty = True


class Limit(unittest.TestCase):
    def test_the_default_is_forty_megabytes_and_the_setting_exists(self):
        self.assertEqual(am.DEFAULTS["cache"]["etag"]["max_mb"], 40)
        self.assertEqual(settings_api.META["cache.etag.max_mb"]["unit"], "MB")
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(etagcache.EtagCache(path=Path(folder) / "e.json").max_bytes, 40 * 1024 * 1024)

    def test_the_oldest_entries_are_dropped_first_and_the_file_fits(self):
        with tempfile.TemporaryDirectory() as folder:
            c = cache(folder, max_mb=1)
            fill(c, 100)      # about 2 MB
            self.assertTrue(c.save(force=True))
            size = (Path(folder) / "etag.json").stat().st_size
            self.assertLessEqual(size, 1024 * 1024)
            kept = sorted(int(k.rsplit("/", 1)[1]) for k in json.loads((Path(folder) / "etag.json").read_text(encoding="utf-8"))["entries"])
            self.assertEqual(kept, list(range(100 - len(kept), 100)))      # the newest ones are the ones that stay
            self.assertEqual(c.trimmed, 100 - len(kept))
            self.assertGreater(c.trimmed, 0)
            self.assertEqual(c.stats()["trimmed"], c.trimmed)
            self.assertEqual(c.stats()["max_mb"], 1)
            self.assertEqual(c.stats()["file_bytes"], size)

    def test_zero_means_no_limit(self):
        with tempfile.TemporaryDirectory() as folder:
            c = cache(folder, max_mb=0)
            fill(c, 100)
            c.save(force=True)
            self.assertEqual((c.trimmed, len(c.entries)), (0, 100))

    def test_a_file_under_the_limit_is_left_alone(self):
        with tempfile.TemporaryDirectory() as folder:
            c = cache(folder, max_mb=40)
            fill(c, 5)
            c.save(force=True)
            self.assertEqual((c.trimmed, len(c.entries)), (0, 5))

    def test_the_last_entry_is_never_dropped_even_if_it_alone_is_bigger(self):
        with tempfile.TemporaryDirectory() as folder:
            c = cache(folder, max_mb=1)
            fill(c, 1, size=1_500_000)
            c.save(force=True)
            self.assertEqual(len(c.entries), 1)


class Cost(unittest.TestCase):
    def test_a_read_that_a_dropped_entry_would_have_answered_with_304_is_counted_once(self):
        with tempfile.TemporaryDirectory() as folder:
            c = cache(folder, max_mb=1)
            fill(c, 100)
            c.save(force=True)
            dropped = next(k for k in c.evicted)
            endpoint = dropped.split("|", 1)[1]
            body = '{"a": 1}'
            reply = f'HTTP/2 200 OK\netag: "new"\n\n{body}'

            def run(args):
                return 0, reply, ""

            c.fetch(endpoint, run)
            self.assertEqual(c.cap_misses, 1)
            c.fetch(endpoint, run)      # now it is in the cache again: a 304 would be possible, nothing to count
            self.assertEqual(c.cap_misses, 1)
            c.fetch("repos/never/seen", run)
            self.assertEqual(c.cap_misses, 1)
            self.assertEqual(c.stats()["cap_misses"], 1)

    def test_the_memory_of_dropped_keys_is_bounded(self):
        with tempfile.TemporaryDirectory() as folder:
            c = cache(folder, max_mb=1)
            for round_ in range(4):
                c.entries.clear()
                fill(c, 600, size=10_000, start=round_ * 10_000)
                c.dirty = True
                c.save(force=True)
            self.assertLessEqual(len(c.evicted), etagcache.EVICTED_MAX)


class FromTheConfiguration(unittest.TestCase):
    def test_the_text_of_the_setting_is_in_the_eight_languages(self):
        from github_actions_monitor import i18n
        for lang in i18n.LANGS:
            for prefix in ("cfg.f.", "cfg.h."):
                self.assertNotEqual(i18n.tl(lang, prefix + "cache.etag.max_mb"), prefix + "cache.etag.max_mb", (lang, prefix))


if __name__ == "__main__":
    unittest.main()
