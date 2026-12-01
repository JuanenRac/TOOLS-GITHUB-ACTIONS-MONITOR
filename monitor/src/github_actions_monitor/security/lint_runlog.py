#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter that read the LOG of a run, not a workflow file: what a run really did. They run only from the command line (`lint-workflows --log FILE`), only when the rule is
switched on, and read a file the person gives: no network, no quota. A log is cut at a hard size and a hard number of lines, and every pattern is short and anchored, so a hostile log cannot hold the reader.
What a log does not say gives nothing: "no line found" is never "all is well".

  executed_sha        the commit that a tag or a branch resolved to when the run downloaded the action (the lines "Download action repository" of the step "Set up job")
  mutable_ref_moved   a tag or a branch that resolved to ANOTHER commit than the last time a run was read: the ledger (`--ledger FILE`) keeps the commit it had before
"""
import datetime
import json
import re
from pathlib import Path

from github_actions_monitor.security import lint_model, lint_online, lint_registry, private_io

RULES = ("executed_sha", "mutable_ref_moved")
LEDGER_FORMAT, MAX_REFS, MAX_HISTORY, MAX_LEDGER_BYTES = 1, 5000, 5, 4_000_000

MAX_CHARS = 8_388_608      # of one log that is read
MAX_LINES = 200_000
MAX_LINE = 2000
STAMP_RE = re.compile(r"^﻿?\d{4}-\d\d-\d\dT[\d:.]{8,16}Z\s")
DOWNLOAD_RE = re.compile(r"Download action repository '([^'\s]{1,200})' \(SHA:([0-9a-fA-F]{40})\)")
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")
VERSION_RE = re.compile(r"^v?\d{1,4}(?:\.\d{1,6}){0,3}\Z")


def bounded(text):
    """The lines of a log within the limits above, each one without its time stamp."""
    return [STAMP_RE.sub("", line[:MAX_LINE]) for line in str(text)[:MAX_CHARS].replace("\r\n", "\n").split("\n")[:MAX_LINES]]


def executed(lines):
    """[(line number, spec as written, commit SHA, raw line)] of the actions that the run downloaded, once for each (spec, commit)."""
    seen, out = set(), []
    for number, raw in enumerate(lines, 1):
        found = DOWNLOAD_RE.search(raw)
        if found and lint_online.parse(found.group(1)) and (found.group(1), found.group(2).lower()) not in seen:
            seen.add((found.group(1), found.group(2).lower()))
            out.append((number, found.group(1), found.group(2).lower(), raw))
    return out


class Ledger:
    """The commit each tag or branch resolved to the last times a run was read, in a JSON file of the person: {"format": 1, "refs": {"owner/action@ref": {"sha", "seen", "before": [older commits]}}}.
    A file that cannot be read is never replaced (`error` is set): the ledger is not rebuilt on top of what could not be understood."""

    def __init__(self, path, today=None):
        self.path = Path(path)
        self.today = (today or datetime.datetime.now(datetime.timezone.utc).date()).isoformat()
        self.refs, self.changed, self.error = {}, False, ""
        try:
            with open(self.path, "r", encoding="utf-8") as handle:
                data = json.loads(handle.read(MAX_LEDGER_BYTES))
        except FileNotFoundError:
            return
        except (OSError, ValueError, RecursionError):
            self.error = "error"
            return
        refs = data.get("refs") if isinstance(data, dict) and data.get("format") == LEDGER_FORMAT else None
        if not isinstance(refs, dict):
            self.error = "error"
            return
        for key, item in list(refs.items())[:MAX_REFS]:
            if isinstance(key, str) and isinstance(item, dict) and SHA_RE.match(str(item.get("sha", ""))):
                older = item.get("before") if isinstance(item.get("before"), list) else []
                self.refs[key[:200]] = {"sha": item["sha"], "seen": str(item.get("seen", ""))[:10], "before": [x for x in older if isinstance(x, str) and SHA_RE.match(x)][:MAX_HISTORY]}

    def observe(self, spec, sha):
        """The commit this reference had before, when it is not `sha`; "" when it is new or the same."""
        key = spec.lower()
        item = self.refs.get(key)
        if item is None:
            if len(self.refs) < MAX_REFS:
                self.refs[key] = {"sha": sha, "seen": self.today, "before": []}
                self.changed = True
            return ""
        if item["seen"] != self.today:
            item["seen"], self.changed = self.today, True
        if item["sha"] == sha:
            return ""
        before = item["sha"]
        item["before"], item["sha"], self.changed = ([before] + item["before"])[:MAX_HISTORY], sha, True
        return before

    def save(self):
        """True when there is nothing to write or it was written."""
        if not self.changed:
            return True
        if self.error:
            return False
        try:
            private_io.write_private(self.path, json.dumps({"format": LEDGER_FORMAT, "refs": self.refs}, indent=1, sort_keys=True) + "\n")
        except OSError:
            return False
        self.changed = False
        return True


def scan(lines, add, on, ledger=None):
    """`add(rule, line, detail, kind, text)` for each finding."""
    for number, spec, sha, raw in executed(lines):
        ref = lint_online.parse(spec)[3]
        if SHA_RE.match(ref):      # a commit names itself: nothing moved under it
            continue
        if "executed_sha" in on:
            add("executed_sha", number, f"{spec} {sha}", "version" if VERSION_RE.match(ref) else "branch_or_tag", raw)
        if "mutable_ref_moved" in on and ledger is not None:
            before = ledger.observe(spec, sha)
            if before:
                add("mutable_ref_moved", number, f"{spec} {before} {sha}", "moved", raw)


def lint_log(text, name, rules, ledger=None):
    """The findings of one log, sealed. `rules` = the `rules` of `settings()`; with no rule on, nothing is read. `ledger` = the Ledger of mutable_ref_moved (the caller saves it)."""
    on = {rule for rule in RULES if ((rules or {}).get(rule) or {}).get("enabled", False)}
    if not on:
        return []
    found = []

    def add(rule, line, detail, kind="", raw=""):
        found.append(lint_model.finding(name, line, rule, rules[rule].get("severity", lint_registry.DEFAULT_SEVERITY[rule]), detail, kind, text=raw))

    scan(bounded(text), add, on, ledger)
    return lint_model.seal(found)
