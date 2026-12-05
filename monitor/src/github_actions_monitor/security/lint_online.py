#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter that have to ask GitHub about the actions a file uses: advisories, versions just published, a reference with no action in it or a repository that moved, and what a
composite action uses in turn. They run only from the command line, only when a rule is switched on, through one reader with a hard limit of calls per run (`lint.online.max_calls`) and a cache, so an
action named in many files is asked once. What could not be asked (the limit, no network, no access) is counted and said: it is never a clean answer. Every rule is optional."""
import base64
import datetime
import re

from github_actions_monitor.integrations import remote_workflows

RULES = ("advisory_action", "composite_action", "fresh_action", "missing_action")

MAX_CALLS, COOLDOWN_DAYS, MAX_DEPTH = 40, 14, 5
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}\Z")
REF_RE = re.compile(r"^[A-Za-z0-9._/+-]{1,200}\Z")
USES_RE = re.compile(r"^\s*-?\s*uses:\s*['\"]?([^'\"\s#]+)")
NOTE_RE = re.compile(r"#\s*(?:tag\s*=\s*|pin@)?(v?\d{1,4}(?:\.\d{1,6}){0,3})(?![\w.-])")
VERSION_RE = re.compile(r"^v?\d{1,4}\.\d{1,6}(?:\.\d{1,6}){0,2}\Z")
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
STATUS_RE = re.compile(r"\bHTTP[ /](?:\d\.\d )?([1-5]\d\d)\b")


def is_not_found(error):
    """True only when GitHub answered 404: the status in the message wins over any "404" or "not found" elsewhere in it."""
    statuses = STATUS_RE.findall(str(error))
    return all(s == "404" for s in statuses) if statuses else remote_workflows.reason_of(error) == "not_found"


def parse(spec):
    """(owner, repo, path, ref) of the `uses:` of an action or reusable workflow of another repository, or None."""
    path, at, ref = str(spec).partition("@")
    parts = path.split("/")
    if not at or path.startswith((".", "docker:")) or len(parts) < 2 or not all(NAME_RE.match(p) and p not in (".", "..") for p in parts) or not REF_RE.match(ref) or ".." in ref:
        return None
    return parts[0], parts[1], "/".join(parts[2:]), ref


class Online:
    """One run of the command line: `read(endpoint)` gives the JSON of a GET or raises."""

    def __init__(self, read, max_calls=MAX_CALLS, cooldown_days=COOLDOWN_DAYS, today=None):
        self.read, self.left, self.days = read, max_calls, cooldown_days
        self.today = today or datetime.datetime.now(datetime.timezone.utc).date()
        self.cache, self.calls, self.unread = {}, 0, 0

    def get(self, endpoint):
        """("ok", data), ("missing", None) for a 404, or ("unread", None)."""
        if endpoint not in self.cache:
            if self.left <= 0:
                self.unread += 1
                return "unread", None
            self.left -= 1
            self.calls += 1
            try:
                self.cache[endpoint] = ("ok", self.read(endpoint))
            except Exception as error:      # noqa: BLE001 - the answer is "not read", never a traceback
                missing = is_not_found(error)
                self.cache[endpoint] = ("missing" if missing else "unread", None)
                self.unread += 0 if missing else 1
        return self.cache[endpoint]

    def advisories(self, owner, repo, version):
        state, data = self.get(f"advisories?ecosystem=actions&affects={owner}/{repo}@{version.lstrip('v')}&per_page=10")
        return [str(item.get("ghsa_id", "")) for item in data if isinstance(item, dict) and not item.get("withdrawn_at")] if state == "ok" and isinstance(data, list) else []

    def age_days(self, owner, repo, tag):
        state, data = self.get(f"repos/{owner}/{repo}/releases/tags/{tag}")
        text = data.get("published_at") if state == "ok" and isinstance(data, dict) else None
        try:
            return (self.today - datetime.date.fromisoformat(str(text)[:10])).days if text else None
        except ValueError:
            return None

    def immutable(self, owner, repo, tag):
        """True when the release of `tag` is immutable (GitHub itself refuses to move its tag or change its files), False when it is not or there is no such release, None when it could not be read."""
        state, data = self.get(f"repos/{owner}/{repo}/releases/tags/{tag}")
        if state == "ok" and isinstance(data, dict):
            return data.get("immutable") is True
        return False if state == "missing" else None

    def action_text(self, owner, repo, path, ref):
        """("ok", text of action.yml), ("missing", "") when neither name is there, or ("unread", "")."""
        folder = path + "/" if path else ""
        for name in ("action.yml", "action.yaml"):
            state, data = self.get(f"repos/{owner}/{repo}/contents/{folder}{name}?ref={ref}")
            if state == "ok" and isinstance(data, dict):
                try:
                    return "ok", base64.b64decode(data.get("content", "")).decode("utf-8", "replace")[:262144]
                except ValueError:
                    return "unread", ""
            if state == "unread":
                return "unread", ""
        return "missing", ""

    def moved_to(self, owner, repo):
        state, data = self.get(f"repos/{owner}/{repo}")
        full = str(data.get("full_name", "")) if state == "ok" and isinstance(data, dict) else ""
        return full if full and full.lower() != f"{owner}/{repo}".lower() else ""

    def nested(self, owner, repo, path, ref, depth=MAX_DEPTH, seen=None):
        """[(spec used by a composite action, how deep)] of everything reached from one action, each action read once."""
        seen = set() if seen is None else seen
        key = (owner.lower(), repo.lower(), path, ref)
        if depth <= 0 or key in seen:
            return []
        seen.add(key)
        state, text = self.action_text(owner, repo, path, ref)
        if state != "ok" or not re.search(r"(?m)^\s+using\s*:\s*['\"]?composite", text):
            return []
        found = []
        for line in text.splitlines()[:2000]:
            match = USES_RE.match(line)
            inner = parse(match.group(1)) if match else None
            if inner:
                found.append((match.group(1)[:200], MAX_DEPTH - depth + 1))
                found += self.nested(*inner, depth=depth - 1, seen=seen)
        return found


def accept_immutable(findings, online):
    """(findings, how many) without the `unpinned_uses` ones whose tag is the tag of an immutable release: that tag cannot be moved, so it is as good as a commit. A tag that cannot be read stays a finding."""
    kept, accepted = [], 0
    for item in findings:
        action = parse(item.get("detail", "")) if item["rule"] == "unpinned_uses" else None
        if action and not SHA_RE.match(action[3]) and online.immutable(action[0], action[1], action[3]):
            accepted += 1
        else:
            kept.append(item)
    return kept, accepted


def scan(lines, add, on, online):
    if not on or online is None:
        return
    for index, raw in enumerate(lines):
        match = USES_RE.match(raw)
        action = parse(match.group(1)) if match else None
        if not action:
            continue
        owner, repo, path, ref = action
        spec, number = match.group(1)[:200], index + 1
        note = NOTE_RE.search(raw)
        version = (note.group(1) if note else "") if SHA_RE.match(ref) else (ref if VERSION_RE.match(ref) else "")
        if "advisory_action" in on and version:
            found = online.advisories(owner, repo, version)
            if found:
                add("advisory_action", number, spec, kind=found[0], span=match.span(1))
        if "fresh_action" in on and version:
            age = online.age_days(owner, repo, version)
            if age is not None and age < online.days:
                add("fresh_action", number, spec, kind=str(max(0, age)) + "d", span=match.span(1))
        if "missing_action" in on:
            moved = online.moved_to(owner, repo)
            if online.get(f"repos/{owner}/{repo}")[0] == "missing":      # private and not visible to this token, or gone: GitHub answers the same 404
                add("missing_action", number, spec, kind="not_visible", span=match.span(1))
            elif moved:
                add("missing_action", number, spec, kind="moved", span=match.span(1))
            elif not path.endswith((".yml", ".yaml")) and online.action_text(owner, repo, path, ref)[0] == "missing":
                add("missing_action", number, spec, kind="no_action_file", span=match.span(1))
        if "composite_action" in on and not path.endswith((".yml", ".yaml")):
            loose = next((inner for inner, _depth in online.nested(owner, repo, path, ref) if not SHA_RE.match(inner.partition("@")[2])), None)
            if loose:
                add("composite_action", number, spec, kind="unpinned_inside", span=match.span(1), observed=loose)
