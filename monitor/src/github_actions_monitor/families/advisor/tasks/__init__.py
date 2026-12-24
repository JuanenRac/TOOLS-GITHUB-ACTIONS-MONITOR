# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""One module for each kind of work of the advisor. A module says which panels it reads (`PANELS`), turns what the monitor already has into findings (`findings(ctx)`), and says what to ask a model about a group
of them (`QUESTION`). The rules are the module itself: the `kind` of a finding selects the text that says what to do (ui.advisor.do.<kind>), with no model.

A finding is {"panel", "kind", "repo", "text", "url", "level": "bad" | "warn" | "info", "facts": [str]}. `ctx` is {"panels": {id: panel}, "snapshot", "analytics", "sentinels", "degraded"}."""


def finding(panel, kind, repo, text, url="", level="warn", facts=()):
    return {"panel": panel, "kind": kind, "repo": str(repo or ""), "text": " ".join(str(text or "").split())[:300], "url": str(url or ""), "level": level, "facts": [str(f)[:200] for f in facts][:6]}


def rows(ctx, panel):
    return (ctx["panels"].get(panel) or {}).get("rows") or []


def level_of(value):
    return "bad" if value in ("bad", "error", "critical") else ("info" if value == "info" else "warn")


def alerts(ctx, name):
    return (ctx["sentinels"].get(name) or {}).get("alerts") or []


def from_alert(panel, alert, facts=()):
    details = alert.get("details") or {}
    return finding(panel, alert.get("code") or "other", alert.get("repo"), alert.get("title"), details.get("url"), level_of(alert.get("level")), facts)


def modules():
    from github_actions_monitor.families.advisor.tasks import health, hygiene, releases, reviews, runs, security, speed, usage
    return (security, health, usage, runs, reviews, releases, speed, hygiene)
