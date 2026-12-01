#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter about files of a repository that are not workflows. They run only when a local folder is linted (`lint_path_status`), never in the cycle of the monitor, and a file
is read only when a rule that needs it is on. Every rule is optional (off until `lint.rules.<rule>.enabled`). No network, no YAML parser; what cannot be read with certainty gives nothing."""
from pathlib import Path

RULES = ("workflow_owners",)

MAX_BYTES = 262144
OWNER_FILES = (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")      # the order GitHub looks for it


def read(root, name):
    """The first MAX_BYTES of a regular file inside the repository, or None (missing, a link that leaves the folder, unreadable)."""
    path = Path(root) / name
    try:
        if not path.is_file() or not path.resolve().is_relative_to(Path(root).resolve()):
            return None
        with open(path, "rb") as handle:
            return handle.read(MAX_BYTES).decode("utf-8-sig", "replace")
    except (OSError, ValueError):
        return None


def _covers_workflows(pattern):
    text = pattern.strip().lstrip("/")
    if text in ("*", "**", "**/*"):
        return True
    head = text.rstrip("*").rstrip("/")
    return head in (".github", ".github/workflows", "**/.github") or text.startswith((".github/workflows/*", "**/*.y")) or text in ("*.yml", "*.yaml")


def _owners(root, add):
    for name in OWNER_FILES:
        text = read(root, name)
        if text is None:
            continue
        owned = False
        for line in text.splitlines():
            parts = line.split("#", 1)[0].split()
            if parts and _covers_workflows(parts[0]):
                owned = len(parts) > 1      # the last matching line wins; one with no owner takes the owner away
        if not owned:
            add("workflow_owners", name, 1, ".github/workflows/", "uncovered")
        return
    add("workflow_owners", OWNER_FILES[0], 1, ".github/workflows/", "missing")


def scan(root, add, on, lists=None):
    """`add(rule, file, line, detail, kind)` for every finding; `root` = the folder of the repository."""
    if not on or not (Path(root) / ".github" / "workflows").is_dir():
        return
    if "workflow_owners" in on:
        _owners(root, add)
