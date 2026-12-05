#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Where the workflow files come from. The root of a repository is found from any folder inside it; the files of other branches are read with git (local, no network) and a file that is the same text on
several branches is judged once; a YAML anchor is judged where it is WRITTEN and its aliases are listed (the linter reads text and never expands them)."""
import hashlib
import re
import subprocess
from pathlib import Path

from github_actions_monitor.security import safe_programs

MAX_REFS, MAX_FILES, MAX_BYTES = 10, 40, 1_048_576
_REF = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._/~^-]{0,199}\Z")
PREFIX = ".github/workflows/"
_ANCHOR = re.compile(r"&([A-Za-z0-9_-]+)")
_ALIAS = re.compile(r"(?<![\w&])\*([A-Za-z0-9_-]+)")


def find_root(path):
    """The folder of the repository that holds `path` (the first one up with `.github/workflows` or `.git`), or None."""
    here = Path(path).resolve()
    for folder in (here, *here.parents):
        if (folder / ".github" / "workflows").is_dir() or (folder / ".git").exists():
            return folder
    return None


def _git(root, *args):
    try:
        done = safe_programs.git(root, *args)
    except (OSError, subprocess.SubprocessError) as error:
        raise ValueError(type(error).__name__) from error
    if done.returncode:
        raise ValueError((done.stderr.decode("utf-8", "replace").strip().splitlines() or ["git"])[-1][:200])
    return done.stdout


def branch_texts(root, refs):
    """{sha256 of the text: (text, [refs], name)} for the workflow files of the refs. Raises ValueError on a bad ref or a git failure (never an empty answer)."""
    if len(refs) > MAX_REFS or not all(_REF.match(str(ref)) for ref in refs):
        raise ValueError("bad ref")
    out = {}
    for ref in refs:
        names = [n for n in _git(root, "ls-tree", "-r", "--name-only", ref, "--", PREFIX).decode("utf-8", "replace").splitlines() if n.endswith((".yml", ".yaml"))][:MAX_FILES]
        for name in names:
            raw = _git(root, "show", f"{ref}:{name}")[:MAX_BYTES]
            digest = hashlib.sha256(name.encode() + b"\0" + raw).hexdigest()
            entry = out.setdefault(digest, (raw.decode("utf-8", "replace"), [], name))
            entry[1].append(ref)
    return out


def alias_lines(lines, finding):
    """The lines that use (`*name`) an anchor (`&name`) written on the line of the finding; [] when there is none."""
    if not 1 <= finding["line"] <= len(lines):
        return []
    names = set(_ANCHOR.findall(lines[finding["line"] - 1]))
    return [n for n, line in enumerate(lines, 1) if names & set(_ALIAS.findall(line))] if names else []
