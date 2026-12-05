# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Less noise in the first panel of the Sentinel (A1), without hiding anything.

  * `ci.stuck.congestion_repos` (5; 0 = off): when runs of at least that many repositories wait in the queue at the same time, GitHub Actions itself is saturated. The panel and the
    alerts say it ONCE ("N runs wait in M repositories") at the level "watch", and the runs stay listed in the data of the panel. A run that has waited more than `ci.stuck.congestion_max_minutes`
    (120; 0 = no limit), or whose runner is offline or does not exist, is never part of it: it stays an alert of its own.
  * `ci.stuck.side_run_issues` (on): an open issue "<workflow> failed" that an attempt on a side branch started by hand (event `workflow_dispatch`, a branch that is not the default one) opened is
    shown as information ("watch"), not as a failed build. `ci.stuck.side_run_window_minutes` (120) is how long before the issue such a run may have started.
Nothing is closed, nothing is written to GitHub: a row only changes its level and says why."""
from datetime import datetime, timezone

QUEUED = ("queued", "waiting", "pending", "requested")


def _time(text):
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) if text else None
    except (TypeError, ValueError):
        return None


def _crowded(run, max_minutes):
    """True when this waiting run can be explained by a busy queue: it waits for a runner that exists and has not waited longer than `max_minutes` (0 = no limit)."""
    if run.get("status") not in QUEUED or run.get("reason") in ("runner_down", "no_runner"):
        return False
    return not max_minutes or int(run.get("seconds") or 0) <= max_minutes * 60


def congestion(stuck, min_repos, max_minutes=0):
    """None, or {"runs", "repos", "oldest_minutes", "names"} when the runs that wait in the queue belong to at least `min_repos` repositories."""
    if not isinstance(min_repos, int) or min_repos <= 0:
        return None
    queued = [r for r in stuck or [] if _crowded(r, max_minutes)]
    repos = sorted({str(r.get("repo")) for r in queued})
    if len(repos) < min_repos:
        return None
    return {"runs": len(queued), "repos": len(repos), "oldest_minutes": max(int(r.get("seconds") or 0) for r in queued) // 60, "names": repos[:20]}


def mark_congested(stuck, info, max_minutes=0):
    """The runs of a congestion carry `congested: True` (a copy; the list is not changed)."""
    return [{**r, "congested": True} if info and _crowded(r, max_minutes) else dict(r) for r in stuck or []]


def side_run_issues(issues, runs_by_repo, branches, window_minutes, workflow_in_title, issue_run):
    """The (repo, number) of the open issues whose failing run was a manual attempt on a side branch. `workflow_in_title(run, title)` and `issue_run` (a regex of a run id in a title) come from surface.py."""
    found = set()
    for issue in issues or []:
        repo, created = issue.get("repo"), _time(issue.get("created"))
        title = issue.get("title") or ""
        default = (branches or {}).get(repo) or "main"
        match = issue_run.search(title)
        runs = (runs_by_repo or {}).get(repo) or []
        if match:
            rid = int(match.group(1) or match.group(2))
            near = [r for r in runs if r.get("id") == rid]
        else:
            near = [r for r in runs if r.get("status") == "completed" and r.get("conclusion") == "failure" and workflow_in_title(r, title)]
            if created:
                near = [r for r in near if _time(r.get("started")) and 0 <= (created - _time(r.get("started"))).total_seconds() <= window_minutes * 60]
        if near and all(r.get("event") == "workflow_dispatch" and r.get("branch") not in (None, default) for r in near):
            found.add((repo, issue.get("number")))
    return found
