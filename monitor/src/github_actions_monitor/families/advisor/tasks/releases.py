# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Releases (panel A5): repositories due for a release and signatures that wait."""
from github_actions_monitor.families.advisor import tasks

PANELS = ("a5",)
QUESTION = "These repositories wait for a release or for a signature. Say which to do first and why, and what to check before publishing."


def findings(ctx):
    a5, out = ((ctx["snapshot"] or {}).get("a5")) or {}, []
    for c in a5.get("candidates") or []:
        age = c.get("age_days")
        out.append(tasks.finding("a5", "candidate", c.get("repo"), f"{c.get('entries')} changelog entries since the last release" + (f", {age} days old" if age is not None else "") + (f" ({c['note']})" if c.get("note") else ""), level="info"))
    for g in a5.get("pending_sign") or []:
        out.append(tasks.finding("a5", "pending_sign", g.get("repo"), f"signature pending for {int(g.get('hours') or 0)} h", g.get("url")))
    return out
