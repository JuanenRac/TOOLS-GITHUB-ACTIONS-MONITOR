#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The registry of the rules of the workflow linter: what each rule is about and how sure a finding of it is. One place, so every output says the same. Pure data, no I/O."""

CATEGORIES = ("supply_chain", "permissions", "secrets", "injection", "triggers", "reliability", "maintenance")
CONFIDENCES = ("low", "medium", "high")      # how likely the finding is right; independent of how serious it would be (the severity)


def _rule(category, confidence, kinds=None):
    """`kinds` = {class of the finding: confidence} for the rules whose certainty depends on what was matched."""
    return {"category": category, "confidence": confidence, "kinds": dict(kinds or {})}


RULES = {
    "unpinned_uses": _rule("supply_chain", "high"),
    "permissions": _rule("permissions", "high"),
    "secrets_in_clear": _rule("secrets", "medium", {"known_pattern": "high", "high_entropy": "medium", "unknown_value": "low", "filler": "low"}),
    "injection": _rule("injection", "high"),
    "pr_target": _rule("triggers", "medium"),      # the checkout is found by looking at the lines that follow it
    "no_timeout": _rule("reliability", "high"),
    "secrets_inherit": _rule("secrets", "high"),
    "own_action_main": _rule("supply_chain", "high"),
    "permissions_top": _rule("permissions", "high"),
    "archived_action": _rule("maintenance", "high", {"inactive": "medium"}),
    "container_input_name": _rule("reliability", "medium"),
}


def category(rule):
    return RULES[rule]["category"]


def confidence(rule, kind=""):
    entry = RULES[rule]
    return entry["kinds"].get(kind, entry["confidence"])
