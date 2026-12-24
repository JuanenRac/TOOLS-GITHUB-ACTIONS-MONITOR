# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The health of the monitor itself: origins that keep failing and sentinels that could not read something. A monitor that cannot look shows nothing red, so it is said."""
from github_actions_monitor.families.advisor import tasks

PANELS = ("monitor",)
QUESTION = "These are failures of the monitor itself. Say what they mean for what the person sees, the likely cause and what to check."
MIN_TIMES = 5


def findings(ctx):
    out = []
    for origin, data in sorted((ctx["degraded"] or {}).items()):
        if data["count"] >= MIN_TIMES:
            out.append(tasks.finding("monitor", "degraded", origin, f"{data['count']} failures, last: {data['kind']} {data['text']}", level="warn", facts=[data["where"]] if data["where"] else []))
    for name, report in sorted((ctx["sentinels"] or {}).items()):
        status = report.get("status") or {}
        errors = status.get("errors") or []
        if errors:
            first = errors[0] if isinstance(errors[0], dict) else {"message": errors[0]}
            out.append(tasks.finding("monitor", "sentinel_errors", name, f"{len(errors)} part(s) not read, for example {first.get('section', '')}: {first.get('message', '')}"))
    return out
