#!/bin/bash -eu
# Builds the fuzz target of the reader of workflow files (monitor/tools/fuzz_lint_atheris.py, which calls fuzz_lint.fuzz_one) and its seed corpus: the workflows of the corpus of the linter tests
# and one example of each rule (monitor/tests/fixtures/lint_corpus.json and lint_rule_examples.json).
cd $SRC/monitor/monitor
export PYTHONPATH="$PWD/src:$PWD/tools:${PYTHONPATH:-}"
compile_python_fuzzer tools/fuzz_lint_atheris.py

seeds=$(mktemp -d)
python3 - "$seeds" <<'PY'
import json
import sys
from pathlib import Path

out = Path(sys.argv[1])
number = 0
for name in ("lint_corpus.json", "lint_rule_examples.json"):
    path = Path("tests/fixtures") / name
    if not path.is_file():
        continue
    for key, entry in json.loads(path.read_text(encoding="utf-8")).items():
        text = entry.get("text") if isinstance(entry, dict) else None
        if isinstance(text, str) and text:
            number += 1
            (out / f"seed_{number:04d}.yml").write_text(text, encoding="utf-8")
print("seeds:", number)
PY
(cd "$seeds" && zip -q "$OUT/fuzz_lint_atheris_seed_corpus.zip" ./*.yml)
