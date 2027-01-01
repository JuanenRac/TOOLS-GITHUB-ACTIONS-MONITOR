# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The panels of the Sentinel tab (A1..A13 and the second sentinel) as DATA, for whoever is not looking at the page: an AI tool, the brief, the feed, the command line.

The level of each panel is the one the sentinel already computes (`snapshot["aN"]["level"]`, the page shows the same word); this module adds the short summary line and the rows somebody has
to act on, each with its repository and a link, so that the page, the endpoint `GET /api/sentinel/panels`, the brief and the feed all say the same thing.

  panels(snapshot, t, analytics=None, collab=None, owner="")   [{"id", "title", "level", "summary", "rows": [{"repo", "text", "url", "level", "key"}]}]
  alert_rows(panels)                                           the rows that become alerts of the feed: level "bad" -> real, level "warn" -> watch
  brief_section(panels)                                        the Markdown block "Sentinel panels"

A panel at level "bad" is "act now", "warn" is "keep an eye on it", "ok" / "info" / "unknown" need nothing from a person.
"""
import re

ORDER = ("a1", "a2", "a3", "a4", "a5", "a6", "a7", "a8", "a9", "a10", "a11", "a12", "a13", "collab")
MAX_ROWS = 40
_HIGH = ("critical", "high")


def _text(value, limit=200):
    text = re.sub(r"\s+", " ", str(value if value is not None else "")).strip()
    return text[:limit]


def _row(repo, text, url="", level="warn", key="", ref=None, read_at=None):
    """`ref` is the stable identity of the repo column when that column is a translated title (the A10 sections): the id of the alert is made from it and never from the words shown."""
    return {"repo": _text(repo, 120), "text": _text(text, 420 if key == "hygiene" else 200), "url": _text(url, 300), "level": level, "key": _text(key or text, 160), "ref": _text(repo if ref is None else ref, 120), **({"read_at": _text(read_at, 24)} if read_at else {})}      # read_at: when the figure of this card was last read (never in the brief: it would change its hash at every reading)


def _gh(owner, repo, tail=""):
    return f"https://github.com/{owner}/{repo}{tail}" if owner and repo else ""


def _a1(s, owner, t):
    rows = [_row(r.get("repo"), f"{r.get('name')} {r.get('status')} {int(r.get('seconds') or 0) // 60} min", r.get("url"), "bad", f"stuck:{r.get('name')}") for r in s.get("stuck") or [] if not r.get("congested")]
    jam = s.get("congestion")
    if jam:      # one row for the whole queue, at the level "watch": GitHub Actions is saturated, it is not a build that failed
        rows.append(_row("GitHub Actions", t("ui.a1_congestion", runs=jam.get("runs"), repos=jam.get("repos"), minutes=jam.get("oldest_minutes")), "", "warn", "congestion", ref="congestion"))
    rows += [_row(i.get("repo"), f"#{i.get('number')} {i.get('title')}" + (" - " + t("ui.a1_side_run") if i.get("side_run") else ""), i.get("url"), "warn" if i.get("side_run") else "bad", f"issue:{i.get('number')}") for i in s.get("issues") or []]
    return rows, t("ui.sc_findings", n=len(rows)) if rows else t("ui.sc_none")


def _a2(s, owner, t):
    rows = [_row(r.get("repo"), f"{r.get('workflow')}: {r.get('conclusion')} x{r.get('streak')}", r.get("url"), "bad", f"red:{r.get('workflow')}") for r in s.get("red") or []]
    if not rows and not s.get("workflows_checked"):      # right after a start nothing has been read: that is not "0 red of 0"
        return rows, t("ui.loading")
    text = t("ui.a2_count", n=len(rows), w=s.get("workflows_checked", 0))
    if s.get("level") == "unknown":      # a verdict that is not green says what keeps it from being one
        for key, items in (("ui.a2_unchecked", s.get("unchecked")), ("ui.a2_inconclusive", s.get("inconclusive_workflows") or s.get("inconclusive"))):
            if items:
                text += t(key, n=len(items), list=", ".join(str(i) for i in items[:6]) + ("..." if len(items) > 6 else ""))
    return rows, text


def _a3(s, owner, t):
    rows = []
    for r in s.get("rows") or []:
        sev = r.get("sev") or {}
        high = sum(int(sev.get(k, 0) or 0) for k in _HIGH)
        secrets = r.get("secret") or 0
        if not (r.get("codeql") or r.get("dependabot") or secrets):
            continue
        detail = f"CodeQL {r.get('codeql') if r.get('codeql') is not None else '-'} · Dependabot {r.get('dependabot') or 0} · " + t("ui.th_secrets") + f" {secrets}"
        if high:
            detail += " · " + ", ".join(f"{k} {sev[k]}" for k in _HIGH if sev.get(k))
        if r.get("stale") and r.get("read_at"):      # the time of that reading, not an age: the text of the alert does not change until the repository is read again
            detail += " · " + t("ui.a3_stale", time=str(r["read_at"])[:16].replace("T", " ") + " UTC")
        rows.append(_row(r.get("repo"), detail, _gh(owner, r.get("repo"), "/security"), "bad" if (high or secrets) else "warn", "security", read_at=r.get("read_at")))
    for a in (s.get("codeql") or [])[:MAX_ROWS]:
        if str(a.get("severity") or "").lower() in _HIGH:
            rows.append(_row(a.get("repo"), f"CodeQL {a.get('severity')}: {a.get('rule') or a.get('rule_id') or ''} {a.get('file') or a.get('path') or ''}", a.get("url"), "bad", f"codeql:{a.get('rule') or a.get('rule_id')}:{a.get('file') or a.get('path')}"))
    return rows, t("ui.a3_summary", c=s.get("codeql_total", 0), d=s.get("dependabot_total", 0), s=s.get("secret_total", 0))


def _a4(s, owner, t):
    rows = [_row(p.get("repo"), f"#{p.get('number', p.get('num'))} {p.get('title')}" + (" (major)" if p.get("major") else "") + (" (conflict)" if p.get("conflict") else ""), p.get("url"), "warn", f"pr:{p.get('number', p.get('num'))}")
            for p in s.get("dependabot") or [] if p.get("major") or p.get("conflict")]
    return rows, t("ui.sc_open", n=len(s.get("dependabot") or []))


def _a5(s, owner, t):
    rows = [_row(c.get("repo"), f"{c.get('entries')} entries since the last release" + (f" ({c['note']})" if c.get("note") else ""), "", "warn", "candidate") for c in s.get("candidates") or []]
    rows += [_row(g.get("repo"), f"signature pending for {int(g.get('hours') or 0)} h", g.get("url"), "warn", "pending_sign") for g in s.get("pending_sign") or []]
    return rows, t("ui.sc_a5", c=len(s.get("candidates") or []), g=len(s.get("green_unreleased") or []))


def _a6(s, owner, t):
    def fix(r):      # the card of a repository that does not require pinning to a full commit carries the exact call and says that changing it is the decision of the owner
        return (" - " + t("ui.a6_sha_fix", owner=owner or "OWNER", repo=r.get("repo"))) if any(p.get("code") == "sha" for p in r.get("problems") or []) else ""
    rows = [_row(r.get("repo"), "; ".join(p.get("text", "") for p in r.get("problems") or []) + fix(r), "", "warn", "hygiene", read_at=r.get("read_at")) for r in s.get("rows") or [] if r.get("problems")]
    return rows, t("ui.sc_violations", n=len(rows))


def _a7(s, owner, t):
    rows = [_row(b.get("ecosystem"), f"{b.get('used')} / {b.get('limit')} min ({b.get('period')})", "", "bad" if b.get("level") == "over" else "warn", "budget") for b in s.get("budget") or [] if b.get("level") != "ok"]
    return rows, t("ui.sc_a7", n=("≥" if s.get("partial24") else "") + str(s.get("total24", 0)))


def _a8(s, owner, t):
    return [], " · ".join(sorted((s.get("audits") or {}).keys()))


def _a9(s, owner, t):
    boards = s.get("boards") or []
    rows = [_row(b.get("name") or b.get("title") or b.get("repo") or "", "; ".join(str(p) for p in b.get("problems") or []), b.get("url"), "warn", "board") for b in boards if b.get("problems")]
    return rows, t("ui.sc_a9", n=len(rows), m=len(boards))


def _a10(s, owner, t):
    rows = []
    sections = s.get("sections") or []
    for sec in sections:
        if sec.get("level") in ("bad", "warn") and sec.get("count"):
            cells = [" ".join(str(c) for c in r if c not in (None, "")) if isinstance(r, (list, tuple)) else str(r) for r in (sec.get("rows") or [])[:5]]
            rows.append(_row(sec.get("title") or sec.get("key"), f"{sec.get('count')}: " + " | ".join(cells), "", sec.get("level"), f"a10:{sec.get('key')}", ref=sec.get("key")))
    return rows, t("ui.sc_a10", n=len([x for x in sections if x.get("count") and x.get("level") in ("bad", "warn")]), m=len(sections))


def _a11(s, owner, t):
    rows = [_row(h.get("ecosystem"), f"health {h.get('score')}", "", "warn", "health") for h in s.get("low_health") or []]
    return rows, t("ui.sc_a11", n=s.get("ready", 0), m=s.get("behind", 0))


def _a12(s, owner, t):
    rows = [_row(r.get("repo"), f"{r.get('workflow') or r.get('name')} is slower than usual", "", "warn", f"slow:{r.get('workflow') or r.get('name')}") for r in (s or {}).get("slower") or []]
    summary = t("ui.sc_a12", n=len((s or {}).get("duration") or []), m=len((s or {}).get("flaky") or []))
    saved = (s or {}).get("time_saved") or {}
    if saved.get("enabled"):      # an estimate, said as one: the minutes only when the person noted how long the tasks took without the monitor
        summary += " · " + (t("ui.sc_ts", m=saved["saved_minutes_week"]) if saved.get("saved_minutes_week") is not None else t("ui.sc_ts_none"))
    return rows, summary


def _a13(s, owner, t):
    rows = [_row(r.get("repo"), f"{r.get('file')}:{r.get('line')} {r.get('rule')}", "", "bad" if r.get("severity") == "bad" else "warn", f"lint:{r.get('rule')}:{r.get('file')}") for r in (s or {}).get("rows") or []][:MAX_ROWS]
    summary = (s or {}).get("summary") or {}
    if not (s or {}).get("enabled"):
        return rows, ""
    from github_actions_monitor.integrations import remote_workflows
    return rows, (t("ui.sc_a13", n=summary.get("findings", 0), m=summary.get("repos", 0)) + " " + remote_workflows.coverage_text((s or {}).get("coverage"), t)).strip()


def _collab(alerts, owner, t):
    rows = [_row(a.get("repo"), a.get("title") or a.get("code"), (a.get("details") or {}).get("url"), "bad" if a.get("level") in ("bad", "error") else "warn", f"collab:{a.get('id')}") for a in alerts or []][:MAX_ROWS]
    return rows, t("ui.collab_count", n=len(alerts or []), m=0)


def _level_a12(analytics):
    if not analytics or analytics.get("enabled") is False:
        return "unknown"
    return "warn" if analytics.get("slower") else ("ok" if analytics.get("duration") else "unknown")


def _level_a13(lint):
    if not lint or not lint.get("enabled"):
        return "unknown"
    summary = lint.get("summary") or {}
    return "bad" if summary.get("bad") else ("warn" if summary.get("warn") else "ok")


def panels(snapshot, t, analytics=None, collab=None, owner=""):
    """The panels of one snapshot of the sentinel, in the order of the page. `t` translates ("ui.a3_title"...); `analytics` is the summary of A12, `collab` the list of alerts of the second sentinel."""
    s = snapshot or {}
    if s.get("enabled") is False or not s:
        return []
    builders = {"a1": (_a1, s.get("a1")), "a2": (_a2, s.get("a2")), "a3": (_a3, s.get("a3")), "a4": (_a4, s.get("a4")), "a5": (_a5, s.get("a5")), "a6": (_a6, s.get("a6")), "a7": (_a7, s.get("a7")),
                "a8": (_a8, s.get("a8")), "a9": (_a9, s.get("a9")), "a10": (_a10, s.get("a10")), "a11": (_a11, s.get("a11")), "a12": (_a12, analytics), "a13": (_a13, s.get("lint"))}
    out = []
    for key in ORDER:
        if key == "collab":
            rows, summary = _collab(collab, owner, t)
            level = "bad" if any(r["level"] == "bad" for r in rows) else ("warn" if rows else ("ok" if collab is not None else "unknown"))
            out.append(_panel(key, t("ui.collab_title"), level, summary, rows))
            continue
        build, data = builders[key]
        rows, summary = build(data or {}, owner, t) if key not in ("a12", "a13") else build(data, owner, t)
        if key == "a1" and (s.get("a2") or {}).get("workflows_checked"):
            red = {r.get("repo") for r in s["a2"].get("red") or []}
            for row in rows:      # a manual build on another branch also opens its issue: without a red on the default branch it is something to watch
                if row["key"].startswith("issue:") and row["repo"] not in red:
                    row["level"] = "warn"
        if key == "a12":
            level = _level_a12(analytics)
        elif key == "a13":
            level = _level_a13(s.get("lint"))
        else:
            level = (data or {}).get("level") or "unknown"
            if key == "a2" and not rows and not (data or {}).get("workflows_checked"):
                level = "unknown"
        out.append(_panel(key, t(f"ui.{key}_title"), level, summary, rows))
    return out


def _panel(key, title, level, summary, rows):
    """The panel with its MAX_ROWS worst rows; the others travel in `rest` (the alerts are made from all of them) and are counted in `more`."""
    rank = {"bad": 0, "warn": 1}
    if len(rows) > MAX_ROWS:
        rows = sorted(rows, key=lambda r: rank.get(r["level"], 2))
    panel = {"id": key, "title": title, "level": level, "summary": _text(summary), "rows": rows[:MAX_ROWS]}
    if len(rows) > MAX_ROWS:
        panel.update(rest=rows[MAX_ROWS:], more=len(rows) - MAX_ROWS)
    return panel


def alert_rows(panel_list):
    """The rows that have to reach the feed as alerts: those of a panel at level "bad" (real) or "warn" (watch); the row keeps its own level when it is lower than the panel's."""
    out = []
    for panel in panel_list:
        if panel["level"] not in ("bad", "warn") or panel["id"] == "a2":      # A2 is the red workflows: they are already alerts of their own
            continue
        every = panel["rows"] + panel.get("rest", [])
        rows = _one_per_repo(every) if panel["id"] == "a3" else _together(every) if panel["id"] == "a12" else every
        for row in rows:
            if _only_informs(panel["id"], row):
                continue
            level = "bad" if (panel["level"] == "bad" and row["level"] == "bad") else "warn"
            out.append({"repo": row["repo"] or panel["id"].upper(), "workflow": f"{panel['title']} [{row['key']}]", "conclusion": "panel", "streak": 1, "since": None,
                        "url": row["url"], "panel": panel["id"], "level": level, "detail": row["text"], "title": panel["title"],
                        "ident_repo": row.get("ref") or row["repo"] or panel["id"].upper(), "ident_workflow": f"{panel['id']}[{row['key']}]"})      # the id never depends on the language of the title
    return out


