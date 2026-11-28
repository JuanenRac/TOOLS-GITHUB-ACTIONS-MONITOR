#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The one shape of a finding of the workflow linter. Every rule builds its findings here:

  file, line, end_line   where it is (lines start at 1; `end_line` >= `line`)
  rule, category         which rule and what it is about (`lint_registry`)
  severity, confidence   how serious it would be (info/warn/bad) and how sure the linter is (low/medium/high): two different things
  detail, kind           what the rule names and, for some rules, the class of what was matched
  snippet                the line of the file, shortened; EMPTY whenever the line could hold a secret
  fingerprint            "<recipe>:<32 hex>": the same finding keeps it when the file is edited elsewhere. It identifies a finding inside ONE repository (key it by repository and fingerprint)

Recipe "1" of the fingerprint: the first 32 hex characters of the SHA-256 of recipe, rule, path, anchor and occurrence, joined with U+001F. The path is the one under `.github/workflows/`. The anchor is
what the finding is about, never its line number: the action without its ref for the rules about `uses:`, what the rule names (`detail`) for a secret, a job or a whole file, and otherwise the line without
comment and extra spaces (the extract, so its first 197 characters). A line that could hold a secret is never hashed. The occurrence counts equal anchors from the top. A change of any of this is a NEW recipe number, never a silent change of "1".
"""
import hashlib
import re

from github_actions_monitor.security import lint_registry, redactor

MAX_SNIPPET = 200
FINGERPRINT_RECIPE = "1"
USES_ANCHORED = ("unpinned_uses", "own_action_main", "archived_action")      # about the action, whatever its ref says today
DETAIL_ANCHORED = ("secrets_in_clear", "no_timeout", "container_input_name")
COMMENT_RE = re.compile(r"(^|\s)#.*$")


def snippet(text, secret_like=False):
    """The line as it can be shown, or "" when it may carry a secret (`secret_like`: the caller's own patterns matched) or the redactor would change it. Never a masked secret: nothing at all."""
    line = str(text or "").strip()
    if secret_like or not line or redactor.redact(line) != line:
        return ""
    return line if len(line) <= MAX_SNIPPET else line[:MAX_SNIPPET - 3] + "..."


def _path(file):
    name = str(file).replace("\\", "/")
    marker = ".github/workflows/"
    return name.split(marker, 1)[1] if marker in name else name


def _anchor(item):
    if item["rule"] in USES_ANCHORED:
        return str(item["detail"]).split("@", 1)[0].lower()
    if item["rule"] in DETAIL_ANCHORED or not item["snippet"]:      # an empty extract: the whole file, or a line that must not be hashed
        return str(item["detail"])
    return " ".join(COMMENT_RE.sub("", item["snippet"]).split())


def fingerprint(rule, file, anchor, occurrence=0):
    text = "\x1f".join((FINGERPRINT_RECIPE, rule, _path(file), anchor, str(occurrence)))
    return FINGERPRINT_RECIPE + ":" + hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:32]


def seal(findings):
    """Gives every finding of ONE file (or of one run over several) its fingerprint, in place; returns the list."""
    seen = {}
    for item in sorted(findings, key=lambda f: (f["file"], f["line"])):
        key = (item["rule"], item["file"], _anchor(item))
        seen[key] = seen.get(key, -1) + 1
        item["fingerprint"] = fingerprint(item["rule"], item["file"], key[2], seen[key])
    return findings


def finding(file, line, rule, severity, detail="", kind="", end_line=None, text="", secret_like=False):
    return {"file": file, "line": line, "end_line": max(line, end_line or line), "rule": rule, "category": lint_registry.category(rule), "severity": severity,
            "confidence": lint_registry.confidence(rule, kind), "detail": detail, "kind": kind,
            "snippet": "" if rule == "secrets_in_clear" else snippet(text, secret_like)}
