#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The registry of the rules of the workflow linter: everything that is known about a rule, in one place, so the engine, the settings and every output say the same. Pure data, no I/O.

The title and the way to fix a rule are translated texts: `lint.rule.<rule>` and `lint.fix.<rule>`. A new rule is added here (and its two texts in the eight languages) and nowhere else."""

CATEGORIES = ("supply_chain", "permissions", "secrets", "injection", "triggers", "reliability", "maintenance")
CONFIDENCES = ("low", "medium", "high")      # how likely the finding is right; independent of how serious it would be (the severity)


DOCS = "https://docs.github.com/en/actions/"
HARDENING = DOCS + "security-for-github-actions/security-guides/security-hardening-for-github-actions"
SYNTAX = DOCS + "writing-workflows/workflow-syntax-for-github-actions"
SEVERITIES = ("info", "warn", "bad")


def _rule(category, severity, confidence, reference, optional=False, kinds=None, fixed_severity=False):
    """`optional` = off until the person switches it on. `kinds` = {class of the finding: confidence} for the rules whose certainty depends on what was matched. `fixed_severity` = it only informs."""
    return {"category": category, "severity": severity, "confidence": confidence, "reference": reference, "optional": optional, "kinds": dict(kinds or {}), "fixed_severity": fixed_severity}


RULES = {      # the order is the one of the settings screen
    "unpinned_uses": _rule("supply_chain", "warn", "high", HARDENING + "#using-third-party-actions"),
    "permissions": _rule("permissions", "warn", "high", SYNTAX + "#permissions"),
    "secrets_in_clear": _rule("secrets", "bad", "medium", HARDENING + "#using-secrets", kinds={"known_pattern": "high", "high_entropy": "medium", "unknown_value": "low", "filler": "low"}),
    "injection": _rule("injection", "warn", "high", HARDENING + "#understanding-the-risk-of-script-injections"),
    "pr_target": _rule("triggers", "bad", "medium", DOCS + "writing-workflows/choosing-when-your-workflow-runs/events-that-trigger-workflows#pull_request_target"),      # the checkout is found by looking at the lines that follow it
    "no_timeout": _rule("reliability", "warn", "high", SYNTAX + "#jobsjob_idtimeout-minutes", optional=True),
    "secrets_inherit": _rule("secrets", "warn", "high", SYNTAX + "#jobsjob_idsecretsinherit", optional=True),
    "own_action_main": _rule("supply_chain", "info", "high", HARDENING + "#using-third-party-actions", optional=True),
    "permissions_top": _rule("permissions", "info", "high", SYNTAX + "#permissions", optional=True),
    "archived_action": _rule("maintenance", "info", "high", "https://docs.github.com/en/repositories/archiving-a-github-repository/archiving-repositories", optional=True, kinds={"inactive": "medium"}, fixed_severity=True),
    "container_input_name": _rule("reliability", "warn", "medium", DOCS + "sharing-automations/creating-actions/metadata-syntax-for-github-actions#inputs", optional=True),
}
NAMES = tuple(RULES)
OPTIONAL = tuple(name for name, rule in RULES.items() if rule["optional"])
DEFAULT_SEVERITY = {name: rule["severity"] for name, rule in RULES.items()}


def category(rule):
    return RULES[rule]["category"]


def confidence(rule, kind=""):
    entry = RULES[rule]
    return entry["kinds"].get(kind, entry["confidence"])


def title_key(rule):
    return "lint.rule." + rule


def fix_key(rule):
    return "lint.fix." + rule


def metadata(rule, translate=None):
    """Everything about one rule as plain data. `translate` (key -> text) adds the title and the way to fix it in the language of the reader."""
    entry = RULES[rule]
    out = {"rule": rule, "category": entry["category"], "severity": entry["severity"], "confidence": entry["confidence"], "confidence_by_kind": dict(entry["kinds"]), "optional": entry["optional"],
           "fixed_severity": entry["fixed_severity"], "reference": entry["reference"], "title_key": title_key(rule), "fix_key": fix_key(rule)}
    if translate:
        out.update(title=translate(title_key(rule)), fix=translate(fix_key(rule)))
    return out
