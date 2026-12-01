# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Property tests of the reader of workflow files with a fixed seed: size, depth, odd bytes, anchors that point at each other."""
import random
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))
sys.path.insert(0, str(HERE / "tests"))
sys.path.insert(0, str(HERE / "tools"))

import _testenv  # noqa: F401,E402
import fuzz_lint  # noqa: E402


class Fuzz(unittest.TestCase):
    def test_fixed_seed(self):
        for seed in (1, 1234, 20261201):
            self.assertEqual(fuzz_lint.run(seed, 60), 60)

    def test_same_seed_same_inputs(self):
        a, b = random.Random(7), random.Random(7)
        self.assertEqual([fuzz_lint.mutate(a, fuzz_lint.SEED_TEXTS[0]) for _ in range(20)], [fuzz_lint.mutate(b, fuzz_lint.SEED_TEXTS[0]) for _ in range(20)])

    def test_extremes(self):
        for data in (b"", b"\x00" * 5000, b"\xff\xfe" * 3000, ("a: &a *a\n" * 3000).encode(), (("  " * 2000 + "k:\n") * 50).encode(), ("x" * 200000).encode(), ("- " * 20000).encode(),
                     ("${{ " * 5000).encode(), (" uses: " + "a/" * 2000 + "b@v1\n").encode(), b"on: [" + b"push, " * 20000 + b"]\n"):
            fuzz_lint.fuzz_one(data)

    def test_a_broken_property_is_reported_with_its_seed(self):
        original = fuzz_lint.fuzz_one
        fuzz_lint.fuzz_one = lambda data: (_ for _ in ()).throw(ValueError("boom"))
        try:
            with self.assertRaises(AssertionError) as caught:
                fuzz_lint.run(5, 3)
        finally:
            fuzz_lint.fuzz_one = original
        self.assertIn("seed 5 round 0", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
