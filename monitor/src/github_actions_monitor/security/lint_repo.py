#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter about files of a repository that are not workflows. They run only when a local folder is linted (`lint_path_status`), never in the cycle of the monitor, and a file
is read only when a rule that needs it is on. Every rule is optional (off until `lint.rules.<rule>.enabled`). No network, no YAML parser; what cannot be read with certainty gives nothing."""
import json
import re
from pathlib import Path

RULES = ("workflow_owners", "package_registry", "package_lifecycle", "package_cooldown")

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


NPM_BAD_RE = re.compile(r"^\s*(?:(?:@[\w-]+:)?registry\s*=\s*(http://\S+)|(strict-ssl)\s*=\s*false|(//\S+:_(?:authToken|password))\s*=\s*(?!\$\{)\S)", re.IGNORECASE)
PIP_BAD_RE = re.compile(r"^\s*(?:--)?(extra-index-url|trusted-host)(?:\s|=)|^\s*(?:--)?index-url[\s=]+(http://\S+)")
LIFECYCLE = ("preinstall", "install", "postinstall", "prepare")
REQUIREMENTS = ("requirements.txt", "requirements-dev.txt")


def _json(text):
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def _line_of(text, word):
    return next((number for number, line in enumerate(text.splitlines(), 1) if word in line), 1)


def _package_registry(root, add):
    for number, line in enumerate((read(root, ".npmrc") or "").splitlines(), 1):
        found = NPM_BAD_RE.match(line)
        if found:      # never the value of a token: only the key
            add("package_registry", ".npmrc", number, found.group(2) or found.group(3) or "registry=http://", "npm")
    for name in REQUIREMENTS + ("pip.conf",):
        for number, line in enumerate((read(root, name) or "").splitlines(), 1):
            found = PIP_BAD_RE.match(line)
            if found:
                add("package_registry", name, number, found.group(1) or "index-url=http://", "pip")


def _package_lifecycle(root, add):
    text = read(root, "package.json") or ""
    scripts = _json(text).get("scripts")
    for name in LIFECYCLE if isinstance(scripts, dict) else ():
        if name in scripts:
            add("package_lifecycle", "package.json", _line_of(text, '"%s"' % name), name, "script")
    for name in (".pnpmfile.cjs", "binding.gyp"):
        if read(root, name) is not None:
            add("package_lifecycle", name, 1, name, "file")


def _package_cooldown(root, add):
    """A manifest whose package manager is not told to wait before it takes a version that was just published."""
    settings = (("package-lock.json", ".npmrc", "min-release-age"), ("pnpm-lock.yaml", "pnpm-workspace.yaml", "minimumReleaseAge"),
                ("yarn.lock", ".yarnrc.yml", "npmMinimalAgeGate"))
    for lock, where, key in settings:
        if read(root, lock) is not None and key not in (read(root, where) or ""):
            add("package_cooldown", where, 1, key, "missing")


def scan(root, add, on, lists=None):
    """`add(rule, file, line, detail, kind)` for every finding; `root` = the folder of the repository."""
    if not on or not (Path(root) / ".github" / "workflows").is_dir():
        return
    if "workflow_owners" in on:
        _owners(root, add)
    if "package_registry" in on:
        _package_registry(root, add)
    if "package_lifecycle" in on:
        _package_lifecycle(root, add)
    if "package_cooldown" in on:
        _package_cooldown(root, add)
