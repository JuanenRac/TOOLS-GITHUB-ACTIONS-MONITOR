#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The entry point of the coverage-guided fuzzer (ClusterFuzzLite, atheris) of the reader of workflow files. The property is the one of `fuzz_lint.fuzz_one`: whatever the bytes are, the reader returns findings
in the shape of `lint_model` inside its limits, never raises and never takes long. `.clusterfuzzlite/build.sh` packs this file; `.github/workflows/cflite.yml` runs it.

  py -3 tools/fuzz_lint_atheris.py -atheris_runs=1000      (on this computer, when atheris is installed)

Without atheris the module can still be imported, so that its tests do not need it."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

try:
    import atheris
except ImportError:      # the tests of this repository run without it
    atheris = None

if atheris is not None:
    with atheris.instrument_imports():
        import fuzz_lint
else:
    import fuzz_lint


def test_one_input(data):
    fuzz_lint.fuzz_one(data)


def main():
    if atheris is None:
        sys.exit("atheris is not installed: use tools/fuzz_lint.py for a fixed-seed run")
    atheris.Setup(sys.argv, test_one_input)
    atheris.Fuzz()


if __name__ == "__main__":
    main()
