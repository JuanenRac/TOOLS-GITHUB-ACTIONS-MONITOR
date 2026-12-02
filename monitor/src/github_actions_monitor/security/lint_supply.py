#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Rules of the workflow linter about what a repository lets in: actions that are not on its lists, caches written by privileged runs, definitions without a name, names of variables built at run time,
the pair of facts that turns a weakness into a take-over, and what Dependabot may execute. Pure text, no I/O, no YAML parser; every rule is optional (off until `lint.rules.<rule>.enabled`).
`scan` has the same contract as `lint_attack.scan`. Each pass over the file is linear.

The lists of `forbidden_action` are in `lint.actions`: {"allowed": ["actions/*"], "forbidden": ["someone/tool"]} (globs over owner/repo, lower case)."""
import fnmatch
import re

from github_actions_monitor.security.lint_attack import USES_RE, code, jobs, triggers
from github_actions_monitor.security.lint_flow import steps_of

RULES = ("forbidden_action", "cache_write_privileged", "unnamed_definition", "dynamic_vars", "escalation_pair", "dependabot_exec")
MAX_GLOBS = 200
GLOB_RE = re.compile(r"^[a-z0-9._*?/-]{1,200}\Z")
PRIVILEGED = ("pull_request_target", "workflow_run", "issue_comment", "release")
OUTSIDERS = ("pull_request_target", "issue_comment", "issues", "discussion", "discussion_comment", "workflow_run", "fork")
PUBLISHING_RE = re.compile(r"(?:^|[\s;&(])(?:npm publish|pnpm publish|twine upload|cargo publish|gem push|docker push|gh release (?:create|upload))\b")
CACHE_ACTION_RE = re.compile(r"^(?:actions/cache(?:/save)?|swatinem/rust-cache)\Z")
SETUP_CACHE_RE = re.compile(r"^\s*cache\s*:\s*(?!false\b|['\"]{2})\S")
CACHE_READ_RE = re.compile(r"^\s*(?:cache-mode\s*:\s*['\"]?read|lookup-only\s*:\s*['\"]?true|cache-read-only\s*:\s*['\"]?true|save-if\s*:\s*['\"]?false)")
DYNAMIC_VARS_RE = re.compile(r"\bvars\[\s{0,8}(?![\s'\"])")
WRITE_RE = re.compile(r"^\s*(?:permissions\s*:\s*write-all|[a-z-]{2,30}\s*:\s*write)\s*(?:#.*)?\Z")
SECRET_RE = re.compile(r"\$\{\{\s*secrets\.(?!GITHUB_TOKEN\b)[A-Za-z0-9_]{1,100}")
EXEC_RE = re.compile(r"^\s*insecure-external-code-execution\s*:\s*['\"]?allow['\"]?\s*(?:#.*)?\Z")


def lists(block):
    """`lint.actions` as {"allowed": (...), "forbidden": (...)}; a value that is not a glob over owner/repo is left out."""
    out = {}
    for key in ("allowed", "forbidden"):
        given = block.get(key) if isinstance(block, dict) else None
        out[key] = tuple(x.lower() for x in (given if isinstance(given, list) else [])[:MAX_GLOBS] if isinstance(x, str) and GLOB_RE.match(x.lower()))
    return out


def _forbidden(lines, add, mine):
    for index, raw in enumerate(lines):
        match = USES_RE.match(raw)
        if not match:
            continue
        spec = match.group(1)
        path = spec.split("@", 1)[0].lower()
        parts = path.split("/")
        if len(parts) < 2 or path.startswith((".", "docker:")):
            continue
        names = (parts[0] + "/" + parts[1], path)
        if any(fnmatch.fnmatchcase(name, glob) for name in names for glob in mine.get("forbidden", ())):
            add("forbidden_action", index + 1, spec[:200], kind="forbidden", span=match.span(1))
        elif mine.get("allowed") and not any(fnmatch.fnmatchcase(name, glob) for name in names for glob in mine["allowed"]):
            add("forbidden_action", index + 1, spec[:200], kind="not_allowed", span=match.span(1))


def _caches(lines, add, events):
    privileged = bool(events.intersection(PRIVILEGED)) or any(PUBLISHING_RE.search(code(line)) for line in lines)
    if not privileged:
        return
    for start, end, _name in jobs(lines):
        for first, after in steps_of(lines, start, end):
            block = lines[first:after]
            if any(CACHE_READ_RE.match(line) for line in block):
                continue
            for index in range(first, after):
                match = USES_RE.match(lines[index])
                if not match:
                    continue
                action = match.group(1).split("@", 1)[0].lower()
                if CACHE_ACTION_RE.match(action) or (action.startswith("actions/setup-") and any(SETUP_CACHE_RE.match(line) for line in block)):
                    add("cache_write_privileged", index + 1, match.group(1)[:200], span=match.span(1))


def _unnamed(lines, add):
    if not any(re.match(r"name\s*:\s*\S", line) for line in lines):
        add("unnamed_definition", 1, "workflow", kind="workflow", whole_file=True)
    for start, end, name in jobs(lines):
        level = next((len(lines[i]) - len(lines[i].lstrip()) for i in range(start + 1, end) if lines[i].strip() and not lines[i].lstrip().startswith("#")), None)
        if level is not None and not any(len(lines[i]) - len(lines[i].lstrip()) == level and lines[i].lstrip().startswith("name:") for i in range(start + 1, end)):
            add("unnamed_definition", start + 1, name, kind="job")


def _pair(lines, add, events):
    """An event that anybody can start, together with write access and a stored secret: each alone can be fine, together one injection takes the repository."""
    outside = sorted(events.intersection(OUTSIDERS))
    if not outside:
        return
    writes = any(WRITE_RE.match(line) for line in lines)
    for index, line in enumerate(lines):
        match = SECRET_RE.search(code(line))
        if match and writes:
            add("escalation_pair", index + 1, outside[0], span=match.span())
            return


def dependabot_findings(text, add):
    """The lines of `.github/dependabot.yml` that let the package managers run code of the packages while updating."""
    for index, line in enumerate(text):
        if EXEC_RE.match(line):
            add("dependabot_exec", index + 1, "insecure-external-code-execution")


def scan(lines, add, on, mine=None):
    if not on:
        return
    events = triggers(lines)
    if "forbidden_action" in on:
        _forbidden(lines, add, mine or {})
    if "cache_write_privileged" in on:
        _caches(lines, add, events)
    if "unnamed_definition" in on:
        _unnamed(lines, add)
    if "dynamic_vars" in on:
        for index, line in enumerate(lines):
            match = DYNAMIC_VARS_RE.search(code(line))
            if match and "${{" in line:
                add("dynamic_vars", index + 1, "vars[...]", span=match.span())
    if "escalation_pair" in on:
        _pair(lines, add, events)
