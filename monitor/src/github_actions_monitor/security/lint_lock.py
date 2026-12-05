#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The lockfile of the workflows of a repository, and the rule `workflow_lockfile` that checks it. The rule is optional (off until `lint.rules.workflow_lockfile.enabled`) and, like the other rules about
files that are not workflows, it runs only when a local folder is linted. It asks GitHub (with a hard limit of calls) only for the check of repository numbers, and only from the command line.

THE FORMAT (declared in the guide of the console tools). The file is `.github/workflows.lock.json`, JSON, at most 512 KiB:

  {"format": 1,
   "locked_at": "YYYY-MM-DD",                         the day it was made or renewed
   "actions": {"owner/action@ref": {"sha": "<40 hex>", "repo_id": 123456}}}

A key is the text of `uses:` as written (the path of an action in a folder and a reusable workflow included, lower case). `sha` is the commit that the reference meant when the file was made. `repo_id` is the number
of the repository: it does not change when it is renamed, and it does change when someone deletes it and creates another one with the same name (a repository that was taken over), so it is the part that
protects against that. It is optional. What is checked against the workflows: every external `uses:` is in the file, a reference that is a commit says the same commit, the file is not older than
`lint.lock_max_age_days`, CODEOWNERS covers the file, and, if asked, the number of each repository is still the one in the file. Nothing is written by the rule; `lint-workflows --make-lock PATH` prints a file."""
import datetime
import fnmatch
import json
import re
from pathlib import Path

from github_actions_monitor.security import lint_online, lint_repo

RULES = ("workflow_lockfile",)

NAME = ".github/workflows.lock.json"
FORMAT = 1
MAX_AGE_DAYS = 90
MAX_BYTES = 524288
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
USES_RE = re.compile(r"^\s*-?\s*uses:\s*['\"]?([^'\"\s#]+)")


def used(root):
    """{spec as written, lower case: first (file, line)} of the external actions and reusable workflows that the workflows of the folder use."""
    out = {}
    folder = Path(root) / ".github" / "workflows"
    for file in sorted(list(folder.glob("*.yml")) + list(folder.glob("*.yaml")))[:200]:
        text = lint_repo.read(root, str(file.relative_to(Path(root))).replace("\\", "/"))
        for number, line in enumerate((text or "").splitlines()[:20000], 1):
            found = USES_RE.match(line)
            if found and lint_online.parse(found.group(1)):
                out.setdefault(found.group(1).lower()[:200], (file.name, number))
    return out


def load(root):
    """(data, reason): the file as a dict with the keys of the format, or (None, "missing" | "unreadable")."""
    text = lint_repo.read(root, NAME, MAX_BYTES)
    if text is None:
        return None, "missing"
    try:
        data = json.loads(text)
    except (ValueError, RecursionError):
        return None, "unreadable"
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("actions"), dict):
        return None, "unreadable"
    return data, ""


def _owned(root):
    for name in lint_repo.OWNER_FILES:
        text = lint_repo.read(root, name)
        if text is None:
            continue
        owned = False
        for line in text.splitlines():
            parts = line.split("#", 1)[0].split()
            if parts and (lint_repo._covers_workflows(parts[0]) or fnmatch.fnmatchcase(NAME, parts[0].lstrip("/").rstrip("/") + ("/*" if parts[0].endswith("/") else ""))):
                owned = len(parts) > 1
        return owned
    return False


def check(root, add, options=None, online=None, today=None):
    """`add(rule, file, line, detail, kind)` for each difference between the lockfile and the workflows; `online` = the reader with a limit of calls of lint_online (or None)."""
    specs = used(root)
    if not specs:
        return
    data, reason = load(root)
    if data is None:
        add("workflow_lockfile", NAME, 1, "", reason)
        return
    locked = {str(key).lower(): value for key, value in data["actions"].items() if isinstance(value, dict)}
    for spec, (file, number) in specs.items():
        item = locked.get(spec)
        ref = spec.partition("@")[2]
        if item is None:
            add("workflow_lockfile", f".github/workflows/{file}", number, spec, "unlocked")
        elif not SHA_RE.match(str(item.get("sha", ""))):
            add("workflow_lockfile", NAME, 1, spec, "bad_entry")
        elif SHA_RE.match(ref) and item["sha"] != ref:
            add("workflow_lockfile", f".github/workflows/{file}", number, spec, "sha_mismatch")
    limit = int((options or {}).get("lock_max_age_days", MAX_AGE_DAYS))
    try:
        age = ((today or datetime.datetime.now(datetime.timezone.utc).date()) - datetime.date.fromisoformat(str(data.get("locked_at", ""))[:10])).days
    except ValueError:
        age = None
    if age is None:
        add("workflow_lockfile", NAME, 1, "locked_at", "bad_entry")
    elif age > limit:
        add("workflow_lockfile", NAME, 1, "locked_at", "stale")
    if not _owned(root):
        add("workflow_lockfile", NAME, 1, NAME, "unowned")
    asked = [(spec, item, lint_online.parse(spec)) for spec, item in locked.items() if online is not None and spec in specs]
    asked = [row for row in asked if row[2]]
    gone = set()
    for spec, item, parsed in asked:      # first the repositories: a taken-over name is the worst case, so it gets the calls first
        if not isinstance(item.get("repo_id"), int):
            continue
        state, repo = online.get(f"repos/{parsed[0]}/{parsed[1]}")
        if state == "ok" and isinstance(repo, dict) and repo.get("id") != item["repo_id"]:
            add("workflow_lockfile", NAME, 1, spec, "repo_changed")
        elif state == "missing":
            gone.add(spec)
            add("workflow_lockfile", NAME, 1, spec, "repo_gone")
    for spec, item, parsed in asked:
        ref = spec.partition("@")[2]
        if spec in gone or SHA_RE.match(ref) or not SHA_RE.match(str(item.get("sha", ""))):
            continue
        state, commit = online.get(f"repos/{parsed[0]}/{parsed[1]}/commits/{ref}")      # a tag or a branch can be moved: ask what it means today
        sha = str(commit.get("sha", "")).lower() if state == "ok" and isinstance(commit, dict) else ""
        if SHA_RE.match(sha) and sha != item["sha"]:
            add("workflow_lockfile", NAME, 1, spec, "sha_moved")
        elif state == "missing":
            add("workflow_lockfile", NAME, 1, spec, "ref_gone")

def make(root, shas=None, online=None, today=None):
    """(the lockfile as a dict, [specs that could not be locked]): a commit reference locks to itself; any other reference takes its commit from `shas` ({spec lower case: sha}, for example what the logs
    of runs say) or, if `online` is given, from GitHub, with the number of the repository."""
    shas = shas or {}
    actions, missing = {}, []
    for spec in used(root):
        ref = spec.partition("@")[2]
        owner, repo = lint_online.parse(spec)[:2]
        sha = ref if SHA_RE.match(ref) else shas.get(spec, "")
        entry = {}
        if online is not None:
            state, data = online.get(f"repos/{owner}/{repo}")
            if state == "ok" and isinstance(data, dict) and isinstance(data.get("id"), int):
                entry["repo_id"] = data["id"]
            if not sha:
                state, data = online.get(f"repos/{owner}/{repo}/commits/{ref}")
                sha = str(data.get("sha", "")).lower() if state == "ok" and isinstance(data, dict) else ""
        if SHA_RE.match(sha):
            actions[spec] = {"sha": sha, **entry}
        else:
            missing.append(spec)
    return {"format": FORMAT, "locked_at": (today or datetime.datetime.now(datetime.timezone.utc).date()).isoformat(), "actions": dict(sorted(actions.items()))}, missing
