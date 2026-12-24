# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Hygiene and everything else that is configuration (panels A6, A9, A10, A11, A13 and the delivery and supply sentinels): the same problem in many repositories is one finding to fix once."""
import re

from github_actions_monitor.families.advisor import tasks

PANELS = ("a6", "a9", "a10", "a11", "a13", "delivery", "supply")
QUESTION = "These are hygiene findings, the same problem in several repositories. Say how much it really matters, whether it can be ignored, and how to fix it once for all of them."


def findings(ctx):
    snap, out = ctx["snapshot"] or {}, []
    for row in ((snap.get("a6") or {}).get("rows")) or []:
        for p in row.get("problems") or []:
            code = re.sub(r"[^a-z0-9_]", "", str(p.get("code") or "").lower()) or "other"
            out.append(tasks.finding("a6", code, row.get("repo"), p.get("text"), level="warn" if code in ("sha", "allowed", "ruleset") else "info"))
    for row in ((snap.get("lint") or {}).get("rows")) or []:
        out.append(tasks.finding("a13", "lint:" + str(row.get("rule")), row.get("repo"), f"{row.get('file')}:{row.get('line')} {row.get('rule')}", level="bad" if row.get("severity") == "bad" else "warn"))
    for panel, kind in (("a9", "board"), ("a10", "a10"), ("a11", "health")):
        for row in tasks.rows(ctx, panel):
            out.append(tasks.finding(panel, kind, row["repo"], row["text"], row["url"], "info"))
    for name in ("delivery", "supply"):
        out += [tasks.from_alert(name, a) for a in tasks.alerts(ctx, name)]
    return out
