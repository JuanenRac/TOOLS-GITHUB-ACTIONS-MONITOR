#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter about files of a repository that are not workflows. They run only when a local folder is linted (`lint_path_status`), never in the cycle of the monitor, and a file
is read only when a rule that needs it is on. Every rule is optional (off until `lint.rules.<rule>.enabled`). No network, no YAML parser; what cannot be read with certainty gives nothing."""
import fnmatch
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

RULES = ("workflow_owners", "package_registry", "package_lifecycle", "package_cooldown", "lockfile_integrity", "versioned_binary", "sts_policy", "self_repository", "dependabot_cooldown", "evil_merge", "workflow_lockfile")

MAX_BYTES = 262144
OWNER_FILES = (".github/CODEOWNERS", "CODEOWNERS", "docs/CODEOWNERS")      # the order GitHub looks for it


def read(root, name, limit=MAX_BYTES):
    """The first MAX_BYTES of a regular file inside the repository, or None (missing, a link that leaves the folder, unreadable)."""
    path = Path(root) / name
    try:
        if not path.is_file() or not path.resolve().is_relative_to(Path(root).resolve()):
            return None
        with open(path, "rb") as handle:
            return handle.read(limit).decode("utf-8-sig", "replace")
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


LOCKS = ("package-lock.json", "npm-shrinkwrap.json", "yarn.lock", "pnpm-lock.yaml", "bun.lock", "bun.lockb")
MAX_LOCK = 8 * 1048576
MAX_PER_FILE = 20


def _lockfiles(root, add):
    for name in ("package-lock.json", "npm-shrinkwrap.json"):
        text = read(root, name, MAX_LOCK)
        if text is None:
            continue
        packages = _json(text).get("packages")
        if not isinstance(packages, dict):
            if len(text) >= MAX_LOCK - 8:
                continue      # cut: nothing can be said
            packages = {}
        bad = [(key, item) for key, item in packages.items() if isinstance(item, dict) and str(item.get("resolved", "")).startswith("http") and
               (not item.get("integrity") or str(item["resolved"]).startswith("http://"))]
        for key, item in bad[:MAX_PER_FILE]:
            add("lockfile_integrity", name, _line_of(text, '"%s"' % key), key[-200:], "plain_http" if item.get("integrity") else "no_sum")
    manifest = _json(read(root, "package.json") or "")
    if (manifest.get("dependencies") or manifest.get("devDependencies")) and "workspaces" not in manifest and not any((Path(root) / name).is_file() for name in LOCKS):
        add("lockfile_integrity", "package.json", 1, "package-lock.json", "no_lockfile")
    for name in REQUIREMENTS:
        text = read(root, name) or ""
        pins = [(number, line) for number, line in enumerate(text.splitlines(), 1) if "==" in line.split("#", 1)[0] and not line.lstrip().startswith("-")]
        if pins and "--hash=" not in text:
            add("lockfile_integrity", name, pins[0][0], name, "no_hashes")
    cargo = read(root, "Cargo.lock", MAX_LOCK)
    if cargo and len(cargo) < MAX_LOCK - 8:
        told = 0
        for block in cargo.split("[[package]]")[1:]:
            if 'source = "registry+' in block and "checksum = " not in block and told < MAX_PER_FILE:
                found = re.search(r'name = "([^"]{1,200})"', block)
                told += 1
                add("lockfile_integrity", "Cargo.lock", _line_of(cargo, found.group(0)) if found else 1, found.group(1) if found else "", "no_sum")


BINARY_SUFFIXES = (".exe", ".dll", ".so", ".dylib", ".jar", ".class", ".pyc", ".node", ".o", ".a", ".lib", ".msi", ".apk", ".aab", ".whl", ".deb", ".rpm", ".elf", ".dex", ".com", ".scr")
MAX_TRACKED = 50000
MAX_BINARIES = 100


def _git(root, *args):
    """The output of one read-only git command in the folder, or None when the folder is not a repository or git cannot say."""
    if not (Path(root) / ".git").exists():
        return None
    try:
        done = subprocess.run(["git", "-C", str(root), "--no-optional-locks", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", *args], capture_output=True, timeout=60,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.decode("utf-8", "replace") if done.returncode == 0 else None


def _tracked(root):
    listed = _git(root, "ls-files", "-z")
    if listed is not None:
        return [name for name in listed.split("\0") if name][:MAX_TRACKED]
    found = []
    for folder, folders, files in os.walk(root):
        folders[:] = [name for name in folders if name not in (".git", "node_modules", "target", ".venv", "venv", "build", "dist")]
        found += [os.path.relpath(os.path.join(folder, name), root).replace("\\", "/") for name in files]
        if len(found) >= MAX_TRACKED:
            break
    return found[:MAX_TRACKED]


def _digest(path):
    sha = hashlib.sha256()
    try:
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1048576), b""):
                sha.update(chunk)
    except OSError:
        return ""
    return sha.hexdigest()


def _binaries(root, add, lists):
    """Exceptions are "pattern" or "pattern#sha256"; one with a sum only holds while the file still has it."""
    allowed = [(item.partition("#")[0].strip(), item.partition("#")[2].strip().lower()) for item in (lists or {}).get("allowed_binaries", ())]
    told = 0
    for name in _tracked(root):
        if not name.lower().endswith(BINARY_SUFFIXES):
            continue
        matching = [digest for pattern, digest in allowed if fnmatch.fnmatchcase(name, pattern)]
        if matching and any(not digest or digest == _digest(Path(root) / name) for digest in matching):
            continue
        add("versioned_binary", name, 1, name[-200:], "changed" if matching else "unlisted")
        told += 1
        if told >= MAX_BINARIES:
            return


STS_FOLDER = ".github/chainguard"
MAX_POLICIES = 50
IDENTITY_RE = re.compile(r"^\s*identity\s*:\s*['\"]?([A-Za-z0-9._-]{1,100})['\"]?\s*\Z")
SCOPE_RE = re.compile(r"^\s*scope\s*:\s*['\"]?([A-Za-z0-9._/-]{1,200})['\"]?\s*\Z")
WRITE_RE = re.compile(r"^\s+([a-z_]+)\s*:\s*['\"]?write\b")


def _policies(root, add):
    folder = Path(root) / STS_FOLDER
    names = sorted(p.name for p in folder.glob("*.sts.yaml"))[:MAX_POLICIES] if folder.is_dir() else []
    for name in names:
        path = STS_FOLDER + "/" + name
        lines = [line.split(" #", 1)[0].rstrip() for line in (read(root, path) or "").splitlines()]
        keys = {line.split(":", 1)[0]: (number, line.split(":", 1)[1].strip().strip("'\"")) for number, line in enumerate(lines, 1) if line[:1].isalpha() and ":" in line}
        for key in ("subject_pattern", "issuer_pattern"):
            number, value = keys.get(key, (0, ""))
            if number and (value in (".*", ".+", "^.*$", "^.+$") or value.rstrip("$").endswith(":.*")):
                add("sts_policy", path, number, key, "broad")
        if "subject" not in keys and "subject_pattern" not in keys:
            add("sts_policy", path, 1, "subject", "no_subject")
        for number, line in enumerate(lines, 1):
            found = WRITE_RE.match(line)
            if found and found.group(1) in ("contents", "actions", "administration", "workflows", "packages", "members"):
                add("sts_policy", path, number, found.group(1) + ": write", "write")
    _exchanges(root, add, {name[:-len(".sts.yaml")] for name in names})


def _exchanges(root, add, known):
    """A workflow that asks for an identity of THIS repository that no policy file defines."""
    here = _origin(root)
    folder = Path(root) / ".github" / "workflows"
    for path in sorted(folder.glob("*.y*ml")) if here and folder.is_dir() else ():
        name = ".github/workflows/" + path.name
        lines = (read(root, name) or "").splitlines()
        for index, line in enumerate(lines):
            if "octo-sts/action@" not in line:
                continue
            scope = identity = None
            for follow in lines[index + 1:index + 8]:
                scope = scope or SCOPE_RE.match(follow)
                identity = identity or IDENTITY_RE.match(follow)
            if identity and scope and scope.group(1).lower() == here and identity.group(1) not in known:
                add("sts_policy", name, index + 1, identity.group(1), "missing")


def _origin(root):
    """"owner/repo" in lower case of the remote `origin` the folder says, or ""."""
    section = False
    for line in (read(root, ".git/config") or "").splitlines():
        if line.startswith("["):
            section = line.strip() == '[remote "origin"]'
        elif section and line.strip().startswith("url"):
            found = re.search(r"github\.com[:/]([A-Za-z0-9-]{1,60})/([A-Za-z0-9._-]{1,100}?)(?:\.git)?/?\s*\Z", line)
            return (found.group(1) + "/" + found.group(2)).lower() if found else ""
    return ""


SELF_USES_RE = re.compile(r"^\s*-?\s*uses:\s*['\"]?(([A-Za-z0-9-]{1,60})/([A-Za-z0-9._-]{1,100})(?:/[^@\s'\"]{0,200})?@[^\s'\"#]{1,200})")


def _self(root, add):
    here = _origin(root)
    folder = Path(root) / ".github" / "workflows"
    for path in sorted(folder.glob("*.y*ml")) if here and folder.is_dir() else ():
        name = ".github/workflows/" + path.name
        for number, line in enumerate((read(root, name) or "").splitlines(), 1):
            found = SELF_USES_RE.match(line)
            if found and (found.group(2) + "/" + found.group(3)).lower() == here:
                add("self_repository", name, number, found.group(1), "full_name")


def _dependabot(root, add):
    for name in (".github/dependabot.yml", ".github/dependabot.yaml"):
        text = read(root, name)
        if text is None:
            continue
        lines = text.splitlines()
        starts = [(i, m.group(1)) for i, line in enumerate(lines) for m in [re.match(r"\s*-\s+package-ecosystem\s*:\s*['\"]?([a-z-]{1,40})", line)] if m]
        for position, (start, ecosystem) in enumerate(starts):
            end = starts[position + 1][0] if position + 1 < len(starts) else len(lines)
            if not any(re.match(r"\s+cooldown\s*:", lines[i]) for i in range(start + 1, end)):
                add("dependabot_cooldown", name, start + 1, ecosystem, "missing")
        return


MERGES_READ = 40
MAX_MERGE_OUTPUT = 4 * 1048576


def evil_files(output):
    """{(commit, file)} that a merge changed without there being a conflict, from `git log --remerge-diff -p` with "\x01<sha>" before each commit."""
    found = []
    for block in output[:MAX_MERGE_OUTPUT].split("\x01")[1:]:
        sha, _newline, body = block.partition("\n")
        for piece in re.split(r"(?m)^diff --git ", body)[1:]:
            head = piece.split("\n@@", 1)[0]
            name = piece.split("\n", 1)[0].rsplit(" b/", 1)[-1]
            if "\nremerge CONFLICT" not in head:
                found.append((sha.strip()[:12], name))
    return found


def _merges(root, add):
    output = _git(root, "log", "--merges", "--first-parent", "-n", str(MERGES_READ), "--remerge-diff", "-p", "--no-ext-diff", "--no-textconv", "--no-color", "--format=%x01%H")
    for sha, name in evil_files(output or "")[:MAX_PER_FILE]:
        add("evil_merge", name, 1, sha, "no_conflict")


def scan(root, add, on, lists=None, online=None, options=None):
    """`add(rule, file, line, detail, kind)` for every finding; `root` = the folder of the repository. `online` = the reader with a limit of calls (or None), `options` = what `lint` gives some rules."""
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
    if "lockfile_integrity" in on:
        _lockfiles(root, add)
    if "versioned_binary" in on:
        _binaries(root, add, lists)
    if "sts_policy" in on:
        _policies(root, add)
    if "self_repository" in on:
        _self(root, add)
    if "dependabot_cooldown" in on:
        _dependabot(root, add)
    if "evil_merge" in on:
        _merges(root, add)
    if "workflow_lockfile" in on:
        from github_actions_monitor.security import lint_lock      # it reads this module too
        lint_lock.check(root, add, options, online)
