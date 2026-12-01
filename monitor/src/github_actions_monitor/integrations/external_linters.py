#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Optional adapters of actionlint, zizmor and shellcheck, when they are on the PATH of this computer (nothing is downloaded or installed). Each one is a rule of the linter, off until switched on;
only `lint_workflows` on local files runs them. zizmor is run offline. The `${{ }}` of a script is replaced before shellcheck reads it, keeping lines and columns."""
import json
import re
import shutil
import subprocess

from github_actions_monitor.security import lint_attack, lint_model, redactor

RULES = ("actionlint", "zizmor", "shellcheck")
TIMEOUT_S, MAX_FILES, MAX_FINDINGS = 60, 40, 200
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
EXPR_RE = re.compile(r"\$\{\{.{0,500}?\}\}")


def preprocess(line):
    """A line of a script without GitHub expressions: each one becomes a word of the same length, so shellcheck keeps its columns."""
    return EXPR_RE.sub(lambda m: "_" * len(m.group(0)), line)


def scripts(text):
    """[(first line, script)] of the shell `run:` blocks of a workflow, each one ready for shellcheck."""
    lines = text.replace("\r\n", "\n").split("\n")
    out, last = [], -2
    for index, (kind, column) in sorted(lint_attack.commands(lines).items()):
        if kind != "run":
            continue
        line = preprocess(lines[index][column:])
        if index == last + 1:
            out[-1][1].append(line)
        else:
            out.append((index + 1, [line]))
        last = index
    return [(first, "\n".join(body) + "\n") for first, body in out]


def _run(command, text=None):
    """The JSON a tool prints, or None when it could not run or said something else."""
    try:
        done = subprocess.run(command, input=None if text is None else text.encode("utf-8"), capture_output=True, timeout=TIMEOUT_S, creationflags=NO_WINDOW)
        return json.loads(done.stdout.decode("utf-8", errors="replace") or "[]")
    except (OSError, ValueError, subprocess.SubprocessError, RecursionError):
        return None


def _read(tool, program, path):
    """[(line, message)] or None when the tool failed."""
    if tool == "actionlint":
        data = _run([program, "-format", "{{json .}}", str(path)])
        return None if data is None else [(int(i.get("line") or 1), "%s: %s" % (i.get("kind"), i.get("message"))) for i in data]
    if tool == "zizmor":
        data = _run([program, "--offline", "--no-progress", "--format", "json", str(path)])
        if data is None:
            return None
        out = []
        for item in data:
            places = item.get("locations") or [{}]
            point = (((places[0].get("concrete") or {}).get("location") or {}).get("start_point") or {})
            out.append((int(point.get("row", 0)) + 1, "%s: %s" % (item.get("ident"), item.get("desc"))))
        return out
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        text = handle.read(1048576)
    out = []
    for first, script in scripts(text)[:MAX_FILES]:
        data = _run([program, "-f", "json", "-s", "bash", "-"], script)
        if data is None:
            return None
        out += [(first + int(i.get("line") or 1) - 1, "SC%s: %s" % (i.get("code"), i.get("message"))) for i in data]
    return out


def scan(files, rules, which=shutil.which):
    """(findings, [tools that are switched on but could not run]) for the workflow files (paths)."""
    findings, failed = [], []
    for tool in RULES:
        if not (rules.get(tool) or {}).get("enabled", False):
            continue
        program = which(tool)
        for path in files[:MAX_FILES]:
            try:
                got = _read(tool, program, path) if program else None
            except (OSError, ValueError, TypeError, AttributeError):
                got = None
            if got is None:
                failed.append(tool)
                break
            findings += [lint_model.finding(path.name, max(1, line), tool, rules[tool].get("severity", "warn"), redactor.redact(message)[:200]) for line, message in got[:MAX_FINDINGS]]
    return lint_model.seal(findings), failed
