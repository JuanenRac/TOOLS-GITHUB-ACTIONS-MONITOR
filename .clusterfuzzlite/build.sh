#!/bin/bash -eu
# Builds the fuzz target of the reader of workflow files (monitor/tools/fuzz_lint_atheris.py, which calls fuzz_lint.fuzz_one) and its seed corpus: the workflows of the corpus of the linter tests
# and one example of each rule (monitor/tests/fixtures/lint_corpus.json and lint_rule_examples.json).
cd $SRC/monitor/monitor
export PYTHONPATH="$PWD/src:$PWD/tools:${PYTHONPATH:-}"
compile_python_fuzzer tools/fuzz_lint_atheris.py

seeds=$(mktemp -d)
python3 tools/fuzz_lint_atheris.py --write-seeds "$seeds"
(cd "$seeds" && zip -q "$OUT/fuzz_lint_atheris_seed_corpus.zip" ./*.yml)
