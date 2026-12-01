#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter that read the LOG of a run, not a workflow file: what a run really did. They run only from the command line (`lint-workflows --log FILE`), only when the rule is
switched on, and read a file the person gives: no network, no quota. A log is cut at a hard size and a hard number of lines, and every pattern is short and anchored, so a hostile log cannot hold the reader.
What a log does not say gives nothing: "no line found" is never "all is well".

  executed_sha        the commit that a tag or a branch resolved to when the run downloaded the action (the lines "Download action repository" of the step "Set up job")
"""
import re

from github_actions_monitor.security import lint_model, lint_online, lint_registry

RULES = ("executed_sha",)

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


def scan(lines, add, on):
    """`add(rule, line, detail, kind, text)` for each finding."""
    if "executed_sha" in on:
        for number, spec, sha, raw in executed(lines):
            ref = lint_online.parse(spec)[3]
            if not SHA_RE.match(ref):      # a commit names itself: nothing moved under it
                add("executed_sha", number, f"{spec} {sha}", "version" if VERSION_RE.match(ref) else "branch_or_tag", raw)


def lint_log(text, name, rules):
    """The findings of one log, sealed. `rules` = the `rules` of `settings()`; with no rule on, nothing is read."""
    on = {rule for rule in RULES if ((rules or {}).get(rule) or {}).get("enabled", False)}
    if not on:
        return []
    found = []

    def add(rule, line, detail, kind="", raw=""):
        found.append(lint_model.finding(name, line, rule, rules[rule].get("severity", lint_registry.DEFAULT_SEVERITY[rule]), detail, kind, text=raw))

    scan(bounded(text), add, on)
    return lint_model.seal(found)
