#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The one shape of a finding of the workflow linter. Every rule builds its findings here:

  file, line, end_line   where it is (lines start at 1; `end_line` >= `line`)
  rule, category         which rule and what it is about (`lint_registry`)
  severity, confidence   how serious it would be (info/warn/bad) and how sure the linter is (low/medium/high): two different things
  detail, kind           what the rule names and, for some rules, the class of what was matched
  snippet                the line of the file, shortened; EMPTY whenever the line could hold a secret
"""
from github_actions_monitor.security import lint_registry, redactor

MAX_SNIPPET = 200


def snippet(text, secret_like=False):
    """The line as it can be shown, or "" when it may carry a secret (`secret_like`: the caller's own patterns matched) or the redactor would change it. Never a masked secret: nothing at all."""
    line = str(text or "").strip()
    if secret_like or not line or redactor.redact(line) != line:
        return ""
    return line if len(line) <= MAX_SNIPPET else line[:MAX_SNIPPET - 3] + "..."


def finding(file, line, rule, severity, detail="", kind="", end_line=None, text="", secret_like=False):
    return {"file": file, "line": line, "end_line": max(line, end_line or line), "rule": rule, "category": lint_registry.category(rule), "severity": severity,
            "confidence": lint_registry.confidence(rule, kind), "detail": detail, "kind": kind,
            "snippet": "" if rule == "secrets_in_clear" else snippet(text, secret_like)}
