# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Security alerts (panel A3 and the security sentinel): what kind, how grave, likely false positive or real, what to fix. Nothing is ever dismissed."""
from github_actions_monitor.families.advisor import tasks

PANELS = ("a3", "security")
QUESTION = ("These are security findings of repositories. Say whether each is likely real, likely a false positive or cannot be told from this data, how urgent it is and the concrete fix. "
            "Never advise dismissing an alert without a person reading the code.")


def findings(ctx):
    out = []
    codeql = (((ctx["snapshot"] or {}).get("a3") or {}).get("codeql")) or []
    for alert in codeql:
        high = str(alert.get("severity") or "").lower() in ("critical", "high")
        rule = alert.get("rule") or alert.get("rule_id") or "?"
        out.append(tasks.finding("a3", "codeql", alert.get("repo"), f"CodeQL {alert.get('severity')}: {rule} in {alert.get('path') or alert.get('file')}:{alert.get('line')}", alert.get("url"),
                                 "bad" if high else "warn", [f"rule {rule}", f"file {alert.get('path') or alert.get('file')} line {alert.get('line')}"]))
    for row in (((ctx["snapshot"] or {}).get("a3") or {}).get("rows")) or []:
        if row.get("secret"):
            out.append(tasks.finding("a3", "secret", row.get("repo"), f"{row['secret']} secret scanning alert(s)", level="bad"))
        if row.get("dependabot"):
            out.append(tasks.finding("a3", "dependabot", row.get("repo"), f"{row['dependabot']} Dependabot alert(s), by severity: {row.get('sev') or {}}",
                                     level="bad" if any((row.get("sev") or {}).get(k) for k in ("critical", "high")) else "warn"))
    out += [tasks.from_alert("security", a) for a in tasks.alerts(ctx, "security")]
    return out
