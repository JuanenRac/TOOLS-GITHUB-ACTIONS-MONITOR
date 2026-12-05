#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What one run did (files read, what was skipped and why, calls made to GitHub) and which workflow files a change touches (`git diff`, local, no network)."""
import re
import subprocess

from github_actions_monitor.security import safe_programs

_REF = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._/~^-]{0,199}\Z")      # never starts with "-": a ref is never read as an option
PREFIX = ".github/workflows/"


def changed_workflows(root, ref):
    """The names of the workflow files that differ between the merge base with `ref` and the working tree. Raises ValueError when git cannot say (never "nothing changed")."""
    if not _REF.match(str(ref)):
        raise ValueError("bad ref")
    try:
        done = safe_programs.git(root, "diff", "--no-ext-diff", "--no-textconv", "--name-only", "--relative", "--merge-base", str(ref), "--", PREFIX, text=True, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError(type(error).__name__) from error
    if done.returncode:
        raise ValueError((done.stderr.strip().splitlines() or ["git"])[-1][:200])
    return {line.rsplit("/", 1)[-1] for line in done.stdout.splitlines() if line.startswith(PREFIX)}


def only(findings, names):
    return [f for f in findings if f["file"].replace("\\", "/").rsplit("/", 1)[-1] in names]
