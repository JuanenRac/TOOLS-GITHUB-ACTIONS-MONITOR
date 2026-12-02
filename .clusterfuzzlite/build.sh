#!/bin/bash -eu
# Builds the fuzz target of the reader of workflow files (monitor/tools/fuzz_lint.py: fuzz_one).
cd $SRC/monitor/monitor
compile_python_fuzzer tools/fuzz_lint.py
