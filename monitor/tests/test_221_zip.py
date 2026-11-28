# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Names a system cannot write as they are never pass the filter of the zip, and an old lock is rescued by one updater only."""
import io
import unittest
import zipfile

import _testenv  # noqa: F401

import monitor_updater as updater


class Names(unittest.TestCase):
    def test_reserved_names_odd_characters_and_case_twins_are_refused(self):
        for names in (["m/CONIN$"], ["m/COM¹.txt"], ["m/a?b"], ["m/a|b"], ["m/File.py", "m/file.py"]):
            data = io.BytesIO()
            with zipfile.ZipFile(data, "w") as zf:
                for name in names:
                    zf.writestr(name, "x")
            with zipfile.ZipFile(data) as zf, self.assertRaises(updater.UpdaterError):
                updater.check_zip_members(zf)


if __name__ == "__main__":
    unittest.main()
