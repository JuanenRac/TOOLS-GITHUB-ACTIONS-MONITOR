#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Which of the findings of the linter are shown. Nothing is chosen by default: without a choice every finding of the enabled rules is shown. Pure data, no I/O.

  sensitivity     auditor (everything), pedantic (leaves out what the linter is not sure of: confidence low), regular (also leaves out what only informs)
  min_confidence  low, medium or high"""
from github_actions_monitor.security import lint_registry

SENSITIVITIES = ("auditor", "pedantic", "regular")
_FLOOR = {"auditor": ("low", "info"), "pedantic": ("medium", "info"), "regular": ("medium", "warn")}


def shown(findings, choice, keep=()):
    """The findings that pass `choice` = {"sensitivity", "min_confidence"} (None = all). A rule in `keep` is always shown."""
    if not choice:
        return findings
    confidence, severity = _FLOOR.get(choice.get("sensitivity"), _FLOOR["auditor"])
    ranks = lint_registry.CONFIDENCES
    least = max(ranks.index(confidence), ranks.index(choice.get("min_confidence") if choice.get("min_confidence") in ranks else "low"))
    return [f for f in findings if f["rule"] in keep or (ranks.index(f["confidence"]) >= least and lint_registry.SEVERITIES.index(f["severity"]) >= lint_registry.SEVERITIES.index(severity))]