def _only_informs(panel, row):
    """Rows that stay on the panel and never open an alert: candidates for a release, the state of the project boards and the sections of A10 that are not a fault."""
    return (panel == "a5" and row["key"] == "candidate") or panel == "a9" or (panel == "a10" and row["level"] != "bad")


def _together(rows):
    """Several slow workflows are one alert that names them, whose id does not change when the list does."""
    if len(rows) < 2:
        return rows
    return [dict(rows[0], repo="", ref=None, key="slow", text="; ".join(f"{r['repo']}: {r['text']}" for r in rows)[:600])]


def _one_per_repo(rows):
    """The security panel names a repository once for its counts and once for each grave CodeQL finding: one alert per repository, with the findings inside it."""
    found = {row["repo"]: dict(row) for row in rows if row["key"] == "security"}
    rest = []
    for row in rows:
        if row["key"] == "security":
            continue
        main = found.get(row["repo"])
        if main is None or not row["key"].startswith("codeql:"):
            rest.append(row)
            continue
        main["text"] = f"{main['text']} | {row['text']}"[:600]
        if row["level"] == "bad":
            main["level"] = "bad"
    return list(found.values()) + rest


def brief_section(panel_list):
    """Markdown for the brief: one line per panel (id, title, level, summary) and, under each panel that needs something, its rows."""
    lines = ["## Sentinel panels", ""]
    for panel in panel_list:
        ident, title = panel['id'].upper(), panel['title']
        name = title if str(title).startswith(ident + " ") else f"{ident} {title}"      # the title of a panel already carries its number ("A2 · Red CI"): it was written twice
        lines.append(f"- {name}: {panel['level']}" + (f" - {panel['summary']}" if panel["summary"] else ""))
        if panel["level"] in ("bad", "warn"):
            rank = {"bad": 0, "warn": 1}
            for row in sorted(panel["rows"], key=lambda r: rank.get(r["level"], 2))[:12]:
                lines.append(f"  - [{row['level']}] {row['repo']}: {row['text']}" + (f" {row['url']}" if row["url"] else ""))
            left = max(0, len(panel["rows"]) - 12) + panel.get("more", 0)
            if left:
                lines.append(f"  - and {left} more (see the panel)")
    return "\n".join(lines) + "\n"
