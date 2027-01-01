#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Optional adapters of actionlint, zizmor and shellcheck, when they are on the PATH of this computer (nothing is downloaded or installed). Each one is a rule of the linter, off until switched on;
only `lint_workflows` on local files runs them. zizmor is run offline. The `${{ }}` of a script is replaced before shellcheck reads it, keeping lines and columns."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from github_actions_monitor.security import lint_attack, lint_model, private_io, redactor, safe_programs
from github_actions_monitor.security import lint_cap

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
        with tempfile.TemporaryDirectory(prefix="monitor-lint-", ignore_cleanup_errors=True) as empty:      # an empty folder: no configuration of the repository is found there
            done = subprocess.run(command, input=None if text is None else text.encode("utf-8"), capture_output=True, timeout=TIMEOUT_S, creationflags=NO_WINDOW, cwd=empty,
                                  env=safe_programs.child_environment())
        said = done.stdout.decode("utf-8", errors="replace").strip()
        if not said and done.returncode != 0:
            return None      # it failed and wrote nothing: that is not "no findings"
        return json.loads(said or "[]")
    except (OSError, ValueError, subprocess.SubprocessError, RecursionError):
        return None


def _read(tool, program, path):
    """[(line, message)] or None when the tool failed."""
    if tool == "actionlint":
        with tempfile.TemporaryDirectory(prefix="monitor-lint-", ignore_cleanup_errors=True) as own:
            config = os.path.join(own, "actionlint.yaml")
            private_io.write_private(config, "{}\n")      # ours, so the `.github/actionlint.yaml` of the repository cannot silence anything
            data = _run([program, "-config-file", config, "-format", "{{json .}}", os.path.abspath(path)])
        return None if data is None else [(int(i.get("line") or 1), "%s: %s" % (i.get("kind"), i.get("message"))) for i in data]
    if tool == "zizmor":
        data = _run([program, "--offline", "--no-config", "--no-progress", "--format", "json", os.path.abspath(path)])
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
        data = _run([program, "--norc", "-f", "json", "-s", "bash", "-"], script)
        if data is None:
            return None
        out += [(first + int(i.get("line") or 1) - 1, "SC%s: %s" % (i.get("code"), i.get("message"))) for i in data]
    return out


def _repositories(files):
    """The folders whose programs are never run: the repository (or the folder) of each file that is checked."""
    out = set()
    for file in files:
        here = Path(os.path.abspath(file)).parent
        out.add(next((f for f in (here, *here.parents) if (f / ".git").exists() or (f / ".github").is_dir()), here))
    return out


def scan(files, rules, which=None, cut=None):
    """(findings, [tools that are switched on but could not run]) for the workflow files (paths)."""
    findings, failed = [], []
    forbidden = _repositories(files)
    for tool in RULES:
        if not (rules.get(tool) or {}).get("enabled", False):
            continue
        program = safe_programs.find(tool, forbidden) if which is None else which(tool)
        if program and not safe_programs.allowed(program, forbidden):      # a program that came with what is being checked is never run
            program = None
        for path in files[MAX_FILES:]:
            lint_cap.mark(cut, path.name)
        for path in files[:MAX_FILES]:
            try:
                got = _read(tool, program, path) if program else None
            except (OSError, ValueError, TypeError, AttributeError):
                got = None
            if got is None:
                failed.append(tool)
                break
            if len(got) > MAX_FINDINGS:      # what is over the limit was not judged
                lint_cap.mark(cut, path.name)
            findings += [lint_model.finding(path.name, max(1, line), tool, rules[tool].get("severity", "warn"), redactor.redact(message)[:200]) for line, message in got[:MAX_FINDINGS]]
    return lint_model.seal(findings), failed
