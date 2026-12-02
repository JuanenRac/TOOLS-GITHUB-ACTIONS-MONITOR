#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rules in groups (their categories in the registry), the choice by group and the breakdown of a result by group. The score of a group starts at 100 and loses COST for each finding."""
from github_actions_monitor.security import lint_registry

GROUPS = lint_registry.CATEGORIES
COST = {"bad": 20, "warn": 5, "info": 0}


def rules_of(group):
    return tuple(name for name, rule in lint_registry.RULES.items() if rule["category"] == group)


def choose(findings, only=(), skip=(), never=()):
    return [f for f in findings if f["rule"] in never or ((not only or f["category"] in only) and f["category"] not in skip)]


def breakdown(findings):
    """{group: {"bad", "warn", "info", "score"}} for every group, in the order of the registry."""
    out = {g: {"bad": 0, "warn": 0, "info": 0, "score": 100} for g in GROUPS}
    for f in findings:
        row = out[f["category"]]
        row[f["severity"]] += 1
        row["score"] = max(0, row["score"] - COST[f["severity"]])
    return out
