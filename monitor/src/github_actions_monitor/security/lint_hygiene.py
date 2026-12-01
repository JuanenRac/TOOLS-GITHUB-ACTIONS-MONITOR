#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter about the hygiene of a file: a green that can lie. Pure text, no I/O, no YAML parser; every rule is optional (off until `lint.rules.<rule>.enabled`). `scan` has
the same contract as `lint_attack.scan`; `lists` are the lists of the configuration some rules read. Each pass over the file is linear."""
import re

from github_actions_monitor.security.lint_attack import code, commands, jobs

RULES = ("false_green",)

EXIT_ZERO_RE = re.compile(r"(\|\|\s*(?:exit\s+0|:|/bin/true)|;\s*(?:true|exit\s+0))\s*[\"']?\s*\Z")
TOOL_FLAG_RE = re.compile(r"(?<=\s)(--exit-zero|--passWithNoTests|--pass-with-no-tests|--exit-code[= ]0)(?=[\s\"';&|)]|\Z)")
SOFT_INPUT_RE = re.compile(r"^\s*(fail[_-]ci[_-]if[_-]error|fail[_-]on[_-]error|fail[_-]on[_-]failure)\s*:\s*['\"]?false['\"]?\s*\Z|^\s*(soft[_-]fail)\s*:\s*['\"]?true['\"]?\s*\Z")
ALWAYS_RE = re.compile(r"^\s*if\s*:\s*['\"]?(?:\$\{\{\s*)?always\(\)(?:\s*\}\})?['\"]?\s*\Z")
READS_NEEDS_RE = re.compile(r"needs(?:\.[A-Za-z0-9_*-]{1,100}\.result|\s*\)|\.\*)|toJSON\(\s{0,8}needs\b", re.IGNORECASE)


def scan(lines, add, on, lists=None):
    if not on:
        return
    program = commands(lines)
    for index, raw in enumerate(lines):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        line, number = code(raw), index + 1
        soft = SOFT_INPUT_RE.match(line)
        if soft:
            add("false_green", number, soft.group(1) or soft.group(2), kind="input")
        kind, column = program.get(index, ("", 0))
        if kind != "run":
            continue
        text = line[column:].rstrip()
        found = EXIT_ZERO_RE.search(text)
        if found:
            add("false_green", number, " ".join(found.group(1).split()), kind="exit_zero")
        flag = TOOL_FLAG_RE.search(" " + text)
        if flag:
            add("false_green", number, flag.group(1), kind="tool_flag")
    for start, end, name in jobs(lines):
        _gate(lines, add, start, end, name)


def _gate(lines, add, start, end, name):
    """A last job that always runs after others and never asks how they ended."""
    body = [lines[i] for i in range(start + 1, end)]
    level = next((len(x) - len(x.lstrip()) for x in body if x.strip() and not x.lstrip().startswith("#")), 0)
    own = [(i, x) for i, x in enumerate(body) if len(x) - len(x.lstrip()) == level]
    if not any(re.match(r"\s*needs\s*:", x) for _i, x in own):
        return
    always = next((i for i, x in own if ALWAYS_RE.match(code(x))), None)
    if always is None or any(READS_NEEDS_RE.search(code(x)) for x in body):
        return
    if re.search(r"gate|all[-_]|[-_]ok\Z|success|required|status|result", name, re.IGNORECASE):
        add("false_green", start + 2 + always, name, kind="gate")
