#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules of the workflow linter that read the LOG of a run, not a workflow file: what a run really did. They run only from the command line (`lint-workflows --log FILE`), only when the rule is
switched on, and read a file the person gives: no network, no quota. A log is cut at a hard size and a hard number of lines, and every pattern is short and anchored, so a hostile log cannot hold the reader.
What a log does not say gives nothing: "no line found" is never "all is well".

  executed_sha        the commit that a tag or a branch resolved to when the run downloaded the action (the lines "Download action repository" of the step "Set up job")
  mutable_ref_moved   a tag or a branch that resolved to ANOTHER commit than the last time a run was read: the ledger (`--ledger FILE`) keeps the commit it had before
  oidc_exchange       a red run that could not exchange its OIDC token with a cloud or a token service: which provider, what class of failure (no id-token permission, trust denied, audience, provider missing,
                      permission denied, token expired) and the subject that the run sent, when the log prints it
  unresolved_action   a red run that could not find or download an action: why (the reference does not exist, the repository is not found, it has no action file, the download was refused) and,
                      when GitHub may be asked (with a hard limit of calls), whether the repository moved or is gone
"""
import datetime
import json
import re
from pathlib import Path

from github_actions_monitor.security import lint_model, lint_online, lint_registry, private_io
from github_actions_monitor.security import lint_cap

RULES = ("executed_sha", "mutable_ref_moved", "unresolved_action", "oidc_exchange")
LEDGER_FORMAT, MAX_REFS, MAX_HISTORY, MAX_LEDGER_BYTES = 1, 5000, 5, 4_000_000

MAX_CHARS = 8_388_608      # of one log that is read
MAX_LINES = 200_000
MAX_LINE = 2000
STAMP_RE = re.compile(r"^﻿?\d{4}-\d\d-\d\dT[\d:.]{8,16}Z\s")
DOWNLOAD_RE = re.compile(r"Download action repository '([^'\s]{1,200})' \(SHA:([0-9a-fA-F]{40})\)")
UNRESOLVED_RE = re.compile(r"Unable to resolve action [`'\"]([^`'\"\s]{1,200})[`'\"],\s*([^\n]{0,120})")
NO_ACTION_RE = re.compile(r"Can't find 'action\.yml', 'action\.yaml' or 'Dockerfile' under '[^']{0,300}?/_actions/([\w.-]{1,100})/([\w.-]{1,100})/([^/'\s]{1,100})")
DOWNLOAD_FAILED_RE = re.compile(r"Failed to download action '[^'\s]{0,200}?/repos/([\w.-]{1,100})/([\w.-]{1,100})/(?:tarball|zipball)/([^'\s]{1,100})'[^\n]{0,200}?\b(40[34]|410)\b")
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


OIDC_PATTERNS = tuple((kind, provider, re.compile(pattern, re.IGNORECASE)) for kind, provider, pattern in (
    ("no_token_permission", "any", r"Unable to get ACTIONS_ID_TOKEN_REQUEST_(?:URL|TOKEN)|(?:OIDC|ID token)[^\n]{0,120}id-token: write"),
    ("trust_denied", "aws", r"(?:Not authorized to perform|is not authorized to perform:?) sts:AssumeRoleWithWebIdentity"),
    ("provider_missing", "aws", r"No OpenIDConnect provider found in your account"),
    ("provider_missing", "azure", r"AADSTS700016"),
    ("trust_denied", "azure", r"AADSTS70021"),
    ("token_expired", "azure", r"AADSTS700024"),
    ("trust_denied", "gcp", r"rejected by the attribute condition"),
    ("permission_denied", "gcp", r"Permission 'iam\.serviceAccounts\.getAccessToken' denied|Unable to acquire impersonated credentials"),
    ("trust_denied", "octo-sts", r"octo-sts[^\n]{0,200}(?:trust policy|unauthorized|permission[_ ]denied)"),
    ("audience_mismatch", "any", r"Incorrect token audience|audience in ID Token \[[^\]\n]{0,200}\] does not match|audience[^\n]{0,60}does not match"),
    ("token_expired", "any", r"(?:ID token|JWT|OIDC token)[^\n]{0,60}expired"),
))
SUBJECT_RE = re.compile(r"\b(?:subject|sub)\b['\"]?[ =:]+['\"]?(repo:[\w.-]{1,100}/[\w.-]{1,100}[^'\"\s,;]{0,150})", re.IGNORECASE)


def oidc_failures(lines):
    """[(line number, provider, kind, subject or "", raw line)] of the failures of the exchange of an OIDC token, once for each (provider, kind, subject). The subject is the one the log prints
    (`repo:OWNER/REPO:...`, never a secret): it is what the trust policy of the cloud has to say."""
    seen, out = set(), []
    for number, raw in enumerate(lines, 1):
        for kind, provider, pattern in OIDC_PATTERNS:
            if pattern.search(raw):
                found = SUBJECT_RE.search(raw) or SUBJECT_RE.search(lines[number] if number < len(lines) else "")
                subject = found.group(1) if found else ""
                if (provider, kind, subject) not in seen:
                    seen.add((provider, kind, subject))
                    out.append((number, provider, kind, subject, raw))
                break
    return out


def unresolved(lines):
    """[(line number, spec, kind, raw line)] of the actions that a red run could not find: `ref_not_found`, `repository_not_found`, `unresolved`, `no_action_file`, `download_failed`, `download_blocked`."""
    seen, out = set(), []
    for number, raw in enumerate(lines, 1):
        spec, kind = "", ""
        found = UNRESOLVED_RE.search(raw)
        if found:
            spec, tail = found.group(1), found.group(2).lower()
            kind = "ref_not_found" if "unable to find version" in tail else "repository_not_found" if "repository not found" in tail else "unresolved"
        else:
            found = NO_ACTION_RE.search(raw)
            if found:
                spec, kind = f"{found.group(1)}/{found.group(2)}@{found.group(3)}", "no_action_file"
            else:
                found = DOWNLOAD_FAILED_RE.search(raw)
                if found:
                    spec, kind = f"{found.group(1)}/{found.group(2)}@{found.group(3)}", "download_blocked" if found.group(4) == "403" else "download_failed"
        if kind and lint_online.parse(spec) and (spec, kind) not in seen:
            seen.add((spec, kind))
            out.append((number, spec, kind, raw))
    return out


def _where_it_went(spec, kind, online):
    """(kind, new name) with what GitHub says, when it may be asked: `moved` (the repository has another name now) or `repository_gone` (not found: deleted, private or no access)."""
    owner, repo = lint_online.parse(spec)[:2]
    if online is None or kind == "ref_not_found":
        return kind, ""
    moved = online.moved_to(owner, repo)
    if moved:
        return "moved", moved
    state, _data = online.get(f"repos/{owner}/{repo}")
    return ("repository_gone" if state == "missing" else kind), ""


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


def scan(lines, add, on, ledger=None, online=None):
    """`add(rule, line, detail, kind, text)` for each finding."""
    if "oidc_exchange" in on:
        for number, provider, kind, subject, raw in oidc_failures(lines):
            add("oidc_exchange", number, f"{provider} {subject or '-'}", kind, raw)
    if "unresolved_action" in on:
        for number, spec, kind, raw in unresolved(lines):
            kind, moved = _where_it_went(spec, kind, online)
            add("unresolved_action", number, spec + (" " + moved if moved else ""), kind, raw)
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


def lint_log(text, name, rules, ledger=None, cut=None):
    """The findings of one log, sealed. `rules` = the `rules` of `settings()`; with no rule on, nothing is read. `ledger` = the Ledger of mutable_ref_moved (the caller saves it)."""
    on = {rule for rule in RULES if ((rules or {}).get(rule) or {}).get("enabled", False)}
    if not on:
        return []
    found, cap = [], lint_cap.Cap()

    def add(rule, line, detail, kind="", raw=""):
        if not cap.room(rule, rules[rule].get("severity", lint_registry.DEFAULT_SEVERITY[rule])):
            return
        found.append(lint_model.finding(name, line, rule, rules[rule].get("severity", lint_registry.DEFAULT_SEVERITY[rule]), detail, kind, text=raw))

    scan(bounded(text), add, on, ledger, (rules or {}).get("_online"))
    if cap.full:
        lint_cap.mark(cut, name)
    return lint_model.seal(found)
