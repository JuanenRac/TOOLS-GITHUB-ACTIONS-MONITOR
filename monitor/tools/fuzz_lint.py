#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Fuzzing of the reader of workflow files (the textual reader of the linter: `lint_text`, `bounded` and the events of `on:`).

  py -3 tools/fuzz_lint.py [--seed N] [--rounds N]     a fixed-seed run on this computer (the same numbers give the same inputs)
  `fuzz_one(data: bytes)`                              the entry point of a coverage-guided fuzzer (ClusterFuzzLite, atheris)

The property: whatever the bytes are, the reader returns findings in the shape of `lint_model` inside its limits, never raises and never takes long. Nothing is read from the network or the disk."""
import argparse
import random
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE / "src"))

from github_actions_monitor.cli import lint_workflows as lw  # noqa: E402
from github_actions_monitor.security import lint_context, lint_registry  # noqa: E402

SEED_TEXTS = (
    "on: [push, pull_request_target]\njobs:\n  a:\n    runs-on: x\n    needs: [b]\n    steps:\n      - &s\n        uses: a/b@v1\n      - run: echo ${{ github.event.issue.title }}\n  b:\n    steps:\n      - *s\n",
    "on:\n  schedule:\n    - cron: '*/5 * * * *'\npermissions: write-all\nenv:\n  password: hunter2hunter2KEYabc123XYZ9\n",
    "name: x\non: workflow_dispatch\njobs:\n  t:\n    uses: o/r/.github/workflows/w.yml@main\n    secrets: inherit\n",
)
TOKENS = ("${{", "}}", "\n", "  ", "- ", "uses: ", "run: |", "&a", "*a", "<<: ", "@", "#", "\t", "\r\n", "\ufeff", "\u202e", "\x00", ": ", "[", "]", "{", "}", "'", '"', "needs: ", "on:")
TIME_LIMIT = 5.0
FIELDS = ("file", "line", "end_line", "col", "end_col", "rule", "category", "severity", "confidence", "detail", "kind", "observed", "expected", "snippet", "fingerprint")
RULES_ON = None


def check(findings, text):
    """The shape every finding must keep, whatever the file said."""
    lines = lw.bounded(text)
    for f in findings:
        for key in FIELDS:
            assert key in f, key
        assert f["rule"] in lint_registry.RULES and f["severity"] in lint_registry.SEVERITIES, f
        assert 1 <= f["line"] <= max(1, len(lines)) and f["line"] <= f["end_line"], f
        assert f["col"] >= 1 and (f["end_col"] >= f["col"] or f["line"] != f["end_line"]), f
        assert f["fingerprint"].startswith("1:") and len(f["fingerprint"]) == 34, f


def everything_on():
    rules = lw.settings(None)["rules"]
    for name in lw.RULES:
        if name != "archived_action":
            rules[name]["enabled"] = True
    return rules


def fuzz_one(data):
    """One input of a fuzzer. Raises when the property fails."""
    global RULES_ON
    RULES_ON = RULES_ON or everything_on()
    text = bytes(data[:lw.MAX_TEXT]).decode("utf-8", "replace")
    started = time.monotonic()
    found = lw.lint_text(text, "fuzz.yml", RULES_ON)
    assert time.monotonic() - started < TIME_LIMIT, "too slow"
    check(found, text)
    lint_context.classes(lint_context.events(lw.bounded(text)))


def mutate(rng, text):
    kind = rng.randrange(7)
    at = rng.randrange(len(text) + 1)
    if kind == 0:
        return text[:at] + rng.choice(TOKENS) + text[at:]
    if kind == 1:
        return text[:at] + text[at + rng.randrange(1, 40):]
    if kind == 2:
        return text * rng.randrange(2, 30)
    if kind == 3:
        return text.replace("\n", "\n" + " " * rng.randrange(1, 80))
    if kind == 4:
        return "".join(rng.choice(TOKENS) for _ in range(rng.randrange(1, 400)))
    if kind == 5:
        return text + ("x" * rng.randrange(1, 6000))
    return "\n".join(("  " * i) + "k" + str(i) + ":" for i in range(rng.randrange(1, 400)))      # depth


def run(seed=1234, rounds=300):
    """The inputs of a fixed seed, in order. Returns the number of inputs; raises on the first failure with the seed and the round."""
    rng = random.Random(seed)
    pool = list(SEED_TEXTS)
    for number in range(rounds):
        text = mutate(rng, rng.choice(pool))
        try:
            fuzz_one(text.encode("utf-8", "surrogatepass"))
        except Exception as error:      # noqa: BLE001 - the report says where to start again
            raise AssertionError(f"seed {seed} round {number}: {type(error).__name__}: {error}") from error
        if len(pool) < 40 and rng.random() < 0.2:
            pool.append(text[:3000])
    return rounds


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=1234)
    ap.add_argument("--rounds", type=int, default=300)
    args = ap.parse_args()
    print("inputs:", run(args.seed, min(args.rounds, 100000)))
