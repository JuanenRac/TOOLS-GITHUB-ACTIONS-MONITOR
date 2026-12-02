#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Invisible and bidirectional characters in the scripts of a repository (`lint.scripts.enabled`, off): the ones the workflows run and the ones under `.github`. Only files of the repository
are read, through the `read(name) -> text | None` the caller gives; nothing is fetched from the network."""
import re

from github_actions_monitor.security import lint_attack

MAX_FILES, MAX_SCRIPT = 20, 262144
SCRIPT_RE = re.compile(r"(?<![A-Za-z0-9_.$/{}-])(?:\./)?((?:[A-Za-z0-9_.-]{1,100}/){0,8}[A-Za-z0-9_.-]{1,100}\.(?:sh|bash|py|ps1|js|mjs|cjs|rb|pl))(?![A-Za-z0-9_/-])")
SUFFIXES = (".sh", ".bash", ".py", ".ps1", ".js", ".mjs", ".cjs", ".rb", ".pl")


def referenced(texts):
    """The paths of the scripts that the `run:` commands of the workflow files name, in order, without repeats and never outside the repository."""
    out = []
    for name in sorted(texts):
        lines = str(texts[name]).replace("\r\n", "\n").split("\n")
        for index in sorted(lint_attack.commands(lines)):
            for match in SCRIPT_RE.finditer(lines[index][:4000]):
                path = match.group(1)
                if ".." not in path.split("/") and path not in out:
                    out.append(path)
    return out[:200]


def scan(texts, read, lint, extra=()):
    """The findings of the hidden characters of the scripts. `lint(text, name)` is the engine (it applies the switch, the severity and the comment that silences); `extra` = paths already known."""
    out, seen = [], 0
    for path in list(dict.fromkeys(list(extra) + referenced(texts))):
        if seen >= MAX_FILES:
            break
        text = read(path)
        if text is None:
            continue
        seen += 1
        out += [item for item in lint(text[:MAX_SCRIPT], path) if item["rule"] == "hidden_unicode"]
    return out
