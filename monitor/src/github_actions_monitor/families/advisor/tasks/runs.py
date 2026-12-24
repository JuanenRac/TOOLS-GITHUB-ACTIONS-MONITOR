# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Stuck builds (panel A1). The red runs of A2 are analysed by the triage, one by one, with their logs."""
from github_actions_monitor.families.advisor import tasks

PANELS = ("a1",)
QUESTION = "These builds are stuck or wait. Say the most likely cause (runner, concurrency group, a step waiting for input, a saturated platform) and what to do."


def findings(ctx):
    out = []
    for row in tasks.rows(ctx, "a1"):
        kind = "congestion" if row["key"] == "congestion" else ("issue" if row["key"].startswith("issue:") else "stuck")
        out.append(tasks.finding("a1", kind, row["repo"], row["text"], row["url"], tasks.level_of(row["level"])))
    return out
