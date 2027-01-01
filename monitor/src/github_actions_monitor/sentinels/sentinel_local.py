#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Sentinel (layer A) for the local GitHub Actions monitor: deterministic, read-only, no AI needed.

It runs inside actions_monitor.py (a thread of its own, slower than the run refresh) and feeds the
"Centinela" tab through /api/sentinel. Everything comes from `gh` GET calls (REST and GraphQL queries)
plus the run cache of the monitor and a few local files; nothing is written to GitHub.

  A1 stuck / failed builds          A5 releases (rule of the owner, green builds without release)
  A2 CI in red (criterion below)    A6 hygiene (ruleset, SHA pinning, labels, files, disabled schedules)
  A3 CodeQL / Dependabot / secrets  A7 consumption (minutes, API allowance)
  A4 Dependabot pull requests       A8 state of the audits and rounds (local files only)
  A9 the GitHub Roadmap boards and whether they are alive (reads only; GitHub view needs gh with read:project)

Single criterion of "red": the LAST completed run of each workflow on the default branch (cancelled,
skipped and similar runs do not count). Cost control: one GraphQL query per 15 repositories every
refresh_seconds; alert details by REST per repository only when "hot" (alerts or a recent push) every
alerts_hot_seconds, the rest every alerts_cold_seconds; hygiene every hygiene_seconds; a cap per tick and an
hourly budget (budget_per_hour) of REST calls. The last picture is kept in sentinel_cache.json so the tab
shows something at once after a restart; the daily trend lives in sentinel_history.json (60 days).
"""
from github_actions_monitor.app import degraded
import fnmatch
import importlib.util
import json
import re
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
from datetime import datetime, timedelta, timezone
from pathlib import Path

from github_actions_monitor.data_pipeline import causes
from github_actions_monitor.data_pipeline import events
from github_actions_monitor import i18n
from github_actions_monitor.cli import lint_workflows
from github_actions_monitor.integrations import action_health, remote_workflows
from github_actions_monitor.sentinels import readiness
from github_actions_monitor.delivery import mainsource
from github_actions_monitor.data_pipeline import paging
from github_actions_monitor.data_pipeline import redrule
from github_actions_monitor.data_pipeline import alert_noise
from github_actions_monitor.data_pipeline import stuckrule
from github_actions_monitor.data_pipeline import fork_ci
from github_actions_monitor.data_pipeline import trend_day
from github_actions_monitor.data_pipeline import upstream
from github_actions_monitor.data_pipeline import workflow_scope
from github_actions_monitor.sentinels import roadmap_a9
from github_actions_monitor.sentinels import ai_chain
from github_actions_monitor.sentinels import sentinel_ai
from github_actions_monitor.sentinels import sentinel_base
from github_actions_monitor.app import workspace
from github_actions_monitor.data_pipeline import ci_red
from github_actions_monitor.sentinels import signstate
from github_actions_monitor.security import sigverify
from github_actions_monitor.app import surface
from github_actions_monitor.app import toolconfig
from github_actions_monitor.tool_version import TOOL_VERSION
from github_actions_monitor.storage import state_io

from github_actions_monitor.util import paths
GITHUB_DIR = workspace.workspace_root_soft()
SIGNED_DIR = workspace.signed_dir_soft()   # local records of the signing: batches/*.json and <REPO>/release-<version>/ (optional: without it the monitor runs in reduced mode)
AUDIT_DIR = workspace.audit_dir_soft()
CACHE_FILE = paths.place("sentinel_cache.json")
HISTORY_FILE = paths.place("sentinel_history.json")
HISTORY_DAYS = 60
# One criterion of "red" (redrule.py): failure, timed_out, startup_failure. A run that waits for an approval (action_required) is its own state, not a red. Cancelled, skipped, neutral and stale say nothing.
BAD = redrule.BAD
IGNORED = ("cancelled", "skipped", "neutral", "stale")
EXCERPT_ROOM = 900      # of the input limit of a question about a build, the room kept for the lessons that go with it
BOT_ACTORS = ("dependabot[bot]", "github-actions[bot]")   # plus the owner of the repositories (toolconfig.github_owner())
RELEASE_WF = re.compile(r"(release|build|publish|package|apk|firmware|exe|dist|site|sign|deploy)", re.I)
BUMP_RE = re.compile(r"[Bb]ump\s+(?P<pkg>\S+)\s+from\s+(?P<a>\S+)\s+to\s+(?P<b>\S+)")
RENOVATE_RE = re.compile(r"[Uu]pdate\s+(?:dependency\s+)?(?P<pkg>\S+)(?:\s+(?:action|docker\s+tag|digest|image|orb))?\s+to\s+(?P<b>v?\d\S*)")      # "Update dependency x to v2.1.0", "Update actions/checkout action to v4"
DEPENDENCY_BOTS = ("dependabot", "renovate")
DEFAULT_AUDIT_FILES = {"reconciliation": "RECONCILIATION_TOTAL_*.txt", "rounds": "ROUNDS_MAP_2*.txt", "rounds_extra": "ROUNDS_MAP_EXTRA_*.txt"}   # A8: names of the files of the audit folder

SCHEDULE_DISABLE_DAYS = 60      # GitHub switches the scheduled workflows of a PUBLIC repository off after this many days without activity
DEFAULTS = {
    "audit_files": dict(DEFAULT_AUDIT_FILES),
    "enabled": True, "refresh_seconds": 900, "alerts_hot_seconds": 900, "alerts_cold_seconds": 3600,
    "hygiene_seconds": 21600, "hygiene_flawed_seconds": 1800, "recheck_on_change": True, "recheck_min_seconds": 120, "max_calls_per_tick": 70, "budget_per_hour": 600, "workers": 8, "deadline_s": 30,
    "trend_green_pct": 90, "trend_health": 70, "trend_quota_pct": 80,      # the lines of the daily trend: share of green workflows and health below which the line is crossed, share of the API quota above which it is
    "candidate_days": 2.0, "schedule_countdown_after_days": 45, "pending_sign_hours": 24, "notify_command": [], "candidate_min_entries": 5, "stale_pr_days": 7, "hot_hours": 3,
    "required_files": [["README.md"], ["LICENSE", "LICENSE.md", "LICENSE.txt", "LICENSE-APACHE", "LICENSE-MIT", "COPYING"], ["CHANGELOG.md"], ["SECURITY.md"]],
    # hygiene (A6): how strict it is. ruleset_mode "name" = a ruleset whose name matches ruleset_names (patterns, ACTIVE) must exist (the old rule); "effective" (the default) = the default
    # branch is protected when GitHub reports an effective rule or a branch protection for it (public endpoints, no admin needed), whatever the ruleset is called; "off" = not checked.
    # skip = checks to leave out (ruleset, label, file, sha, allowed, schedule). community_fallback: a file missing in the repository still counts when the community profile
    # of GitHub or the organisation's `.github` repository provides it. What the token cannot know is shown as "not evaluable", never as green and never as a warning.
    "hygiene": {"ruleset_mode": "effective", "ruleset_names": ["protect-main"], "skip": [], "exclude": [], "community_fallback": False},
    "skip_candidate_prefixes": [], "min_rate_remaining": 800,
    # dependency_bots: the accounts whose pull requests are the dependency updates of A4 (a login with `app/` before it or `[bot]` after it counts too).
    "dependency_bots": list(DEPENDENCY_BOTS),
    # bots_apart: pull requests of accounts that GitHub calls bots (type Bot) are not counted as the work of a person: A4 counts them apart and the check of old pull requests waiting for a person leaves them out.
    "bots_apart": False,
    # minutes_budget: ceiling of Actions minutes per ecosystem, e.g. {"hydra": 600}; empty = no ceiling. The period is "7d" (default) or "24h".
    "minutes_budget": {}, "minutes_budget_period": "7d",
    # ci_red_file: where ci_red.json (repo -> red workflows + pending_sign) is written: "" = next to the monitor, "off" = not written, or a path.
    "ci_red_file": "", "ci_red_audit_copy": False,
    # A signed folder lowers the pending-signature alert only when its signatures verify against the PUBLIC key pinned by the ecosystem
    # (sigverify.py). false = the old rule (a release-kind signature is enough). signature_pubkeys: {"armor"|"urtc"|"hydra": 64 hex digits} overrides
    # the keys read from the repositories (public keys only; no private key is ever read).
    "require_verified_signature": True, "signature_pubkeys": {},
    # a2_full_sample_unknown: A2 shows "unknown" (never green) while a repository's run list is as long as the sample asked for AND a workflow file of its
    # clone has no run in it (an older workflow may be hidden beyond the sample). false = the old behaviour (only informative).
    "a2_full_sample_unknown": True,
    # a2_resolve_*: a repository with a full run sample and a workflow of its clone missing from it is resolved by asking GitHub for the LAST run of that one
    # workflow on the default branch (`gh run list -w <file> --branch <default> -L 1`): red counts as red in A2, none stays inconclusive for that workflow only.
    # Same quota gate as A10 (min_rate_remaining x surface.min_rate_factor, and the hourly budget). max_calls_per_tick 0 = never ask; ttl = how long an answer is kept.
    "a2_resolve_max_calls_per_tick": 4, "a2_resolve_ttl_seconds": 3600,
    # trend_workflow_marks (OFF): a mark in the daily trend on the days a commit touched .github/workflows (it explains a jump in duration or in failures). It costs ONE request per repository
    # (`commits?path=.github/workflows&since=...`), at most `trend_workflow_marks_per_tick` repositories a tick, each one again only after `trend_workflow_marks_hours`.
    "trend_workflow_marks": False, "trend_workflow_marks_per_tick": 4, "trend_workflow_marks_hours": 24, "trend_workflow_marks_days": 14,
    # a2_resolve_batch_min: a repository with at least this many workflows to look up is asked ONCE for its newest completed runs of the default branch (up to a2_resolve_batch_pages
    # pages of 100, each page one call) and every workflow found in them is resolved together; the rest go one by one as before. 0 = always one by one.
    "a2_resolve_batch_min": 2, "a2_resolve_batch_pages": 1,
    # surface: the A10 layer ("Actions & releases surface"): a switch per check and its threshold, see surface.py (DEFAULTS is the template).
    "surface": surface.DEFAULTS,
    # readiness: the A11 layer (release readiness, ecosystem health, dependency pins), see readiness.py (DEFAULTS is the template).
    "readiness": readiness.DEFAULTS,
}


def perms_flawed(perms):
    """True when the last reading of the permissions of a repository shows something to fix (the pinning to a full commit not required, or workflows disabled)."""
    p = perms or {}
    if p.get("enabled") is False:      # Actions switched off for the repository: nothing runs, so nothing of it is to fix
        return False
    return p.get("sha_pinning_required") is False or bool(p.get("wf_disabled") or p.get("wf_manual"))


def read_iso(entry):
    """When a repository was last READ well (UTC ISO), from a stored reading of the alerts or of the settings; None when it never was. A reading that failed keeps the time of the one before it."""
    at = (entry or {}).get("read_at") or (entry or {}).get("at")
    if not isinstance(at, (int, float)) or isinstance(at, bool) or at <= 0:
        return None
    return datetime.fromtimestamp(at, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def changed_since_read(info, entry, now, min_gap):
    """True when the repository was pushed AFTER its last good reading and the last try is at least `min_gap` seconds old: what a person fixed shows up in the next turn, not at the end of a timer."""
    pushed = parse_time((info or {}).get("pushed"))
    read, tried = (entry or {}).get("read_at") or (entry or {}).get("at"), (entry or {}).get("at")
    if pushed is None or not isinstance(read, (int, float)) or not isinstance(tried, (int, float)):
        return False
    return pushed.timestamp() > read and now - tried >= min_gap


def sentinel_config(config):
    merged = dict(DEFAULTS)
    value = (config or {}).get("sentinel")
    if isinstance(value, dict):
        merged.update({k: v for k, v in value.items() if k in DEFAULTS})
    seconds = merged.get("deadline_s")
    if not isinstance(seconds, int) or isinstance(seconds, bool) or not 0 <= seconds <= 600:
        merged["deadline_s"] = DEFAULTS["deadline_s"]      # the time ceiling of a reading pass: 0 = none, out of range = the default
    days = merged.get("schedule_countdown_after_days")
    if not isinstance(days, int) or isinstance(days, bool) or not 1 <= days < SCHEDULE_DISABLE_DAYS:
        merged["schedule_countdown_after_days"] = DEFAULTS["schedule_countdown_after_days"]      # days without a push before the countdown of the scheduled workflows is shown
    flawed = merged.get("hygiene_flawed_seconds")
    if not isinstance(flawed, int) or isinstance(flawed, bool) or not 0 <= flawed <= 604800:
        merged["hygiene_flawed_seconds"] = DEFAULTS["hygiene_flawed_seconds"]      # 0 = the same time for every repository
    if not isinstance(merged.get("recheck_on_change"), bool):
        merged["recheck_on_change"] = DEFAULTS["recheck_on_change"]      # read again at once the repository that has a finding and was pushed after its last reading
    gap = merged.get("recheck_min_seconds")
    if not isinstance(gap, int) or isinstance(gap, bool) or not 30 <= gap <= 86400:
        merged["recheck_min_seconds"] = DEFAULTS["recheck_min_seconds"]      # never twice in less than this: a push after push does not spend the quota
    merged["surface"] = surface.settings(config)   # merged key by key: a partial block keeps the defaults of the rest
    merged["hygiene"] = hygiene_settings(config)
    merged["readiness"] = readiness.settings(config)
    merged["upstream"] = upstream.settings(config)      # follow the original repository of each fork (off by default)
    merged["noise"] = stuckrule.settings(config)      # ci.stuck: the grouping of a saturated queue and the issues of a manual attempt on a side branch
    merged["ci_scope"] = workflow_scope.settings(config)      # reusable workflows out of the failure lists and the list of orphans (both off by default)
    return merged


def read_none(cfg):
    """The pin picture when there is nothing to read (no workspace or no source configured): every non-external ecosystem is listed as having no source."""
    return {"rows": [], "checked": 0, "sources": [], "missing": [], "at": None,
            "no_source": [k for k in toolconfig.ecosystem_names() if not toolconfig.is_external(k)]}


def parse_time(text):
    try:
        return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) if text else None
    except ValueError:
        return None


# ---------- pure rules (tested without network) ----------

def workflow_key(run):
    return run.get("path") or run.get("name") or ""


SEEN_WORKFLOW_DAYS = 14


def seen_workflows(memory, repos, runs_by_repo, now_ts):
    """How many workflows are known in these repositories: the ones of the sample of this cycle and the ones seen in the last SEEN_WORKFLOW_DAYS days (`memory` is kept by the caller).
    The sample of runs changes from one cycle to the next, so counting only it made "N red of M" change with nothing having changed."""
    for repo in repos:
        for run in runs_by_repo.get(repo, []):
            if not redrule.is_dynamic(run):
                memory[(repo, workflow_key(run))] = now_ts
    known = set(repos)
    for key, seen in list(memory.items()):
        if key[0] not in known or now_ts - seen > SEEN_WORKFLOW_DAYS * 86400:
            del memory[key]
    return len(memory)


def red_workflows(runs_by_repo, default_branches=None, now=None):
    """A2: the last completed run of each workflow on the default branch; red when it failed. Streak = consecutive reds. The rule lives in redrule.py (the lite edition uses it too)."""
    return redrule.red_workflows(runs_by_repo, default_branches, now=now)[0]


def a2_unchecked(runs_by_repo):
    """Repositories with no run data at all: they were NOT checked, so they must not count as green."""
    return sorted(r for r, runs in runs_by_repo.items() if not runs)


def _is_full(repo, runs, caps):
    """True when the run list of `repo` reaches the size asked of GitHub on its last read (`caps["asked"]`: the mode in force, a cold read, runs the webhook added). When nobody recorded it, the list is full
    when it is as long as the biggest size of the file or has exactly one of the file sizes (the old rule): what is not known is never taken as complete."""
    own = len([x for x in runs if not x.get("probe")])      # runs only the second look of the default branch found never make a list "full"
    if not own:
        return False
    caps = caps or {}
    asked = (caps.get("asked") or {}).get(repo) if isinstance(caps.get("asked"), dict) else None
    if isinstance(asked, (int, float)) and not isinstance(asked, bool) and asked > 0:
        return own >= int(asked)
    sizes = {int(c) for c in (caps.get("cold_runs_per_repo"), caps.get("runs_per_repo")) if isinstance(c, (int, float)) and not isinstance(c, bool) and c}
    return bool(sizes) and (own in sizes or own >= max(sizes))


def a2_full_sample(runs_by_repo, cfg):
    """Repositories whose run list reaches the sample asked for (the limit in force for the cycle: mode, cold read, webhook additions): an older workflow may be hidden beyond it (informative).
    The rule is "as long as or longer than the limit", never an equality."""
    return sorted(r for r, runs in runs_by_repo.items() if runs and _is_full(r, runs, cfg))


def a2_missing(runs_by_repo, caps, scans=None):
    """Repositories with a full run sample that may hide a workflow, as {repo: [workflow file, ...]}: the files of the clone that count (they can run on the
    default branch: `main_triggered` is not False) and have no run in the sample. The value is None when nobody can tell (no clone, so a full sample is
    inconclusive by itself); an unparseable `on:` counts as before. A repository whose every counted file shows up in the sample is not in the result."""
    out = {}
    for repo in a2_full_sample(runs_by_repo, caps):
        listed = [w for w in ((scans or {}).get(repo) or {}).get("workflows") or [] if w.get("file")]
        if not listed:
            out[repo] = None
            continue
        seen = {workflow_key(r).rsplit("/", 1)[-1] for r in runs_by_repo.get(repo) or []}
        missing = sorted(w["file"] for w in listed if w.get("main_triggered") is not False and w["file"] not in seen)
        if missing:
            out[repo] = missing
    return out


def a2_from_listing(items, names):
    """{workflow file: the last concluded run} out of one listing of runs (actions/runs, newest first) for the workflows `names`: the same answer as asking each workflow on its own,
    in the shape of `gh run list` so that a2_pick_concluded and the cache take it unchanged. A workflow with no run in the listing is not in the result (it may be further back)."""
    grouped = {}
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        raw_path = str(item.get("path") or "").split("@")[0]
        base = raw_path.rsplit("/", 1)[-1]
        if base in names and not raw_path.startswith("dynamic/") and a2_origin_counts(item.get("event"), item.get("head_repository"), item.get("repository")):
            grouped.setdefault(base, []).append({"databaseId": item.get("id"), "name": item.get("name"), "conclusion": item.get("conclusion"), "status": item.get("status"), "event": item.get("event"),
                                                 "createdAt": item.get("created_at"), "startedAt": item.get("run_started_at"), "url": item.get("html_url"), "headSha": item.get("head_sha")})
    return {name: first for name, first in ((n, a2_pick_concluded(runs)) for n, runs in grouped.items()) if first}


def a2_origin_counts(event, head=None, base=None):
    """True when a run found by the lookups of A2 may decide the colour of the default branch: its event is one of `ci.red_events` and, when the listing says where its head lives, it is not
    the pull request of a fork. `exclude_pull_requests=true` of GitHub does not remove those (a fork's run carries no pull request), so the filter is made here with the same rule as redrule.py.
    A record with no event (a cache written before) counts, as before."""
    run = {"event": event or None}
    head_name, base_name = (head or {}).get("full_name"), (base or {}).get("full_name")
    if head_name and base_name and str(head_name).lower() != str(base_name).lower():
        run["fork"] = True
    return redrule.origin_counts(run)


A2_RESOLVE_DEPTH = 10                      # completed runs of one workflow asked for; the first with a real conclusion is the one that counts
A2_IGNORED_CONCLUSIONS = ("cancelled", "skipped")   # no verdict: they never hide an earlier red nor make a green


def a2_pick_concluded(answer):
    """The last run of a workflow that says something: completed, with a conclusion, neither cancelled nor skipped. A run in progress or a cancelled one is not
    "seen" (it could hide an earlier red), so the walk goes on to the previous one; none -> None (the workflow stays inconclusive on its own)."""
    for item in answer if isinstance(answer, list) else []:
        if not isinstance(item, dict):
            continue
        conclusion = item.get("conclusion") or None
        if (item.get("status") or "completed") != "completed" or not conclusion or conclusion in A2_IGNORED_CONCLUSIONS:
            continue
        if not a2_origin_counts(item.get("event")):      # a comment, an issue or a pull request never decides: the walk goes on to the previous run
            continue
        return item
    return None


def a2_fresh(entry, now_ts, ttl):
    """A resolved entry (the last run of one workflow on the default branch, asked once) counts while it is younger than the TTL."""
    return bool(entry) and now_ts - float(entry.get("at") or 0) <= ttl


def a2_resolution(missing, resolved, now_ts, ttl, reason="pending"):
    """Applies the per-workflow answers to a2_missing: a workflow with a last run on the default branch is resolved (it is no longer hidden); one without any
    stays inconclusive with reason `no_runs`; one not asked yet (or whose answer expired) stays with `reason` (`quota` / `pending`). Returns the details
    [{repo, workflow (None without clone), reason}] and the repositories that still have one."""
    details = []
    for repo, files in sorted(missing.items()):
        if files is None:
            details.append({"repo": repo, "workflow": None, "reason": "no_clone"})
            continue
        for name in files:
            entry = (resolved or {}).get(f"{repo}|{name}")
            if a2_fresh(entry, now_ts, ttl):
                if entry.get("state") == "none":
                    details.append({"repo": repo, "workflow": name, "reason": "no_runs"})
                continue
            details.append({"repo": repo, "workflow": name, "reason": reason})
    return details, sorted({d["repo"] for d in details})


def a2_resolved_runs(resolved, branches, now_ts, ttl):
    """The resolved last runs as run records (same shape as the monitor's), so the A2 red rule treats them like any other run of the default branch."""
    out = {}
    for key, entry in (resolved or {}).items():
        if entry.get("state") != "run" or not a2_fresh(entry, now_ts, ttl):
            continue
        repo, _, name = key.partition("|")
        out.setdefault(repo, []).append({"repo": repo, "id": entry.get("id"), "name": entry.get("name") or name, "path": name, "branch": (branches or {}).get(repo) or entry.get("branch") or "main",
                                         "status": entry.get("status") or "completed", "conclusion": entry.get("conclusion"), "started": entry.get("started"), "url": entry.get("url"),
                                         "sha": entry.get("sha") or "", "seconds": None, "actor": "", "event": entry.get("event") or None, "title": ""})
    return out


def a2_inconclusive(runs_by_repo, caps, scans=None, resolved=None, now_ts=0.0, ttl=3600):
    """Repositories whose run sample is full AND may hide a workflow (see a2_missing), minus the workflows resolved by asking GitHub for their last run on the
    default branch (a2_resolution)."""
    return a2_resolution(a2_missing(runs_by_repo, caps, scans), resolved, now_ts, ttl)[1]


def a2_labels(details):
    """The readable list for the panel: the workflow is named, not only the repository."""
    out = []
    for d in details:
        base = d["repo"] if d["workflow"] is None else f'{d["repo"]}/{d["workflow"]}'
        note = i18n.t("ui.a2_reason_" + d["reason"])
        out.append(f"{base} ({note})")
    return out


def ecosystem_summary(s, eco):
    """One row per ecosystem (ARMOR, URTC, HYDRA, EH3D) with what every layer found, so an ecosystem with nothing to report still shows a row of zeros
    instead of silently missing from the panels. `eco` maps repo -> ecosystem key."""
    keys = tuple(toolconfig.ecosystem_names())
    rows = {k: {"repos": 0, "red": 0, "stuck": 0, "alerts": 0, "prs": 0, "candidates": 0, "pending_sign": 0, "hygiene": 0, "dep_off": 0} for k in keys}

    def bucket(repo):
        return rows.get(eco.get(repo) or "")

    for repo, kind in eco.items():
        if kind in rows:
            rows[kind]["repos"] += 1
    for r in s["a2"]["red"]:
        if bucket(r["repo"]):
            bucket(r["repo"])["red"] += 1
    for r in s["a1"]["stuck"]:
        if bucket(r["repo"]):
            bucket(r["repo"])["stuck"] += 1
    for r in s["a3"]["rows"]:
        if bucket(r["repo"]):
            bucket(r["repo"])["alerts"] += (r.get("codeql") or 0) + (r.get("dependabot") or 0) + (r.get("secret") or 0)
    for r in s["a4"]["dependabot"]:
        if bucket(r["repo"]):
            bucket(r["repo"])["prs"] += 1
    for r in s["a5"]["candidates"]:
        if bucket(r["repo"]):
            bucket(r["repo"])["candidates"] += 1
    for r in s["a5"].get("pending_sign") or []:
        if bucket(r["repo"]):
            bucket(r["repo"])["pending_sign"] += 1
    for repo in s["a3"].get("dependency_alerts_off") or []:
        if bucket(repo):
            bucket(repo)["dep_off"] += 1
    for r in s["a6"]["rows"]:
        if bucket(r["repo"]) and r.get("problems"):
            bucket(r["repo"])["hygiene"] += 1
    return rows


def parse_bump(title):
    match = BUMP_RE.search(title or "")
    if match:
        return match.group("pkg"), match.group("a"), match.group("b")
    renovate = RENOVATE_RE.search(title or "")      # no "from" version in the title: the jump cannot be told (major stays unknown)
    return (renovate.group("pkg"), None, renovate.group("b")) if renovate else None


def is_dependency_bot(login, bots=DEPENDENCY_BOTS):
    """True when a pull request author is one of the dependency bots: `renovate`, `app/renovate`, `renovate[bot]`, `renovate-bot` all count as `renovate`."""
    name = (login or "").lower()
    if name.startswith("app/"):
        name = name[4:]
    if name.endswith("[bot]"):
        name = name[:-5]
    if name.endswith("-bot"):
        name = name[:-4]
    return bool(name) and name in {b.lower() for b in bots or ()}


def major_jump(old, new):
    a, b = re.match(r"v?(\d+)", old or ""), re.match(r"v?(\d+)", new or "")
    if not a or not b:
        return None
    return int(b.group(1)) > int(a.group(1))


def classify_pr(repo, pr, now, bots=DEPENDENCY_BOTS):
    author = ((pr.get("author") or {}).get("login") or "").lower()
    files = [f.get("path", "") for f in ((pr.get("files") or {}).get("nodes") or [])]
    workflows = [p for p in files if p.startswith(".github/workflows/")]
    bump = parse_bump(pr.get("title"))
    created = parse_time(pr.get("createdAt"))
    return {
        "repo": repo, "number": pr.get("number"), "title": (pr.get("title") or "")[:140], "url": pr.get("url"),
        "bot": (pr.get("author") or {}).get("__typename") == "Bot",      # the kind of account GitHub says it is, not a guess from the name
        "dependabot": is_dependency_bot(author, bots), "draft": bool(pr.get("isDraft")),
        "age_days": round((now - created).total_seconds() / 86400, 1) if created else None,
        "conflict": pr.get("mergeable") == "CONFLICTING", "mergeable": pr.get("mergeable") or "UNKNOWN",
        "major": major_jump(bump[1], bump[2]) if bump else None, "pkg": bump[0] if bump else "",
        "grouped": bool(re.search(r"\b(group|updates)\b", pr.get("title") or "", re.I)) and not bump,
        "touches_workflows": bool(workflows),
        "touches_codeowners": any(p.rsplit("/", 1)[-1].upper() == "CODEOWNERS" for p in files),
        "ci_only": bool(files) and all(p.startswith(".github/") for p in files),
        "review": pr.get("reviewDecision") or "",
        "checks": ((((pr.get("commits") or {}).get("nodes") or [{}])[-1].get("commit") or {}).get("statusCheckRollup") or {}).get("state") or "",
        "touches_release_workflows": any(RELEASE_WF.search(p.rsplit("/", 1)[-1]) for p in workflows),
    }


def release_candidates_rule(unreleased, release_age_days, days, min_entries, skip_prefixes=(), notes=None):
    """A5, rule of the owner: >= min_entries in [Unreleased] and last release older than `days` (or none)."""
    rows = []
    for repo, count in unreleased.items():
        if repo.startswith(tuple(skip_prefixes)) or count < min_entries:
            continue
        age = release_age_days.get(repo)
        if age is None or age > days:
            row = {"repo": repo, "entries": count, "age_days": None if age is None else round(age, 1)}
            if (notes or {}).get(repo):
                row["note"] = notes[repo]      # the count could not be taken from main: it says why
            rows.append(row)
    return sorted(rows, key=lambda r: -r["entries"])


def green_without_release(targets, runs_by_repo, releases, default_branches=None):
    """A5: the latest successful run of a release workflow on the default branch is newer than the last release."""
    out, seen = [], set()
    for name, target in targets.items():
        repo, workflow = target.get("repo", name), target.get("workflow", "")
        if (repo, workflow) in seen:
            continue
        seen.add((repo, workflow))
        branch = (default_branches or {}).get(repo) or "main"
        runs = signstate.completed_runs(runs_by_repo.get(repo, []), branch, workflow)
        if not runs:
            continue
        last = max(runs, key=lambda r: r.get("started") or "")
        published = (releases.get(repo) or {}).get("publishedAt")
        if last.get("conclusion") == "success" and (not published or (last.get("started") or "") > published):
            out.append({"repo": repo, "workflow": workflow, "since": last.get("started"), "url": last.get("url"),
                        "release": (releases.get(repo) or {}).get("tagName", "")})
    return sorted(out, key=lambda r: r["repo"])


def pending_sign(green, now, hours):
    """A5: a green release build (built on GitHub) that has waited more than `hours` for the local signing and publishing."""
    out = []
    for g in green:
        since = parse_time(g.get("since"))
        if not since:
            continue
        waited = (now - since).total_seconds() / 3600
        if waited > hours:
            out.append({**g, "hours": round(waited, 1)})
    return sorted(out, key=lambda r: -r["hours"])


HYGIENE_CODES = ("ruleset", "label", "file", "sha", "allowed", "schedule")
_CHECK = "(?:" + "|".join(HYGIENE_CODES) + ")"
EXCLUDE_RE = re.compile(r"^[A-Za-z0-9._*?-]{1,100}(?:=" + _CHECK + r"(?:\+" + _CHECK + r")*)?\Z")      # one entry of sentinel.hygiene.exclude
HYGIENE_DEFAULTS = {"ruleset_mode": "effective", "ruleset_names": ["protect-main"], "skip": [], "community_fallback": False}
# the kinds of rule that make a branch "protected": a rule that only names who may push (or nothing) does not
PROTECTIVE_RULES = ("pull_request", "required_status_checks", "non_fast_forward", "deletion", "required_linear_history", "required_signatures", "update", "merge_queue", "required_deployments")
COMMUNITY_FILES = {"README": "readme", "LICENSE": "license", "COPYING": "license", "CONTRIBUTING": "contributing", "CODE_OF_CONDUCT": "code_of_conduct"}   # file stem -> key of the community profile


def hygiene_settings(config):
    """The merged `sentinel.hygiene` block: a bad value falls back to the default of that key only."""
    block = ((config or {}).get("sentinel") or {}).get("hygiene") if isinstance(((config or {}).get("sentinel") or {}), dict) else None
    block = block if isinstance(block, dict) else {}
    out = {"ruleset_mode": "effective", "ruleset_names": list(HYGIENE_DEFAULTS["ruleset_names"]), "skip": [], "community_fallback": False}
    if block.get("ruleset_mode") in ("name", "effective", "off"):
        out["ruleset_mode"] = block["ruleset_mode"]
    names = block.get("ruleset_names")
    if isinstance(names, list) and names and all(isinstance(n, str) and 0 < len(n) <= 100 for n in names):
        out["ruleset_names"] = list(names)
    skip = block.get("skip")
    if isinstance(skip, list):
        out["skip"] = [c for c in skip if c in HYGIENE_CODES]
    exclude = block.get("exclude")
    kept = [e for e in exclude if isinstance(e, str) and EXCLUDE_RE.match(e)][:200] if isinstance(exclude, list) else []
    if kept:
        out["exclude"] = kept      # absent when nothing is left out
    if isinstance(block.get("community_fallback"), bool):
        out["community_fallback"] = block["community_fallback"]
    return out


def excluded_checks(hyg, repo, private):
    """The checks that `sentinel.hygiene.exclude` leaves out for one repository. An entry is `WHO` (every check) or `WHO=check+check`; WHO is a name pattern (`*-CI`), or the word `private` or `public`
    (the visibility; a repository whose visibility is not known matches neither)."""
    out = set()
    for entry in (hyg or {}).get("exclude") or []:
        who, _, checks = entry.partition("=")
        word = who.lower()
        if (private is True if word == "private" else private is False if word == "public" else fnmatch.fnmatchcase(str(repo or "").lower(), word)):
            out.update(checks.split("+") if checks else HYGIENE_CODES)
    return out


def is_denied(error):
    """True when GitHub refused the question because of the permissions of the token (or because the thing is not visible to it): the answer will not change on a retry."""
    text = str(error).lower()
    if "rate limit" in text:
        return False      # it will answer later
    return any(k in text for k in ("403", "404", "forbidden", "must have admin", "not found", "resource not accessible"))


def _stem(name):
    return re.split(r"[.\-]", name.upper(), maxsplit=1)[0]


def _file_state(group, present, license_key, perms, org_files, hyg):
    """"ok", "missing" or "unknown" for one group of alternative file names."""
    if any(present.get(name) for name in group):
        return "ok"
    if license_key and any(_stem(n) in ("LICENSE", "COPYING") for n in group):
        return "ok"      # GitHub itself recognised a licence file, whatever it is called
    if not hyg.get("community_fallback"):
        return "missing"
    community = (perms or {}).get("community")
    upper = {n.upper() for n in (org_files or [])}
    if any(n.upper() in upper for n in group):
        return "ok"      # the organisation's `.github` repository gives it to every repository
    if isinstance(community, dict) and any(community.get(COMMUNITY_FILES[_stem(n)]) for n in group if _stem(n) in COMMUNITY_FILES):
        return "ok"
    if org_files is None or community is None:
        return "unknown"      # a source of the fallback could not be read: the file may be provided there
    return "missing"


def _ruleset_state(info, perms, hyg):
    """"ok", "missing", "unknown" or "skip" for the protection of the default branch."""
    mode = hyg.get("ruleset_mode", "effective")
    if mode == "off":
        return "skip"
    if mode == "effective":
        found = (perms or {}).get("branch_rules")
        if not isinstance(found, dict):
            return "skip"      # not read yet: the pending counter says so
        rules, protected = found.get("rules"), found.get("protected")
        if protected is True or found.get("classic") is True or (isinstance(rules, list) and any(r in PROTECTIVE_RULES for r in rules)):
            return "ok"
        return "missing" if (protected is False and isinstance(rules, list)) else "unknown"
    patterns = [p.lower() for p in hyg.get("ruleset_names") or ["protect-main"]]
    for r in info.get("rulesets") or []:
        if str(r.get("enforcement", "")).upper() == "ACTIVE" and any(fnmatch.fnmatchcase(str(r.get("name", "")).lower(), p) for p in patterns):
            return "ok"
    return "missing"


def protection_source(found):
    """What protects the default branch, from the three public sources joined: "ruleset" (a rule of a ruleset that protects), "classic" (the classic protection of the branch), "both", "none" (the sources answered and
    nothing protects it) or None (they did not answer, or were not read): the rules of the rulesets alone say nothing about a classic protection, so an empty list is never "no protection" by itself."""
    if not isinstance(found, dict):
        return None
    rules, protected, classic = found.get("rules"), found.get("protected"), found.get("classic")
    by_rules = isinstance(rules, list) and any(r in PROTECTIVE_RULES for r in rules)
    by_branch = protected is True or classic is True
    if by_rules and by_branch:
        return "both"
    if by_rules:
        return "ruleset"
    if by_branch:
        return "classic"
    return "none" if (protected is False and isinstance(rules, list)) else None


def hygiene_review(info, perms, required_files, hyg=None, org_files=None):
    """A6: (problems, unknown), both lists of (code, text). `perms` None = not checked yet (neither a problem nor unknown: the pending counter says so).
    "unknown" = this token cannot know (no admin rights, a source that failed): never green and never a warning."""
    hyg = hyg or HYGIENE_DEFAULTS
    skip = set(hyg.get("skip") or [])
    problems, unknown = [], []
    state = _ruleset_state(info, perms, hyg) if "ruleset" not in skip else "skip"
    if state == "missing":
        problems.append(("ruleset", i18n.t("hyg.ruleset", name=" / ".join(hyg.get("ruleset_names") or ["protect-main"])) if hyg.get("ruleset_mode", "effective") == "name" else i18n.t("hyg.ruleset_effective")))
    elif state == "unknown":
        unknown.append(("ruleset", i18n.t("hyg.unknown", name="ruleset")))
    if "label" not in skip and not info.get("label_dependencies"):
        problems.append(("label", i18n.t("hyg.label")))
    if "file" not in skip:
        present = info.get("files") or {}
        for group in required_files:
            state = _file_state(group, present, info.get("license"), perms, org_files, hyg)
            if state == "missing":
                problems.append(("file", i18n.t("hyg.file", name="/".join(group))))
            elif state == "unknown":
                unknown.append(("file", i18n.t("hyg.unknown", name="/".join(group))))
    if perms and perms.get("enabled") is not False:      # a repository with Actions switched off has no permissions, allowed actions or workflows to judge
        denied = bool(perms.get("denied"))
        if "sha" not in skip:
            if denied or perms.get("sha_pinning_required") is None:
                unknown.append(("sha", i18n.t("hyg.unknown", name="sha_pinning_required")))
            elif perms.get("sha_pinning_required") is not True:
                problems.append(("sha", i18n.t("hyg.sha")))
        if "allowed" not in skip:
            if denied or perms.get("allowed_actions") is None:
                unknown.append(("allowed", i18n.t("hyg.unknown", name="allowed_actions")))
            elif perms.get("allowed_actions") != "selected":
                problems.append(("allowed", f"allowed_actions={perms.get('allowed_actions')}"))
        if "schedule" not in skip:
            if perms.get("wf_error"):
                unknown.append(("schedule", i18n.t("hyg.unknown", name="workflows")))
            for name in perms.get("wf_disabled") or []:
                problems.append(("schedule", i18n.t("hyg.schedule", name=name)))
            if perms.get("wf_total"):
                problems.append(("cut", i18n.t("hyg.wf_cut", seen=perms.get("wf_seen") or 0, total=perms["wf_total"])))
    return problems, unknown


def has_schedule(scan, runs):
    """True when the repository has a workflow with a `schedule` trigger, from what the monitor already holds: the scan of its workflow files (a cron line), else the runs it has seen (event `schedule`).
    None when neither says anything (no scan and no run): nothing is known."""
    workflows = (scan or {}).get("workflows")
    if workflows:
        return any(w.get("cron") for w in workflows if isinstance(w, dict))
    seen = [r for r in runs or [] if not redrule.is_dynamic(r)]
    if not seen:
        return None
    return any(r.get("event") == "schedule" for r in seen)


def schedule_countdown(info, private, scan, runs, after_days, now):
    """The countdown to the day GitHub switches off the scheduled workflows of a PUBLIC repository (60 days without a push), as an information row, or None when there is nothing to say. It is read from
    what the monitor already holds (the date of the last push, the workflow files or the runs seen) and never asks GitHub for anything. Private repositories, repositories without a scheduled workflow and
    repositories pushed less than `after_days` ago have no row. When the date of the last push is not known the row says it cannot be evaluated; it never invents a number. Never red."""
    if private is not False or has_schedule(scan, runs) is not True:
        return None
    pushed = parse_time(info.get("pushed"))
    if pushed is None:
        return {"code": "schedule_countdown", "level": "unknown", "days_left": None, "text": i18n.t("hyg.schedule_countdown_unknown")}
    idle = int((now - pushed).total_seconds() // 86400)
    if idle <= after_days:
        return None
    left = SCHEDULE_DISABLE_DAYS - idle
    if left <= 0:
        return {"code": "schedule_countdown", "level": "info", "days_left": 0, "text": i18n.t("hyg.schedule_countdown_due", days=idle)}
    return {"code": "schedule_countdown", "level": "info", "days_left": left, "text": i18n.t("hyg.schedule_countdown", days=left, idle=idle)}


def hygiene_problems(info, perms, required_files, hyg=None, org_files=None):
    """A6: list of (code, text) of what is wrong; what cannot be known is in hygiene_review."""
    return hygiene_review(info, perms, required_files, hyg, org_files)[0]


def alert_totals(alerts, repo_info):
    """Per repo: CodeQL open alerts, Dependabot alerts (GraphQL), secret scanning. Counts only known values."""
    rows = {}
    for repo, info in repo_info.items():
        a = alerts.get(repo) or {}
        codeql = a.get("codeql")
        rows[repo] = {"codeql": len(codeql) if codeql is not None else None, "dependabot": info.get("vuln_total", 0),
                      "secret": a.get("secret"), "sev": dict(info.get("vuln_sev") or {})}
        for item in codeql or []:
            sev = (item.get("severity") or "?").lower()
            rows[repo]["sev"][sev] = rows[repo]["sev"].get(sev, 0) + 1
    return rows


def update_history(history, today, totals, per_repo):
    days = history.setdefault("days", {})
    days[today] = {**totals, "repos": {k: v for k, v in per_repo.items() if any(v)}}
    for old in sorted(days)[:-HISTORY_DAYS]:
        days.pop(old, None)
    return history


def new_alerts_since(history, today, per_repo):
    """Positive differences per repo against the latest stored day before today. None = no reference yet."""
    previous = [d for d in (history.get("days") or {}) if d < today]
    if not previous:
        return None
    base = history["days"][max(previous)].get("repos") or {}
    out = {}
    for repo, now in per_repo.items():
        before = base.get(repo) or [0, 0, 0]
        delta = sum(max(0, n - b) for n, b in zip(now, before))
        if delta:
            out[repo] = delta
    return out


def trend(history, key):
    days = sorted((history.get("days") or {}))
    return {"dates": days, "values": [history["days"][d].get(key, 0) for d in days]}


# the series of the daily trend that arrived with the rich trend: they come from the snapshot that is already in memory (no call to GitHub); a day saved before they existed has no value (None), not a zero
EXTRA_SERIES = ("stuck", "ci_green_pct", "ci_repos_ok", "issues_open", "prs_old", "unsigned", "health", "ready", "quota_used_pct", "minutes24", "sev_critical", "sev_high",
                "sev_medium", "sev_low", "dur_avg", "dur_p95", "queue_avg", "flaky", "artifact_mb")


def _num(value):
    return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None


def daily_extras(snap):
    """The figures of one day for EXTRA_SERIES, from a finished snapshot of the sentinel. A figure that cannot be told is None."""
    a1, a2, a3, a4, a5 = (snap.get(k) or {} for k in ("a1", "a2", "a3", "a4", "a5"))
    a7, a11, rate = snap.get("a7") or {}, snap.get("a11") or {}, snap.get("rate") or {}
    checked = _num(a2.get("workflows_checked")) or 0
    red = len(a2.get("red") or [])
    bad_repos = {r.get("repo") for r in (a2.get("red") or [])} | {r.get("repo") for r in (a1.get("stuck") or [])}
    stale = a4.get("stale_days")
    scores = [h["score"] for h in (a11.get("health") or []) if isinstance(h, dict) and _num(h.get("score")) is not None]
    limit, left = _num(rate.get("limit")), _num(rate.get("remaining"))
    sev = a3.get("severity_all") or a3.get("severity") or {}
    day = a7.get("day") or {}
    return {"stuck": len(a1.get("stuck") or []),
            "ci_green_pct": round(100.0 * (1 - red / checked), 1) if checked else None,
            "ci_repos_ok": max(0, int(snap.get("repos") or 0) - len(bad_repos)),
            "issues_open": len(a1.get("issues") or []),
            "prs_old": sum(1 for p in (a4.get("dependabot") or []) if stale is not None and (_num(p.get("age_days")) or 0) > stale),
            "unsigned": len(a5.get("pending_sign") or []),
            "health": round(sum(scores) / len(scores), 1) if scores else None,
            "ready": _num(a11.get("ready")),
            "quota_used_pct": round(100.0 * (1 - left / limit), 1) if limit and left is not None else None,
            "minutes24": _num(a7.get("total24")),
            "sev_critical": _num(sev.get("critical")), "sev_high": _num(sev.get("high")),
            "sev_medium": _num(sev.get("medium")) if "medium" in sev else None, "sev_low": _num(sev.get("low")) if "low" in sev else None,
            "dur_avg": _num(day.get("dur_avg")), "dur_p95": _num(day.get("dur_p95")), "queue_avg": _num(day.get("queue_avg")), "flaky": _num(day.get("flaky")), "artifact_mb": _num(day.get("artifact_mb")),
            "min_repo": day.get("min_repo") if isinstance(day.get("min_repo"), dict) else None,
            "version": TOOL_VERSION}


def trend_gaps(history, key):
    days = sorted((history.get("days") or {}))
    return {"dates": days, "values": [_num(history["days"][d].get(key)) for d in days]}


def parse_audit_files(audit_dir, patterns=None):
    """A8: counts from the latest files of the audit folder named by `sentinel.audit_files` (file name patterns; the defaults are neutral and a project sets its own).
    Files only, no generation."""
    out = {"audits": {}, "rounds": {}, "files": []}
    names = dict(DEFAULT_AUDIT_FILES)
    names.update({k: v for k, v in (patterns or {}).items() if k in names and isinstance(v, str) and v.strip() and "/" not in v and "\\" not in v})
    try:
        recon = sorted(Path(audit_dir).glob(names["reconciliation"]))
        rounds = sorted(Path(audit_dir).glob(names["rounds"]))
        rounds_eh3d = sorted(Path(audit_dir).glob(names["rounds_extra"]))   # written by another session; read only
    except OSError:
        return out
    now = time.time()
    if recon:
        text = recon[-1].read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"^([A-Z0-9-]+): (\d+) IDs\s+(\{.*\})\s*$", text, re.M):
            try:
                counts = json.loads(match.group(3).replace("'", '"'))
            except ValueError:
                continue
            out["audits"][match.group(1)] = {"ids": int(match.group(2)), "counts": counts}
        out["files"].append({"name": recon[-1].name, "age_days": round((now - recon[-1].stat().st_mtime) / 86400, 1)})
    if rounds:
        text = rounds[-1].read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"^== SERIE ([A-Z0-9]+): (\{.*\})\s*$", text, re.M):
            try:
                out["rounds"][match.group(1)] = json.loads(match.group(2).replace("'", '"'))
            except ValueError:
                continue
        out["files"].append({"name": rounds[-1].name, "age_days": round((now - rounds[-1].stat().st_mtime) / 86400, 1)})
    if rounds_eh3d:
        text = rounds_eh3d[-1].read_text(encoding="utf-8", errors="replace")
        for match in re.finditer(r"^== SERIE ([A-Z0-9-]+): (\{.*\})\s*$", text, re.M):
            try:
                out["rounds"]["EH3D " + match.group(1)] = json.loads(match.group(2).replace("'", '"'))
            except ValueError:
                continue
        out["files"].append({"name": rounds_eh3d[-1].name, "age_days": round((now - rounds_eh3d[-1].stat().st_mtime) / 86400, 1)})
    return out


def minutes(runs_by_repo, now, caps=None):
    """Minutes of the runs of the sample per repository. A repository whose sample is FULL (as long as the lists the monitor asks for) and whose oldest run is still inside the window has more runs than
    the sample shows: its figure is a minimum (`partial24`, `partial7d`), never to be read as the real use (a repository with 151 runs in a day showed the 20 latest)."""
    rows = {}
    for repo, runs in runs_by_repo.items():
        d1 = d7 = n1 = 0
        oldest = None
        for run in runs:
            started = parse_time(run.get("started"))
            if not started:
                continue
            age = (now - started).total_seconds()
            oldest = age if oldest is None else max(oldest, age)
            if age <= 86400:
                d1 += run.get("seconds") or 0
                n1 += 1
            if age <= 7 * 86400:
                d7 += run.get("seconds") or 0
        if d7:
            full = _is_full(repo, runs, caps)
            rows[repo] = {"min24": round(d1 / 60), "min7d": round(d7 / 60), "runs24": n1, "partial24": bool(full and oldest is not None and oldest <= 86400),
                          "partial7d": bool(full and oldest is not None and oldest <= 7 * 86400)}
    return rows


def minutes_budget(mins, eco, cfg):
    """A7: used minutes per ecosystem against the ceilings in cfg['minutes_budget'] ({"hydra": 600}); empty/invalid = no budget.
    Period 'minutes_budget_period': '7d' (default) or '24h'. Level: ok < 80 % <= warn < 100 % <= over."""
    limits = cfg.get("minutes_budget") if isinstance(cfg.get("minutes_budget"), dict) else {}
    key = "min24" if str(cfg.get("minutes_budget_period")) == "24h" else "min7d"
    rows = []
    for name in toolconfig.ecosystem_names():
        limit = limits.get(name)
        if isinstance(limit, bool) or not isinstance(limit, (int, float)) or limit <= 0:
            continue
        used = sum(v.get(key, 0) for repo, v in mins.items() if eco.get(repo) == name)
        pct = round(100.0 * used / limit, 1)
        rows.append({"ecosystem": name, "limit": limit, "used": used, "pct": pct, "period": "24h" if key == "min24" else "7d",
                     "level": "over" if pct >= 100 else ("warn" if pct >= 80 else "ok")})
    return rows


def minutes_by_ecosystem(mins, eco, cfg):
    """A7: Actions minutes used per ecosystem (24 h and 7 d, always, even without a budget) with the ceiling when one is set."""
    limits = cfg.get("minutes_budget") if isinstance(cfg.get("minutes_budget"), dict) else {}
    rows = []
    for name in toolconfig.ecosystem_names():
        part = [v for repo, v in mins.items() if eco.get(repo) == name]
        rows.append({"ecosystem": name, "min24": sum(v["min24"] for v in part), "min7d": sum(v["min7d"] for v in part), "limit": limits.get(name) if isinstance(limits.get(name), (int, float)) else None})
    return rows


def short_list(items, limit=5):
    items = list(items)
    return ", ".join(items[:limit]) + (i18n.t("parte.more", n=len(items) - limit) if len(items) > limit else "")


def build_parte(s):
    """The report, generated by rules (no AI), in the current language (see i18n.py): the important things first."""
    t = i18n.t
    red, stuck = len(s["a2"]["red"]), len(s["a1"]["stuck"])
    new = s["a3"]["new_total"] or 0
    cands = len(s["a5"]["candidates"])
    lines = []
    if s.get("reduced"):
        lines.append({"level": "info", "text": t("parte.reduced")})
    secret = s["a3"]["secret_total"]
    if secret:
        lines.append({"level": "bad", "text": t("parte.urgent_secret", n=secret, repos=short_list(s["a3"]["secret_repos"]))})
    if red:
        lines.append({"level": "bad", "text": t("parte.red", list=short_list(f"{r['repo']} ({r['workflow']})" for r in s["a2"]["red"]))})
    if stuck:
        lines.append({"level": "bad", "text": t("parte.stuck", list=short_list(f"{r['repo']} ({r['name']})" for r in s["a1"]["stuck"]))})
    if s["a1"]["issues"]:
        lines.append({"level": "warn", "text": t("parte.issues", n=len(s["a1"]["issues"]), repos=short_list(sorted({i['repo'] for i in s['a1']['issues']})))})
    high = s["a3"]["high_repos"]
    if high:
        lines.append({"level": "bad", "text": t("parte.high", repos=short_list(high))})
    if s["a3"].get("dependency_alerts_off"):
        off = s["a3"]["dependency_alerts_off"]
        lines.append({"level": "warn", "text": t("parte.dep_off", n=len(off), repos=short_list(off))})
    if s["a3"]["new"]:
        lines.append({"level": "warn", "text": t("parte.new_alerts", list=short_list(f"{k} +{v}" for k, v in s["a3"]["new"].items()))})
    mine = [c for c in s["a5"]["candidates"] if not toolconfig.is_external(toolconfig.ecosystem_of(c["repo"]))]
    theirs = [c for c in s["a5"]["candidates"] if toolconfig.is_external(toolconfig.ecosystem_of(c["repo"]))]
    if mine:
        lines.append({"level": "warn", "text": t("parte.decide_release", list=short_list(f"{c['repo']} ({c['entries']})" for c in mine))})
    if theirs:
        lines.append({"level": "info", "text": t("parte.external_unreleased", list=short_list(f"{c['repo']} ({c['entries']})" for c in theirs))})
    if s["a5"]["pending_sign"]:
        lines.append({"level": "warn", "text": t("parte.pending_sign", hours=s["a5"].get("pending_sign_hours", "N"), list=short_list(f"{g['repo']} ({g['hours']:.0f} {t('unit.h')})" for g in s["a5"]["pending_sign"]))})
    unverified = [g for g in s["a5"]["pending_sign"] if g.get("state") == "signed_local" and g.get("signature_kind") == "release"]
    if unverified:
        lines.append({"level": "warn", "text": t("parte.unverified", list=short_list(
            f"{g['repo']} ({t('parte.sig_bad') if g.get('signature_verified') is False else t('parte.sig_unchecked')})" for g in unverified))})
    if s["a5"].get("signed_unpublished"):
        lines.append({"level": "info", "text": t("parte.signed_unpublished", list=short_list(f"{g['repo']}" for g in s["a5"]["signed_unpublished"]))})
    for b in (s["a7"].get("budget") or []):
        if b["level"] != "ok":
            lines.append({"level": "bad" if b["level"] == "over" else "warn",
                          "text": t("parte.budget_over" if b["level"] == "over" else "parte.budget_warn", eco=b["ecosystem"], used=b["used"], limit=b["limit"], pct=f"{b['pct']:.0f}", period=b["period"])})
    if s["a5"]["green_unreleased"]:
        lines.append({"level": "info", "text": t("parte.green_unreleased", list=short_list(f"{g['repo']}" for g in s["a5"]["green_unreleased"]))})
    prs = s["a4"]["dependabot"]
    if prs:
        majors = sum(1 for p in prs if p["major"])
        conf = sum(1 for p in prs if p["conflict"])
        rel = sum(1 for p in prs if p["touches_release_workflows"])
        old = sum(1 for p in prs if (p["age_days"] or 0) > s["a4"]["stale_days"])
        lines.append({"level": "warn" if (majors or conf) else "info", "text": t("parte.dependabot", n=len(prs), majors=majors, conf=conf, rel=rel, old=old, days=s["a4"]["stale_days"])})
    queue_missing = [q for q in s["a5"].get("sign_queue") or [] if q.get("attestation") is False]
    if queue_missing:
        lines.append({"level": "warn", "text": t("parte.no_attestation", list=short_list(q["repo"] for q in queue_missing))})
    a10 = s.get("a10") or {}
    for sec in a10.get("sections") or []:
        if sec["level"] in ("bad", "warn") and sec["count"]:
            lines.append({"level": sec["level"], "text": t("parte.a10", title=sec["title"], n=sec["count"])})
    tag_rows = next((sec.get("rows") or [] for sec in a10.get("sections") or [] if sec.get("key") == "tag_vs_version"), [])
    ahead = [r[0] for r in tag_rows if len(r) > 4 and t("surf.tag_after") in str(r[4])]
    if ahead:   # a release tag that is ahead of the version of the manifest: the release was cut from a commit whose manifest says an older version
        lines.append({"level": "warn", "code": "tag_vs_manifest", "text": t("parte.tag_vs_manifest", n=len(ahead), list=short_list(ahead))})
    close_rows = next((sec.get("rows") or [] for sec in a10.get("sections") or [] if sec.get("key") == "issue_close"), [])
    if close_rows:   # one line, grouped by repository: the monitor closes nothing, it only suggests (the commands are in the A10 section)
        per_repo = {}
        for row in close_rows:
            per_repo[row[0]] = per_repo.get(row[0], 0) + 1
        lines.append({"level": "info", "code": "issue_close", "text": t("parte.issue_close", n=len(close_rows), list=short_list(f"{r} ({n})" for r, n in sorted(per_repo.items())))})
    lint = s.get("lint") or {}
    if lint.get("enabled") and lint.get("in_report") and (lint["summary"]["bad"] or lint["summary"]["warn"]):
        summary = lint["summary"]
        lines.append({"level": "bad" if summary["bad"] else "warn", "code": "workflow_lint",
                      "text": t("parte.lint", n=summary["findings"], repos=summary["repos"], bad=summary["bad"], warn=summary["warn"], list=short_list(f"{r} ({n})" for r, n in summary["top"]))})
    if lint.get("enabled") and lint.get("in_report") and lint.get("truncated"):      # a file that was not judged whole is never part of a clean answer
        lines.append({"level": "warn", "code": "workflow_lint_cut", "text": t("parte.lint_cut", n=len(lint["truncated"]), list=short_list(lint["truncated"]))})
    a11 = s.get("a11") or {}
    if a11.get("low_health"):
        lines.append({"level": "warn", "text": t("parte.a11_health", limit=a11.get("warn_below"), list=short_list(f"{toolconfig.label_of(h['ecosystem'])} ({h['score']})" for h in a11["low_health"]))})
    if a11.get("behind_repos"):
        lines.append({"level": "info", "text": t("parte.a11_pins", n=len(a11["behind_repos"]), list=short_list(a11["behind_repos"]))})
    minutes_line = ", ".join(f"{m['ecosystem']} {m['min24']}/{m['min7d']}" for m in s["a7"].get("by_ecosystem") or [] if m["min7d"])
    if minutes_line:
        lines.append({"level": "info", "text": t("parte.minutes", list=minutes_line)})
    hyg = [r for r in s["a6"]["rows"] if r["problems"]]
    if hyg:
        lines.append({"level": "warn", "text": t("parte.hygiene", n=len(hyg), list=short_list(f"{r['repo']}" for r in hyg))})
    if s["rate"] and s["rate"]["remaining"] < s["min_rate"]:
        lines.append({"level": "warn", "text": t("parte.rate_low", n=s["rate"]["remaining"])})
    if s["errors"]:
        lines.append({"level": "bad", "text": t("parte.errors", list=short_list((f"{e['section']}: {e['message']}" for e in s["errors"]), 3))})
    if s["loading"]:
        lines.append({"level": "info", "text": t("parte.loading", what=t("parte.starting") if s["loading"] == "starting" else s["loading"])})
    why = []
    if s["loading"]:
        why.append(t("parte.incomplete_loading"))
    if s.get("reduced"):
        why.append(t("parte.incomplete_reduced"))
    if s["errors"]:
        why.append(t("parte.incomplete_errors"))
    unread = len(s["a2"].get("unchecked") or []) or max(0, int(s.get("repos") or 0) - int(s["a3"].get("alerts_checked", s.get("repos") or 0)))
    if not s["loading"] and unread:
        why.append(t("parte.incomplete_unread", n=unread or "?"))
    if why:
        lines.insert(0, {"level": "warn", "code": "incomplete", "text": t("parte.incomplete", why=", ".join(why))})
    pending = s["a5"]["pending_sign"]
    if pending:
        verified = sum(1 for g in pending if g.get("signature_verified") is True)
        bad = sum(1 for g in pending if g.get("signature_verified") is False)
        try:
            from github_actions_monitor.cli import gha_dispatch_all
            build_only = len(gha_dispatch_all.BUILD_ONLY)
        except BaseException:  # noqa: BLE001 - the catalogue is optional here (SystemExit when it is unreadable)
            build_only = 0
        lines.append({"level": "info", "code": "sign_summary", "text": t("parte.sign_summary", pending=len(pending), verified=verified, unchecked=len(pending) - verified - bad, bad=bad, build_only=build_only)})
    paused = (s.get("a10") or {}).get("paused")
    if paused:
        lines.append({"level": "info", "code": "a10_paused", "text": t("parte.a10_paused", remaining=paused.get("remaining"), needed=paused.get("needed"))})
    head_level = "bad" if any(line["level"] == "bad" for line in lines) else ("warn" if any(line["level"] == "warn" for line in lines) else "ok")
    headline = t("parte.headline", red=red, stuck=stuck, new=new, cands=cands)
    if head_level == "ok":
        headline += " " + t("parte.all_ok")
    return [{"level": head_level, "text": headline, "head": True}] + lines


def compute_snapshot(inp):
    """Builds the whole picture from plain inputs (no network): used by the server and by the tests."""
    now, cfg = inp["now"], inp["cfg"]
    repos, eco = inp["repos"], inp["eco"]
    info, alerts, perms = inp["repo_info"], inp["alerts"], inp["perms"]
    runs_by_repo = {r: inp["runs"].get(r, []) for r in repos}
    branches = {r: i.get("branch") for r, i in info.items()}
    data = inp.get("data") or {}
    rate = data.get("rate")
    stuck = [{"repo": r["repo"], "name": r["name"], "seconds": r["seconds"], "url": r["url"], "status": r["status"], "reason": r.get("stuck_reason") or "build", "limit_minutes": r.get("stuck_limit")} for r in data.get("active", []) if r.get("stuck")]
    issues = [{"repo": i["repo"], "number": i["number"], "title": i["title"][:120], "url": i["url"], "labels": i["labels"], "created": i.get("created")} for i in data.get("issues", [])]
    noise = cfg.get("noise") or stuckrule.settings({})
    jam = alert_noise.congestion(stuck, noise["congestion_repos"])      # many repositories wait in the queue at once: GitHub Actions is saturated, one notice and not one alert per repository
    stuck = alert_noise.mark_congested(stuck, jam)
    side = alert_noise.side_run_issues(issues, runs_by_repo, branches, noise["side_run_window_minutes"], surface.workflow_in_title, surface.ISSUE_RUN) if noise["side_run_issues"] else set()
    for issue in issues:
        issue["side_run"] = (issue["repo"], issue["number"]) in side
    ttl = float(cfg.get("a2_resolve_ttl_seconds") or 0)
    resolved = inp.get("a2_resolved") or {}
    extra = a2_resolved_runs(resolved, branches, now.timestamp(), ttl)
    scope = cfg.get("ci_scope") or {}
    reusable_out = []
    red_input = {r: runs + extra.get(r, []) for r, runs in runs_by_repo.items()}
    if scope.get("reusable_out"):      # ci.reusable_out_of_rankings: the old runs of a workflow that only others call do not make the repository red
        red_input, reusable_out = workflow_scope.drop_all(red_input, workflow_scope.reusable_files(inp.get("scans")))
    red = red_workflows(red_input, branches, now.timestamp())      # the age of a red (ci.red_age_days) is measured from the time of the picture, not from the clock
    red, disabled_apart = redrule.split_disabled(red, perms)      # a workflow switched off by hand is not red (ci.disabled_apart)
    redrule.mark_stale(red, set(data.get("errors") or ()), now.timestamp())      # ci.stale_result_hours: information only, never red or green by itself
    jobs_known = inp.get("failed_jobs") or {}
    for row in red:      # which jobs of the run failed, when ci.failed_jobs read them (causes.py)
        found = jobs_known.get(f"{row['repo']}|{row.get('run_id')}")
        if found:
            row["failed_jobs"] = found
    caps = inp.get("sample_caps") or cfg   # the run-list sizes of the monitor (runs_per_repo, cold_runs_per_repo); a test may pass them in cfg
    totals = alert_totals(alerts, info)
    per_repo = {r: [t["codeql"] or 0, t["dependabot"] or 0, t["secret"] or 0] for r, t in totals.items()}
    new = new_alerts_since(inp["history"], inp["today"], per_repo)
    rows = []
    for repo, t in sorted(totals.items()):
        if any(t[k] for k in ("codeql", "dependabot", "secret")):
            entry = alerts.get(repo) or {}
            at = entry.get("read_at") or entry.get("at")
            old = isinstance(at, (int, float)) and now.timestamp() - at > 2 * cfg.get("alerts_hot_seconds", DEFAULTS["alerts_hot_seconds"])
            rows.append({"repo": repo, **t, "read_at": read_iso(entry), **({"stale": True} if old else {})})
    sev_high = lambda sev: sev.get("critical", 0) + sev.get("high", 0)  # noqa: E731
    codeql_list = []
    for repo, a in alerts.items():
        for item in a.get("codeql") or []:
            codeql_list.append({"repo": repo, **item})
    order = {"critical": 0, "high": 1, "error": 2, "medium": 3, "warning": 4, "low": 5}
    codeql_list.sort(key=lambda x: (order.get((x.get("severity") or "").lower(), 9), x["repo"]))
    unavailable = [r for r, a in alerts.items() if a.get("codeql") is None]
    bots = [b for b in (cfg.get("dependency_bots") or DEPENDENCY_BOTS) if isinstance(b, str)]
    prs_all = [classify_pr(repo, pr, now, bots) for repo, i in info.items() for pr in i.get("prs", [])]
    bots_apart = cfg.get("bots_apart") is True
    dep_prs = sorted((p for p in prs_all if p["dependabot"]), key=lambda p: -(p["age_days"] or 0))
    releases = {r: i.get("release") for r, i in info.items() if i.get("release")}
    ages = {}
    for repo, rel in releases.items():
        published = parse_time(rel.get("publishedAt"))
        ages[repo] = (now - published).total_seconds() / 86400 if published else None
    candidates = release_candidates_rule({r: n for r, n in inp["unreleased"].items() if r in info}, ages, cfg["candidate_days"], cfg["candidate_min_entries"], cfg["skip_candidate_prefixes"], inp.get("unreleased_notes"))
    live_targets = {n: t for n, t in (inp.get("targets") or {}).items() if t.get("repo", n) in info}
    green = green_without_release(live_targets, runs_by_repo, releases, branches)
    states = signstate.target_states(live_targets, runs_by_repo, releases, eco, inp.get("local"), now, branches,
                                     require_verified=bool(cfg.get("require_verified_signature", True)))
    by_key = {(x["repo"], x["workflow"]): x for x in states}
    # local records of the batches/signing lower the alert without waiting for GitHub: published -> gone; signed with the release key -> only the publication is missing
    green = [g for g in green if not (by_key.get((g["repo"], g["workflow"])) or {}).get("published")]
    signed_wait = []
    for g in green:
        st = by_key.get((g["repo"], g["workflow"])) or {}
        g.update({"state": st.get("state", "built_on_gha"), "last_build_at": st.get("last_build_at"), "signature_kind": st.get("signature_kind", "none"),
                  "signature_verified": st.get("signature_verified", "unknown"), "last_signed_at": st.get("last_signed_at"), "run_id": st.get("run_id")})
        if st.get("state") == "signed_local" and st.get("signature_kind") == "release" and st.get("trusted"):
            signed_wait.append(g)
    unsigned = [g for g in green if g not in signed_wait]
    queue = signstate.sign_queue(states, inp.get("finalize_fn"))
    queue, sign_cleared = signstate.apply_probe(queue, inp.get("sign_probe") or {}, releases)      # dry runs and versions already published and signed are not offered for signing
    cleared_runs = {c["run_id"] for c in sign_cleared}
    unsigned = [g for g in unsigned if g.get("run_id") not in cleared_runs]
    reduced = bool(inp.get("reduced"))
    if reduced:   # no local workspace: there are no local signing records, so nothing can be said about what is waiting to be signed
        queue, unsigned, signed_wait = [], [], []
    hyg_rows, pending = [], 0
    forks = [r for r in info if (info.get(r) or {}).get("fork")]      # a fork without a CI of its own is not judged: its files, its licence and its inherited jobs are those of the upstream (fork_ci.py)
    idle = set(fork_ci.idle_forks(forks, runs_by_repo, set(a2_full_sample(runs_by_repo, caps)), now.timestamp(), dict(fork_ci.POLICY)))
    for repo in sorted(info):
        p = perms.get(repo)
        if repo in idle:
            hyg_rows.append({"repo": repo, "problems": [], "unknown": [], "checked": bool(p), "skipped": "fork", "protection": None})
            continue
        if not p:
            pending += 1
        hyg = dict(cfg.get("hygiene") or HYGIENE_DEFAULTS)
        left = excluded_checks(hyg, repo, ((data.get("repo_meta") or {}).get(repo) or {}).get("private"))
        hyg["skip"] = sorted(set(hyg.get("skip") or []) | left)
        probs, unk = hygiene_review(info[repo], p, cfg["required_files"], hyg, inp.get("org_files"))
        countdown = schedule_countdown(info[repo], ((data.get("repo_meta") or {}).get(repo) or {}).get("private"), (inp.get("scans") or {}).get(repo), runs_by_repo.get(repo),
                                       cfg.get("schedule_countdown_after_days", DEFAULTS["schedule_countdown_after_days"]), now)
        if countdown and "schedule" in set(hyg["skip"]):
            countdown = None      # the check of the scheduled workflows is left out: its countdown too
        if countdown and any(code == "schedule" for code, _text in probs) and countdown["days_left"] == 0:
            countdown = None      # already switched off and already said
        hyg_rows.append({"repo": repo, "problems": [{"code": c, "text": t} for c, t in probs], "unknown": [{"code": c, "text": t} for c, t in unk], "checked": bool(p), "read_at": read_iso(p),
                         "protection": protection_source((p or {}).get("branch_rules")), **({"info": [countdown]} if countdown else {})})
    mins = minutes(runs_by_repo, now, caps)
    errors = [{"section": k, "message": v["message"], "at": v["at"]} for k, v in sorted(inp["errors"].items())]
    sev_total = {"critical": 0, "high": 0}
    for t in totals.values():
        for k in sev_total:
            sev_total[k] += t["sev"].get(k, 0)
    a2_details, a2_repos = a2_resolution(a2_missing(runs_by_repo, caps, inp.get("scans")), resolved, now.timestamp(), ttl, inp.get("a2_pending_reason") or "pending")
    s = {
        "generated": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "enabled": True, "loading": inp.get("loading", ""),
        "cache_age_seconds": inp.get("cache_age"), "reduced": reduced, "language": i18n.language(), "repos": len(repos), "ecosystems": {r: eco.get(r, "other") for r in repos},
        "public": sorted(r for r in repos if ((data.get("repo_meta") or {}).get(r) or {}).get("private") is False),
        "rate": rate, "min_rate": cfg["min_rate_remaining"], "errors": errors, "ai": inp.get("ai"),
        "a1": {"stuck": stuck, "issues": issues, "congestion": jam, "stuck_minutes": data.get("stuck_minutes"), "ghosts": list(data.get("ghosts") or [])[:200],
               "ghost_days": ((data.get("figures") or {}).get("ghost_days"))},
        "a2": {"red": red, "disabled_by_hand": [{"repo": r["repo"], "workflow": r["workflow"]} for r in disabled_apart][:200], "groups": causes.groups(red), "workflows_checked": sum(1 for r in repos for _ in {workflow_key(x) for x in runs_by_repo.get(r, []) if not redrule.is_dynamic(x)}),
               "services": redrule.service_rows([x for r in repos for x in runs_by_repo.get(r, [])], now.timestamp())[:200],
               "unchecked": a2_unchecked(runs_by_repo), "full_sample": a2_full_sample(runs_by_repo, caps),
               "reusable_out": reusable_out[:200], "orphans": workflow_scope.orphans(perms, inp.get("scans"), scope.get("orphans") is True),
               "inconclusive": a2_repos, "inconclusive_workflows": a2_labels(a2_details), "inconclusive_details": a2_details},
        "a3": {"rows": rows, "clean": sorted(r for r in totals if r in alerts and not any(per_repo[r])), "codeql_total": sum(t["codeql"] or 0 for t in totals.values()), "dependabot_total": sum(t["dependabot"] or 0 for t in totals.values()),
               "dependency_alerts_off": sorted(r for r, i in info.items() if i.get("vuln_enabled") is False),
               "secret_total": sum(t["secret"] or 0 for t in totals.values()), "secret_repos": [r for r, t in sorted(totals.items()) if t["secret"]],
               "high_repos": [r for r, t in sorted(totals.items()) if sev_high(t["sev"])], "severity": sev_total, "severity_all": trend_day.severities(totals),
               "new": new or {}, "new_total": (sum(new.values()) if new is not None else None), "has_reference": new is not None,
               "codeql": codeql_list[:200], "unavailable": len(unavailable), "alerts_checked": sum(1 for a in alerts.values() if a.get("at")),
               "trend": {**{k: trend(inp["history"], k) for k in ("codeql", "dependabot", "secret", "prs", "red", "candidates")}, **{k: trend_gaps(inp["history"], k) for k in EXTRA_SERIES}, "min_repo": trend_day.repo_series(inp["history"]), "releases": trend_day.release_marks(inp["history"]), "workflows": trend_day.workflow_marks(inp["history"]),
                         "thresholds": {"ci_green_pct": cfg.get("trend_green_pct", 90), "health": cfg.get("trend_health", 70), "quota_used_pct": cfg.get("trend_quota_pct", 80)}, "versions": [(inp["history"].get("days") or {}).get(d, {}).get("version") for d in sorted(inp["history"].get("days") or {})]}},
        "a4": {"dependabot": dep_prs, "other": sum(1 for p in prs_all if not p["dependabot"] and not (bots_apart and p["bot"])), "other_bots": sum(1 for p in prs_all if not p["dependabot"] and p["bot"]),
               "stale_days": cfg["stale_pr_days"]},
        "tool_version": TOOL_VERSION,
        "a5": {"candidates": candidates, "green_unreleased": green, "pending_sign": [{**g, "pending_sign_hours": g["hours"]} for g in pending_sign(unsigned, now, cfg["pending_sign_hours"])],
               "pending_sign_hours": cfg["pending_sign_hours"], "states": states, "sign_queue": queue, "sign_cleared": sign_cleared, "signed_unpublished": signed_wait,
               "versions": sorted(({"repo": r, "tag": rel.get("tagName"), "published": rel.get("publishedAt")} for r, rel in releases.items()), key=lambda x: x["repo"]),
               "days": cfg["candidate_days"]},
        "a6": {"rows": hyg_rows, "pending": pending, "unknown": sum(1 for r in hyg_rows if r["unknown"]), "forks_idle": sorted(idle)},
        "a7": {"rows": sorted(({"repo": r, **v} for r, v in mins.items()), key=lambda x: -x["min24"]), "total24": sum(v["min24"] for v in mins.values()),
               "total7d": sum(v["min7d"] for v in mins.values()), "partial24": sum(1 for v in mins.values() if v.get("partial24")), "partial7d": sum(1 for v in mins.values() if v.get("partial7d")), "api": inp.get("api"), "budget": minutes_budget(mins, eco, cfg),
               "day": trend_day.build(runs_by_repo, now, inp.get("surface_raw"), totals, mins), "release_days": trend_day.release_days(releases)},
        "a8": inp.get("audits") or {"audits": {}, "rounds": {}, "files": []},
        "a9": inp.get("roadmaps") or {"boards": [], "level": "unknown"},
    }
    s["a7"]["by_ecosystem"] = minutes_by_ecosystem(mins, eco, cfg)
    s["a10"] = surface.build({"bots_apart": bots_apart, "now": now, "cfg": cfg["surface"], "repos": repos, "eco": eco, "repo_info": info, "alerts": alerts, "perms": perms, "runs": runs_by_repo,
                              "branches": branches, "scans": inp.get("scans"), "raw": inp.get("surface_raw"), "globals": inp.get("surface_glob"), "red": red,
                              "issues": issues, "prs": prs_all, "states": states, "queue": queue, "loading": inp.get("loading")})
    att = (inp.get("surface_glob") or {}).get("attestation") or {}
    for q in queue:   # existence of the build attestation (no signature check): True | False | "unknown" | None = not looked up
        q["attestation"] = att.get(f"{q['repo']}|{q.get('run_id')}")
    real_stuck = [r for r in stuck if not r.get("congested")]
    real_issues = [i for i in issues if not i.get("side_run")]
    s["a1"]["level"] = "bad" if (real_stuck or real_issues) else ("warn" if (stuck or issues) else "ok")      # a saturated queue and a side-branch attempt are watched, not failures
    # unknown is not green: a repository with no run data at all could not be checked
    s["a2"]["level"] = "bad" if red else ("unknown" if (s["a2"]["unchecked"] or (cfg.get("a2_full_sample_unknown", True) and s["a2"]["inconclusive"])) else "ok")
    s["a3"]["level"] = "bad" if (s["a3"]["secret_total"] or s["a3"]["high_repos"]) else ("warn" if (s["a3"]["codeql_total"] or s["a3"]["dependabot_total"]) else "ok")
    s["a4"]["level"] = "warn" if any(p["major"] or p["conflict"] for p in dep_prs) else ("info" if dep_prs else "ok")
    s["a5"]["level"] = "warn" if (candidates or s["a5"]["pending_sign"]) else ("info" if green else "ok")
    s["upstream"] = upstream.build(inp.get("upstream") or {}, forks, cfg.get("upstream") or upstream.settings({}), now.timestamp(), inp.get("upstream_calls") or 0)
    s["a6"]["level"] = "warn" if any(r["problems"] for r in hyg_rows) else ("info" if pending else ("unknown" if any(r["unknown"] for r in hyg_rows) else "ok"))
    s["a7"]["level"] = "warn" if ((rate and rate["remaining"] < cfg["min_rate_remaining"]) or any(b["level"] != "ok" for b in s["a7"]["budget"])) else "ok"
    s["a8"]["level"] = "info"
    s["a9"]["level"] = s["a9"].get("level", "unknown")
    s["a10"]["level"] = s["a10"].get("level", "unknown")
    s["a10"]["paused"] = inp.get("surface_paused")
    s["a11"] = readiness.build(inp, s, cfg.get("readiness") or readiness.DEFAULTS)
    s["a11"]["level"] = s["a11"].get("level", "unknown")
    lint = inp.get("lint")
    if lint and idle:      # the workflow files of a fork nobody works on are the ones of the upstream
        left = {r: items for r, items in lint["by_repo"].items() if r not in idle}
        lint = {**lint, "by_repo": left, "summary": lint_workflows.summarize(left)}
    s["lint"] = {"enabled": False} if not lint else {"enabled": True, "summary": lint["summary"], "truncated": lint.get("truncated") or [], "in_report": lint.get("in_report", True), "coverage": lint.get("coverage"), "maintenance": lint.get("maintenance"), "policy": lint.get("policy"),
                                                    "rows": [dict({k: v for k, v in f.items() if k != "snippet"}, repo=r) for r, items in sorted(lint["by_repo"].items()) for f in items][:200]}      # the extract of a file never reaches the page
    for key in ("a3", "a4", "a5", "a6"):  # an "ok" with the data still loading would be a false green
        if s[key]["level"] == "ok" and (inp.get("loading") or not info or (key == "a3" and s["a3"]["alerts_checked"] < len(info))):
            s[key]["level"] = "unknown"
    s["totals"] = {"red": len(red), "stuck": len(stuck), "new_alerts": s["a3"]["new_total"] or 0, "candidates": len(candidates), "prs": len(dep_prs),
                   "codeql": s["a3"]["codeql_total"], "dependabot": s["a3"]["dependabot_total"], "secret": s["a3"]["secret_total"]}
    s["by_ecosystem"] = ecosystem_summary(s, eco)
    s["parte"] = build_parte(s)
    s["level"] = s["parte"][0]["level"]
    return s


# ---------- collector ----------

def repo_query(file_names):
    aliases = " ".join(f'f{i}:object(expression:"HEAD:{name}"){{id}}' for i, name in enumerate(file_names))
    return ("query($after:String){rateLimit{remaining cost} repositoryOwner(login:\"%s\"){repositories(first:15,after:$after,ownerAffiliations:OWNER,isArchived:false)"
            "{totalCount pageInfo{hasNextPage endCursor} nodes{name pushedAt createdAt isFork hasVulnerabilityAlertsEnabled licenseInfo{key} defaultBranchRef{name target{oid}} latestRelease{tagName publishedAt isDraft releaseAssets(first:100){nodes{name}}}"
            " vulnerabilityAlerts(states:OPEN,first:50){totalCount nodes{createdAt securityVulnerability{severity}}}"
            " pullRequests(states:OPEN,first:10){nodes{number title url author{login __typename} createdAt isDraft mergeable reviewDecision commits(last:1){nodes{commit{statusCheckRollup{state}}}} files(first:20){nodes{path}}}}"
            " rulesets(first:5){nodes{name enforcement}} labels(first:20,query:\"dependencies\"){nodes{name}} dep_label:label(name:\"dependencies\"){name} %s}}}}") % (toolconfig.github_owner(), aliases)


def fork_pushed(node):
    """The time of the last push of a repository, except for a fork that has not been pushed since it was made: a fork inherits the `pushedAt` of its upstream when it is created (693 of 722 forks of a
    measured account have it before their own creation), so that date says nothing about the work of the owner and a new fork would look like the most active repository of the account."""
    pushed, created = node.get("pushedAt"), node.get("createdAt")
    if node.get("isFork") is True and isinstance(pushed, str) and isinstance(created, str) and pushed <= created:
        return None
    return pushed


def parse_repo_node(node, file_names):
    rel = node.get("latestRelease")
    sev, hi = {}, []
    for v in (node.get("vulnerabilityAlerts") or {}).get("nodes") or []:
        key = ((v.get("securityVulnerability") or {}).get("severity") or "?").lower()
        sev[key] = sev.get(key, 0) + 1
        if key in ("critical", "high") and len(hi) < 20:
            hi.append({"sev": key, "created": v.get("createdAt")})
    return {
        "name": node["name"], "pushed": fork_pushed(node), "fork": node.get("isFork") is True, "branch": (node.get("defaultBranchRef") or {}).get("name") or "main", "head_oid": ((node.get("defaultBranchRef") or {}).get("target") or {}).get("oid") or "",
        "release": {"tagName": rel["tagName"], "publishedAt": rel["publishedAt"],
                    "asset_flags": signstate.asset_flags([n.get("name", "") for n in (rel.get("releaseAssets") or {}).get("nodes") or []])} if rel and not rel.get("isDraft") else None,
        "vuln_total": (node.get("vulnerabilityAlerts") or {}).get("totalCount", 0), "vuln_sev": sev,
        "vuln_enabled": node.get("hasVulnerabilityAlertsEnabled"), "vuln_hi": hi,
        "prs": (node.get("pullRequests") or {}).get("nodes") or [],
        "rulesets": (node.get("rulesets") or {}).get("nodes") or [],
        "license": (node.get("licenseInfo") or {}).get("key"),
        # the search of labels of GitHub misses a label that exists (EH3D-PHOENIX-3DP had it and the search returned nothing), so the exact lookup by name is asked too
        "label_dependencies": bool(node.get("dep_label")) or any((l.get("name") or "").lower() == "dependencies" for l in (node.get("labels") or {}).get("nodes") or []),
        "files": {name: bool(node.get(f"f{i}")) for i, name in enumerate(file_names)},
    }


def slim_alert(a):
    rule = a.get("rule") or {}
    inst = a.get("most_recent_instance") or {}
    loc = inst.get("location") or {}
    return {"number": a.get("number"), "rule": rule.get("id"), "description": (rule.get("description") or "")[:160],
            "severity": rule.get("security_severity_level") or rule.get("severity") or "?", "path": loc.get("path"), "line": loc.get("start_line"),
            "url": a.get("html_url"), "created": a.get("created_at"), "message": ((inst.get("message") or {}).get("text") or "")[:300]}


class Sentinel:
    def __init__(self, ctx, config):
        self.ctx = ctx
        self.config = config
        self.cfg = sentinel_config(config)
        self.ai_cfg = sentinel_ai.ai_config(config)
        self.ai_store = sentinel_ai.Store()
        self.lock = threading.RLock()
        self.repo_info, self.alerts, self.perms, self.unreleased = {}, {}, {}, {}
        self.upstream, self.upstream_calls = {}, []      # fork -> what its original repository shows (data_pipeline/upstream.py); the times of the requests of the last hour
        self.org_files = {"at": 0.0, "names": None}      # root files of the `.github` repository of the owner (the defaults of the organisation); None = not read
        self.local_versions = {}
        self.unreleased_notes = {}
        self.changelog_cache = {}      # repo -> (references of origin and head on GitHub, what was read of the clone)
        self.pins_cache = {"at": 0.0, "value": None}
        self.lint_cache = {"at": 0.0, "value": None, "version": -1}
        self.lint_busy = threading.Lock()      # one scan at a time: the cycle and every request of the AI state ask for it
        self.lint_spawn = threading.Lock()      # one thread of the scan at a time (see _lint_view)
        self.lint_thread = None
        self.read_lock = threading.Lock()      # one reading at a time of the files the picture needs (pins, audits, signed folders); never taken while holding self.lock
        self.action_health = None      # the look-up of archived actions of the rule `archived_action` (lint.maintenance), made on the first scan that needs it
        self.remote = remote_workflows.Reader(lambda endpoint: self._gh("api", endpoint, retries=1), toolconfig.github_owner)      # workflow files read without a clone (lint.source)
        self.sparse = {"running": False, "done": {}, "version": 0}      # repo -> {"at", "ok", "reason"} of the sparse clones of .github
        self.errors = {}
        self.calls = []
        self.gql_at = 0.0
        self.gql_cursor = None
        self.loading = "starting"
        self.saved_at = None
        self.history = self._load(HISTORY_FILE, {"days": {}})
        if not isinstance(self.history.get("days"), dict):
            self.history = {"days": {}}
        dispatch = self._load_dispatch()
        self.targets = dict(dispatch.TARGETS) if dispatch else {}
        self.finalize_fn = (lambda name, run_id, _m=dispatch: _m.finalize_command(name, run_id)) if dispatch else None   # the command `gha_dispatch_all.py finalize` prints
        self.local_cache = {"at": 0.0, "value": {"signed": {}, "batches": {}}}
        self.surface = surface.Collector(lambda *a, **k: self._gh(*a, **k), GITHUB_DIR, self.cfg["surface"])   # A10: cold calls and local scans, see surface.py
        self.last_snap = None
        self.surface_paused = None   # {"remaining", "needed"} while A10 waits for the allowance, else None
        self.sign_probe = {}         # "repo|run id" -> what was found about a run of the signing queue (signstate.probe_of): dry run, draft releases, published tags
        self.failed_jobs = {}        # "repo|run id" -> the failed jobs of that red run, grouped (causes.summarize_jobs), see _failed_jobs_tick
        self.known_workflows = {}    # (repo, workflow) -> when it was last in the sample (the count of A2)
        self.a2_resolved = {}        # "repo|workflow file" -> last run on the default branch (or none), see _a2_resolve_tick
        self.tick_began = None       # when the tick in progress began (None between ticks): the calls of the tick are counted from here
        self.a2_reason = "pending"   # why an unresolved workflow is still unresolved: "pending" (waiting its turn) or "quota"
        self.wf_asked = {}           # repository -> when its commits on the workflow files were last read (trend_workflow_marks): not asked again before trend_workflow_marks_hours
        self.a2_listed = {}          # repository -> when the listing of its last runs was read for the batch way: not asked again before the TTL, whatever it brought
        self.backoff = {}            # question -> (failures in a row, not before): a question that failed is not asked again in the next turn (see _failed_question)
        self.dirty = False
        self.audit_cache = {"at": 0.0, "value": None}
        self.feed = events.Feed(notify_command=self.cfg.get("notify_command"))   # one JSON line per change, for whoever follows events_monitor.jsonl
        self.roadmaps = roadmap_a9.Watcher(ctx["gh"], GITHUB_DIR / toolconfig.github_owner())   # A9: refreshed in its own thread, nothing is written
        cached = self._load(CACHE_FILE, {})
        if cached:
            def mapping(key):      # a cache written by hand or cut in half must not take the sentinel down: only dictionaries are taken
                return cached.get(key) if isinstance(cached.get(key), dict) else {}
            self.repo_info, self.alerts, self.perms = mapping("repo_info"), mapping("alerts"), mapping("perms")
            for entry in self.alerts.values():      # a finding kept from the last run is asked again in the first turn: it may have been closed while the monitor was off
                if isinstance(entry, dict) and (entry.get("codeql") or entry.get("secret")):
                    entry.setdefault("read_at", entry.get("at"))
                    entry["at"] = 0
            self.unreleased, self.saved_at = mapping("unreleased"), cached.get("saved")
            self.local_versions = mapping("local_versions")
            self.unreleased_notes = mapping("unreleased_notes")
            self.upstream = mapping("upstream")
            if isinstance(cached.get("upstream_calls"), list):
                self.upstream_calls = [float(t) for t in cached["upstream_calls"][:1000] if isinstance(t, (int, float)) and not isinstance(t, bool) and time.time() - 3600 < t <= time.time() + 60]
            if isinstance(cached.get("org_files"), dict) and isinstance(cached["org_files"].get("names"), list):
                self.org_files = {"at": float(cached["org_files"].get("at") or 0.0), "names": [str(n) for n in cached["org_files"]["names"]][:400]}
            self.surface.load(cached.get("surface"))
            if isinstance(cached.get("a2_resolved"), dict):
                self.a2_resolved = cached["a2_resolved"]

    # -- helpers
    BACKOFF_SECONDS = (300, 1800, 21600)      # after the first failure of a question, after the second, after the third and the following ones

    def _failed_question(self, key, now=None):
        """Writes down that the question `key` failed: it is not asked again for 5 minutes, then 30, then 6 hours (the others go first)."""
        now = time.time() if now is None else now
        with self.lock:
            tries = (self.backoff.get(key) or (0, 0.0))[0] + 1
            self.backoff[key] = (tries, now + self.BACKOFF_SECONDS[min(tries, len(self.BACKOFF_SECONDS)) - 1])
            if len(self.backoff) > 5000:
                for old in [k for k, (_n, until) in self.backoff.items() if until < now][:2500]:
                    self.backoff.pop(old, None)

    def _answered_question(self, key):
        with self.lock:
            self.backoff.pop(key, None)

    def _waiting_question(self, key, now=None):
        """True while the question `key` is inside the wait that follows its last failure."""
        now = time.time() if now is None else now
        return (self.backoff.get(key) or (0, 0.0))[1] > now

    @staticmethod
    def _load(path, default):
        try:
            value = state_io.load_json(path)
        except (OSError, ValueError):
            return default
        return value if isinstance(value, type(default)) else default      # a file of the wrong shape (a list, a number) is as good as no file

    @staticmethod
    def _save(path, value):
        try:
            state_io.save_text(path, json.dumps(value, ensure_ascii=False))
        except OSError:
            pass

    @staticmethod
    def _load_dispatch():
        """The batch module (targets come from targets.json, validated there); None when it cannot be loaded."""
        try:
            spec = importlib.util.spec_from_file_location("gha_dispatch_all", paths.PACKAGE / "cli" / "gha_dispatch_all.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
        except (Exception, SystemExit):   # a broken targets.json must not stop the sentinel
            return None

    @classmethod
    def _load_targets(cls):
        mod = cls._load_dispatch()
        return dict(mod.TARGETS) if mod else {}

    def _local(self):
        """Local signing records (batches + signed folders), cached 60 s: plain file reads, no network."""
        if time.time() - self.local_cache["at"] > 60:
            try:
                self.local_cache = {"at": time.time(), "value": signstate.local_records(SIGNED_DIR, sigverify.pinned_keys(GITHUB_DIR, (self.cfg.get("signature_pubkeys") if isinstance(self.cfg.get("signature_pubkeys"), dict) else {})))}
            except Exception as error:   # never stop the picture for a local file
                degraded.note("sentinel.local", error)
                self.local_cache = {"at": time.time(), "value": {"signed": {}, "batches": {}}}
        return self.local_cache["value"]

    def _pins(self, repos, eco):
        """A11 dependency pins: plain file reads of the local clones, cached `pins.refresh_seconds` (600 by default); nothing without a workspace."""
        cfg = self.cfg["readiness"]["pins"]
        if not workspace.has_workspace() or not cfg.get("sources"):
            return read_none(cfg)
        if self.pins_cache["value"] is None or time.time() - self.pins_cache["at"] > cfg["refresh_seconds"]:
            try:
                value = readiness.read_pins(GITHUB_DIR, repos, lambda r: eco.get(r) or toolconfig.ecosystem_of(r), cfg)
            except Exception as error:   # a pin file must never stop the picture
                degraded.note("sentinel.pins", error)
                value = read_none(cfg)
            self.pins_cache = {"at": time.time(), "value": value}
        return self.pins_cache["value"]

    def _lint(self, repos):
        """The workflow linter over the local clones (plain file reads, cached `lint.refresh_seconds`); None when it is off or there is no workspace."""
        cfg = lint_workflows.settings(self.config)
        if not cfg["enabled"] or (not workspace.has_workspace() and cfg["source"] == "clone"):
            return None
        version = (self.remote.version, self.sparse["version"])
        if self.lint_cache["value"] is None or time.time() - self.lint_cache["at"] > cfg["refresh_seconds"] or self.lint_cache.get("version") != version:
            if not self.lint_busy.acquire(blocking=False):
                if self.lint_cache["value"] is not None:
                    return self.lint_cache["value"]      # the previous picture: the scan that is running will replace it
                with self.lint_busy:
                    return self.lint_cache["value"]      # the first one: wait for it instead of reading every clone twice
            try:
                clones = self._clone_repos(repos)
                if cfg["ignore_errors"]:
                    degraded.note("sentinel.lint_ignore", ValueError("; ".join(cfg["ignore_errors"][:5])))
                mainsource.warm([GITHUB_DIR / r for r in clones])      # the first scan after a start (or an update) reads every clone: several at a time
                health, cut = self._action_health(cfg), []
                by_repo = lint_workflows.scan_clones(GITHUB_DIR, clones, cfg["rules"], cfg.get("ignore"), health, cut) if clones else {}
                sparse = [r for r in repos if r not in clones and (self._sparse_root() / r / ".github" / "workflows").is_dir()] if cfg["source"] == "sparse" else []
                if sparse:
                    by_repo.update(lint_workflows.scan_clones(self._sparse_root(), sparse, cfg["rules"], cfg.get("ignore"), health, cut))
                if cfg["source"] == "auto":
                    by_repo.update(lint_workflows.lint_remote(self.remote, [r for r in repos if r not in clones], cfg["rules"], cfg.get("ignore"), health, cut))
                value = {"by_repo": by_repo, "truncated": sorted(cut), "summary": lint_workflows.summarize(by_repo), "in_report": cfg["in_report"], "policy": cfg["policy"],
                         "coverage": remote_workflows.coverage(self.remote, repos, clones, sparse, cfg["source"]), "maintenance": health.summary() if health else None}
                self.lint_cache = {"at": time.time(), "value": value, "version": version}
                if value and (value.get("maintenance") or {}).get("skipped"):      # some actions were not read for lack of budget: look again soon, not in an hour
                    self.lint_cache["at"] = time.time() - cfg["refresh_seconds"] + 120
            except Exception as error:   # a workflow file must never stop the picture
                degraded.note("sentinel.lint", error)
                self.lint_cache = {"at": time.time(), "value": None, "version": version}
            finally:
                self.lint_busy.release()
        return self.lint_cache["value"]

    def _lint_view(self, repos):
        """What the snapshot shows of the linter: the last picture, at once. A scan that is due runs in a thread of its own (one at a time) and replaces the picture when it ends, so nobody who asks
        for the snapshot (the page, the panels, the cycle) waits for the reading of every clone: the first scan after a start took minutes on a busy computer and the page showed nothing behind it.
        None until the first scan ends. `_lint` is the same scan for whoever wants to wait for it (the commands and the tests)."""
        cfg = lint_workflows.settings(self.config)
        if not cfg["enabled"] or (not workspace.has_workspace() and cfg["source"] == "clone"):
            return None
        cache = self.lint_cache
        due = cache["value"] is None or time.time() - cache["at"] > cfg["refresh_seconds"] or cache.get("version") != (self.remote.version, self.sparse["version"])
        if due:
            with self.lint_spawn:
                if not (self.lint_thread and self.lint_thread.is_alive()) and not self.lint_busy.locked():
                    self.lint_thread = threading.Thread(target=self._lint_background, args=(list(repos),), daemon=True, name="lint-scan")
                    self.lint_thread.start()
        return self.lint_cache["value"]

    def _lint_background(self, repos):
        try:
            self._lint(repos)
        except Exception as error:   # noqa: BLE001 - a scan that fails leaves the previous picture
            degraded.note("sentinel.lint", error)

    def _action_health(self, cfg):
        """The look-up of archived and unmaintained actions for this scan of the linter (rule `archived_action`, information only), or None when the rule is off. Reading costs calls of the shared allowance:
        the reads of a scan are capped by `lint.maintenance.max_calls_per_tick`, by the hourly budget of the Sentinel and by the same gate of the allowance as A10; without budget only what is already known is used."""
        if not any((cfg["rules"].get(r) or {}).get("enabled") for r in ("archived_action", "repo_jacking", "ref_version_mismatch", "impostor_commit", "image_index_digest", "image_stale_digest")):
            return None
        mine = cfg["maintenance"]
        if self.action_health is None:
            self.action_health = action_health.Health(lambda endpoint: self._gh("api", endpoint, retries=1))
        self.action_health.configure(mine["inactive"], mine["inactive_years"], mine["refresh_seconds"])
        rate = (self.ctx["data_fn"]() or {}).get("rate")
        low = bool(rate and rate["remaining"] < self.cfg["min_rate_remaining"] * self.cfg["surface"]["min_rate_factor"])
        self.action_health.begin(0 if low else min(mine["max_calls_per_tick"], self._budget()))
        return self.action_health

    def _export_ci_red(self, snap):
        try:
            ci_red.export(snap, self.cfg, AUDIT_DIR)
        except Exception as error:   # an export problem never stops the sentinel
            degraded.note("sentinel.export", error)
            pass

    def error(self, section, message):
        with self.lock:
            self.errors[section] = {"message": str(message)[:200], "at": datetime.now(timezone.utc).strftime("%H:%M:%S")}

    def ok(self, section):
        with self.lock:
            self.errors.pop(section, None)

    def _gh(self, *args, **kw):
        with self.lock:
            self.calls.append(time.time())
            self.calls = [t for t in self.calls if t > time.time() - 3600]
        return self.ctx["gh"](*args, **kw)

    def calls_last_hour(self):
        with self.lock:
            return len([t for t in self.calls if t > time.time() - 3600])

    # -- collection
    def refresh_graphql(self):
        files = sorted({name for group in self.cfg["required_files"] for name in group})
        query = repo_query(files)
        watched = set(self.ctx["repos_fn"]())
        seen, after = {}, self.gql_cursor  # a failed pass resumes where it stopped
        while True:
            args = ["api", "graphql", "-f", "query=" + query] + (["-f", "after=" + after] if after else [])
            self.gql_cursor = after
            data = self._gh(*args, retries=3)["data"]
            page = data["repositoryOwner"]["repositories"]
            with self.lock:
                for node in page["nodes"]:
                    if node["name"] in watched:
                        seen[node["name"]] = parse_repo_node(node, files)
                        self.repo_info[node["name"]] = seen[node["name"]]
                self.loading = f"{len(seen)}/{len(watched)}"
            if not page["pageInfo"]["hasNextPage"]:
                break
            after = page["pageInfo"]["endCursor"]
        self.gql_cursor = None
        with self.lock:
            for gone in [r for r in self.repo_info if r not in watched]:
                self.repo_info.pop(gone, None)
            self.loading = ""
        self._scan_changelogs()
        self.gql_at = time.time()
        self.ok("graphql")

    def _scan_changelogs(self):
        try:
            spec = importlib.util.spec_from_file_location("release_candidates", paths.PACKAGE / "cli" / "release_candidates.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)

            def one(repo):
                clone = GITHUB_DIR / repo
                if not (toolconfig.is_ours(repo) and (clone / ".git").exists()):
                    return repo, None
                key = (mainsource._remote_signature(clone), (self.repo_info.get(repo) or {}).get("head_oid"))
                kept = self.changelog_cache.get(repo)
                if key[0] is not None and kept and kept[0] == key:
                    return repo, kept[1]
                text, note = mainsource.read_changelog(clone)   # the default branch of the remote, not the branch the clone happens to be on
                if text is None:
                    return repo, None
                from_main = not note      # read from main: say so when the last fetch of the clone is behind what GitHub has (the monitor never fetches in a clone)
                if from_main:
                    note = mainsource.behind_note(clone, key[1])
                count = mod.unreleased_count(text)
                got = (count, note, readiness.local_version(clone) if count else None)      # A11: is the version already above the last release?
                if key[0] is not None and from_main:      # a reading of the working tree can change without a reference moving
                    self.changelog_cache[repo] = (key, got)
                return repo, got

            counts, versions, notes = {}, {}, {}
            with ThreadPoolExecutor(max_workers=self.cfg["workers"]) as pool:      # one git process after another took minutes with a couple of hundred clones
                for repo, got in pool.map(one, list(self.repo_info)):
                    if got is None:
                        continue
                    counts[repo], note, version = got
                    if note:
                        notes[repo] = note
                    if version is not None:
                        versions[repo] = version
            with self.lock:
                self.unreleased = counts
                self.local_versions = versions
                self.unreleased_notes = notes
            self.ok("changelogs")
        except Exception as error:
            self.error("changelogs", error)

    def _hot(self, repo):
        info, a = self.repo_info.get(repo) or {}, self.alerts.get(repo) or {}
        if a.get("codeql") or a.get("secret") or info.get("vuln_total"):
            return True
        pushed = parse_time(info.get("pushed"))
        return bool(pushed and (datetime.now(timezone.utc) - pushed).total_seconds() < self.cfg["hot_hours"] * 3600)

    def _has_finding(self, repo):
        a = self.alerts.get(repo) or {}
        return bool(a.get("codeql") or a.get("secret"))

    def _alerts_due(self):
        now, due = time.time(), []
        for repo in self.repo_info:
            at = (self.alerts.get(repo) or {}).get("at")
            if at is None:
                due.append((0, repo))
            elif now - at > (self.cfg["alerts_hot_seconds"] if self._hot(repo) else self.cfg["alerts_cold_seconds"]):
                due.append((at, repo))
            elif self.cfg["recheck_on_change"] and self._has_finding(repo) and changed_since_read(self.repo_info.get(repo), self.alerts.get(repo), now, self.cfg["recheck_min_seconds"]):
                due.append((at, repo))      # a push after the last reading of a repository with an alert: it may be the fix
        # the repositories with an open finding go first: behind a queue of hundreds of repositories a fixed alert stayed on the page for hours
        return [r for _, r in sorted(due, key=lambda d: (not self._has_finding(d[1]), d[0], d[1]))]

    def _findings_stage(self):
        """Before the slow stages of a tick: the open findings that are due are read again, so a closed alert leaves without waiting for the listing and the CHANGELOG scan."""
        batch = [r for r in self._alerts_due() if self._has_finding(r)][: max(0, self._stage_budget(0.25) // 2)]
        return bool(batch) and self._read_batch("alerts", self._fetch_alerts, batch, self.alerts)

    def _fetch_alerts(self, repo):
        res, old = {"at": time.time(), "codeql": [], "secret": 0, "note": ""}, (self.alerts.get(repo) or {})
        failed = False
        try:
            res["codeql"] = [slim_alert(a) for a in (self._gh("api", f"repos/{toolconfig.github_owner()}/{repo}/code-scanning/alerts?state=open&per_page=100", retries=1) or [])]
        except Exception as error:
            text = str(error).lower()
            if "no analysis found" in text:
                res["codeql"] = []
            elif "rate limit" not in text and any(k in text for k in ("not enabled", "advanced security", "404", "403")):
                res["codeql"], res["note"] = None, "codeql_off"
            else:
                res["codeql"], res["note"], failed = old.get("codeql"), "error: " + str(error)[:80], True
        try:
            res["secret"] = len(self._gh("api", f"repos/{toolconfig.github_owner()}/{repo}/secret-scanning/alerts?state=open&per_page=100&hide_secret=true", retries=1) or [])
        except Exception as error:
            text = str(error).lower()
            if "rate limit" not in text and ("404" in text or "secret scanning is disabled" in text or "not enabled" in text):
                res["secret"] = None      # the feature does not exist for this repository: asked again at the normal pace, not every five minutes
            else:
                res["secret"], failed = old.get("secret"), True
        if failed:      # what is shown is the old figure: it keeps the time of the reading that gave it (it never looks fresh) and the repository is asked again in five minutes
            res["read_at"] = old.get("read_at") or old.get("at")
            interval = self.cfg["alerts_hot_seconds"] if self._hot(repo) else self.cfg["alerts_cold_seconds"]
            res["at"] = res["at"] - max(0, interval - 300)
        else:
            res["read_at"] = res["at"]
        return repo, res

    def _perms_due(self):
        now = time.time()
        flawed = self.cfg.get("hygiene_flawed_seconds") or self.cfg["hygiene_seconds"]      # a repository with a finding is read again sooner: the fix shows up in minutes, not hours
        due = [r for r in self.repo_info if now - (self.perms.get(r) or {}).get("at", 0) > (flawed if perms_flawed(self.perms.get(r)) else self.cfg["hygiene_seconds"])
               or (self.cfg["recheck_on_change"] and perms_flawed(self.perms.get(r)) and changed_since_read(self.repo_info.get(r), self.perms.get(r), now, self.cfg["recheck_min_seconds"]))]
        return sorted(due, key=lambda r: (self.perms.get(r) or {}).get("at", 0))      # the ones never read first, then the oldest: a repository that fails does not keep its place at the head of the batch

    def _fetch_perms(self, repo):
        owner = toolconfig.github_owner()
        res = {"at": time.time()}
        res["read_at"] = res["at"]
        try:
            try:
                p = self._gh("api", f"repos/{owner}/{repo}/actions/permissions", retries=1) or {}
                res.update({"enabled": p.get("enabled"), "allowed_actions": p.get("allowed_actions"), "sha_pinning_required": p.get("sha_pinning_required")})
            except Exception as error:
                if not is_denied(error):
                    raise
                res["denied"] = True      # a token without admin rights cannot read this: "not evaluable", not a problem
            try:
                page = paging.read_pages(lambda path: self._gh("api", path, retries=1) or {}, f"repos/{owner}/{repo}/actions/workflows", "workflows", 100,
                                         paging.settings(self.config)["workflow_pages"])      # a repository can have hundreds of workflows: the next pages are read, and a cut is said
                wfs = page["items"]
                res["wf_seen"], res["wf_total"] = page["seen"], (page["total"] if page["cut"] else None)
                if workflow_scope.settings(self.config)["orphans"]:      # ci.orphan_workflows: the list that was just read is kept (name and path), no call is added
                    res["wf_listed"] = workflow_scope.listed_entries(wfs)
                own = [w for w in wfs if not str(w.get("path") or "").startswith("dynamic/") and not redrule.is_orphan_workflow(w)]      # the workflows GitHub makes for itself (Dependabot, the dependency graph, Copilot, the default CodeQL) have no file: they are not the owner's to enable
                res["wf_disabled"] = [w.get("name") for w in own if w.get("state") == "disabled_inactivity"]
                res["wf_manual"] = [w.get("name") for w in own if w.get("state") == "disabled_manually"]   # same call: no extra request
                res["wf_manual_files"] = [str(w.get("path") or "").rsplit("/", 1)[-1] for w in own if w.get("state") == "disabled_manually" and w.get("path")]
            except Exception as error:
                if not is_denied(error):
                    raise
                res["wf_error"] = True
            hyg = self.cfg["hygiene"]
            if hyg["ruleset_mode"] == "effective":
                res["branch_rules"] = self._fetch_branch_rules(owner, repo, (self.repo_info.get(repo) or {}).get("branch") or "main")
            if hyg["community_fallback"]:
                res["community"] = self._fetch_community(owner, repo)
        except Exception as error:
            before = self.perms.get(repo) or {}
            interval = (self.cfg.get("hygiene_flawed_seconds") or self.cfg["hygiene_seconds"]) if perms_flawed(before) else self.cfg["hygiene_seconds"]      # the timer this repository runs on
            res = {**before, "at": time.time() - max(0, interval - 600), "read_at": before.get("read_at") or before.get("at"), "error": str(error)[:80]}      # asked again in ten minutes, after the ones never read
        return repo, res

    def _fetch_branch_rules(self, owner, repo, branch):
        """The public endpoints: the rules in force on the default branch (rulesets) and whether it has a classic protection. None = GitHub did not answer that one."""
        out = {"protected": None, "rules": None}
        name = quote(branch, safe="")
        try:
            body = self._gh("api", f"repos/{owner}/{repo}/branches/{name}", retries=1) or {}
            out["protected"] = body.get("protected") if isinstance(body.get("protected"), bool) else None      # an answer without the field says nothing
            classic = body.get("protection") if isinstance(body.get("protection"), dict) else None
            if classic is not None:      # the public answer carries the classic protection too (no admin rights needed): whether it is enabled and how strictly its status checks apply
                level = (classic.get("required_status_checks") or {}).get("enforcement_level") if isinstance(classic.get("required_status_checks"), dict) else None
                out["classic"] = bool(classic.get("enabled")) or (isinstance(level, str) and level not in ("", "off"))
        except Exception:
            pass
        try:
            found = self._gh("api", f"repos/{owner}/{repo}/rules/branches/{name}", retries=1)
            out["rules"] = [str(r.get("type")) for r in found if isinstance(r, dict)] if isinstance(found, list) else None
        except Exception:
            pass
        return out

    def _fetch_community(self, owner, repo):
        """The community profile of GitHub (it already counts the defaults of the organisation): {"readme": bool, "license": bool, ...} or None when it could not be read."""
        try:
            files = (self._gh("api", f"repos/{owner}/{repo}/community/profile", retries=1) or {}).get("files") or {}
            return {k: bool(files.get(k)) for k in ("readme", "license", "contributing", "code_of_conduct")}
        except Exception:
            return None

    def _org_files_tick(self):
        """Once per hygiene period: the root files of the `.github` repository of the owner (one call), only with community_fallback on."""
        if not self.cfg["hygiene"]["community_fallback"] or time.time() - self.org_files["at"] < self.cfg["hygiene_seconds"]:
            return False
        owner = toolconfig.github_owner()
        try:
            tree = self._gh("api", f"repos/{owner}/.github/git/trees/HEAD", retries=1) or {}
            names = [str(t.get("path")) for t in tree.get("tree") or [] if isinstance(t, dict) and t.get("type") == "blob"][:400]
            self.org_files = {"at": time.time(), "names": names}
        except Exception as error:
            if is_denied(error):
                self.org_files = {"at": time.time(), "names": []}      # the owner has no `.github` repository: nothing to inherit
            else:
                self.org_files = {**self.org_files, "at": time.time() - self.cfg["hygiene_seconds"] + 600}
        return True

    def _upstream_requests(self):
        with self.lock:
            self.upstream_calls = [t for t in self.upstream_calls if t > time.time() - 3600]
            return len(self.upstream_calls)

    def _upstream_tick(self):
        """Follow the original repository of the forks (upstream.enabled, off by default): one GraphQL request for a few forks, at most `upstream.requests_per_hour` an hour, the least recently read first."""
        cfg = self.cfg["upstream"]
        if not cfg["enabled"] or not self.repo_info or self._budget() <= 0:
            return False
        with self.lock:
            forks = [r for r, i in self.repo_info.items() if (i or {}).get("fork")]
        names = upstream.pick_due(forks, self.upstream, time.time(), cfg, self._upstream_requests())
        if not names:
            return False
        with self.lock:
            self.upstream_calls.append(time.time())
        try:
            with self.lock:
                work = dict(self.upstream)
            done = upstream.read(lambda text: self._gh("api", "graphql", "-f", "query=" + text, retries=1)["data"], toolconfig.github_owner(), names, time.time(), work)
            with self.lock:
                self.upstream.update(work)
            if done:
                self.ok("upstream")
            return bool(done)
        except Exception as error:
            with self.lock:
                upstream.mark_tried(self.upstream, names, time.time())      # the same forks are not asked again in the next turn: others are
            self.error("upstream", error)
            return False

    def _tick_spent(self):
        """The calls made since this tick began (0 outside a tick): the limit of a tick is ONE count for all the stages, not one for each."""
        began = self.tick_began
        if began is None:
            return 0
        with self.lock:
            return len([t for t in self.calls if t >= began])

    def _budget(self):
        left = self.cfg["budget_per_hour"] - self.calls_last_hour()
        rate = (self.ctx["data_fn"]() or {}).get("rate")
        if rate and rate["remaining"] < self.cfg["min_rate_remaining"]:
            return 0
        return max(0, min(self.cfg["max_calls_per_tick"] - self._tick_spent(), left))

    def _stage_budget(self, share):
        """What one stage of the tick may start: the rest of the budget, but never more than its `share` of the calls of a tick, so the stages that come later always have room."""
        return max(0, min(self._budget(), int(self.cfg["max_calls_per_tick"] * share)))

    def _perms_cost(self):
        """The requests reading the permissions of ONE repository makes: the permissions and the workflows, plus the two of the rules in force and the community profile when those are on."""
        hyg = self.cfg["hygiene"]
        return 2 + (2 if hyg["ruleset_mode"] == "effective" else 0) + (1 if hyg["community_fallback"] else 0)

    def tick(self):
        self.tick_began = time.time()
        try:
            return self._tick_stages()
        finally:
            self.tick_began = None

    def _tick_stages(self):
        did = self._stage("findings", self._findings_stage)
        if time.time() - self.gql_at > self.cfg["refresh_seconds"]:
            try:
                self.refresh_graphql()
                did = True
            except Exception as error:
                self.error("graphql", error)
                self.gql_at = time.time() - self.cfg["refresh_seconds"] + 30
        budget = self._stage_budget(0.25)      # two requests for each repository; a quarter of the calls of the tick at most
        todo = self._alerts_due()
        batch = todo[: max(0, budget // 2)]
        if batch:
            if self._read_batch("alerts", self._fetch_alerts, batch, self.alerts):
                did = True
        did = self._stage("org_files", self._org_files_tick) or did
        budget = self._stage_budget(0.35)
        todo = self._perms_due()
        batch = todo[: max(0, min(budget // self._perms_cost(), 20))]
        if batch:
            if self._read_batch("hygiene", self._fetch_perms, batch, self.perms):
                did = True
        for name, stage in (("surface", self._surface_tick), ("lint_remote", self._lint_remote_tick), ("a2_resolve", self._a2_resolve_tick), ("workflow_marks", self._workflow_marks_tick),
                            ("upstream", self._upstream_tick), ("failed_jobs", self._failed_jobs_tick), ("sign_probe", self._sign_probe_tick)):
            did = self._stage(name, stage) or did
        if did or self.dirty:
            self.dirty = False
            self._persist()
        return bool(self._alerts_due() or self._perms_due()) and self._budget() > 0

    def _stage(self, name, stage):
        """One stage of the tick inside its own try: a stage that breaks is recorded under its name (`errors`) and the stages after it still run; a good run clears the record."""
        return bool(sentinel_base.guarded(self.errors, name, stage, default=False))

    def _read_batch(self, section, fetch, batch, into):
        """Reads the batch in parallel, each repository inside its own try: one that raises is recorded under `section:repo`, keeps what was known of it and goes to the end of the line; the others are written."""
        stop = sentinel_base.round_deadline(self.cfg.get("deadline_s", 0))
        did = False

        def one(repo):
            if sentinel_base.expired(stop):
                return repo, None, True
            try:
                got_repo, res = fetch(repo)
            except Exception as error:   # noqa: BLE001 - one repository never takes the batch with it
                return repo, str(error)[:80], False
            return got_repo, res, False

        with ThreadPoolExecutor(max_workers=self.cfg["workers"]) as pool:
            for repo, res, skipped in pool.map(one, batch):
                if skipped:
                    continue      # out of time: it stays due and is named as not checked
                if isinstance(res, str):
                    self.error(f"{section}:{repo}", res)
                    continue
                self.ok(f"{section}:{repo}")
                if res:      # always written down, a failure too: the repository goes to the end of the line and the others are read
                    with self.lock:
                        into[repo] = res
                    did = True
        self.ok(section)
        return did or bool(batch)

    def unchecked_reads(self, limit=20):
        """{"alerts": [...], "hygiene": [...]}: the repositories whose alerts or whose settings were never read (a tick that ran out of time, a quota that ran dry, a repository that always fails): the page
        names them instead of showing zero."""
        with self.lock:
            repos = list(self.repo_info)
            return {"alerts": [r for r in repos if r not in self.alerts][:limit], "hygiene": [r for r in repos if not (self.perms.get(r) or {}).get("at")][:limit]}

    def _surface_tick(self):
        """A10 cold work: the local scan (free) and a few extra calls, only while the allowance is healthy and inside the hourly budget."""
        if not self.cfg["surface"]["enabled"] or not self.repo_info:
            return False
        snap = self.last_snap or {}
        rate = (self.ctx["data_fn"]() or {}).get("rate")
        needed = self.cfg["min_rate_remaining"] * self.cfg["surface"]["min_rate_factor"]
        healthy = not rate or rate["remaining"] >= needed
        self.surface_paused = None if healthy else {"remaining": rate["remaining"], "needed": int(needed)}
        branches = {r: i.get("branch") for r, i in self.repo_info.items()}
        try:
            used = self.surface.tick(sorted(self.repo_info), branches, int(self._budget() * min(1.0, max(0.0, self.cfg["surface"]["budget_share"]))), (snap.get("a2") or {}).get("red") or [], (snap.get("a5") or {}).get("sign_queue") or [],
                                     lambda repo: surface.signed_files_of(SIGNED_DIR, repo), rate_ok=healthy)
            self.ok("surface")
        except Exception as error:
            self.error("surface", error)
            return False
        return bool(used)

    def _sign_probe_tick(self):
        """Looks at the runs of the signing queue (the jobs of the run and the releases of its repository: two reads each, at most three runs a tick, inside the same gate of the allowance) to know if the run
        was a dry run and if a draft is waiting or the version is already published; `signstate.apply_probe` then keeps only what really has to be signed. Reads only; the answer is kept six hours."""
        queue = [q for q in ((self.last_snap or {}).get("a5") or {}).get("sign_queue") or [] if q.get("run_id")]
        now_ts = time.time()
        wanted = {f"{q['repo']}|{q['run_id']}" for q in queue}
        with self.lock:
            self.sign_probe = {k: v for k, v in self.sign_probe.items() if k in wanted or now_ts - v.get("at", 0) < signstate.PROBE_TTL}
        rate = (self.ctx["data_fn"]() or {}).get("rate")
        if not queue or self._budget() <= 0 or (rate and rate["remaining"] < self.cfg["min_rate_remaining"]):
            return False
        did = False
        todo = [q for q in queue if now_ts - (self.sign_probe.get(f"{q['repo']}|{q['run_id']}") or {}).get("at", 0) >= signstate.PROBE_TTL and not self._waiting_question("signprobe|" + q["repo"] + "|" + str(q["run_id"]))]
        for q in todo[:3]:
            key, owner = f"{q['repo']}|{q['run_id']}", toolconfig.github_owner()
            try:
                jobs = self._gh("api", f"repos/{owner}/{q['repo']}/actions/runs/{q['run_id']}/jobs?filter=latest&per_page=100", retries=1)
                releases = self._gh("api", f"repos/{owner}/{q['repo']}/releases?per_page=10", retries=1)
            except Exception as error:      # a failed question waits (5 minutes, 30, 6 hours) and the row stays as "not checked"
                self._failed_question("signprobe|" + key.replace("|", "|"))
                self.error("sign_probe", error)
                continue
            self._answered_question("signprobe|" + key)
            with self.lock:
                self.sign_probe[key] = signstate.probe_of(jobs, releases, now_ts)
            did = True
        return did

    def _failed_jobs_tick(self):
        """`ci.failed_jobs` (off): reads the jobs of a few red runs (one call each, at most `max_per_cycle` a tick, inside the same quota gate as A2) and keeps the failed ones grouped by platform. A
        run that is no longer red is forgotten. Nothing is written to GitHub."""
        cfg = causes.POLICY["failed_jobs"]
        if not cfg["enabled"]:
            return False
        red = [r for r in ((self.last_snap or {}).get("a2") or {}).get("red", []) if r.get("run_id")]
        wanted = {f"{r['repo']}|{r['run_id']}": r for r in red}
        with self.lock:
            self.failed_jobs = {k: v for k, v in self.failed_jobs.items() if k in wanted}
        rate = (self.ctx["data_fn"]() or {}).get("rate")
        if self._budget() <= 0 or (rate and rate["remaining"] < self.cfg["min_rate_remaining"]):
            return False
        did = False
        for key, row in [(k, r) for k, r in sorted(wanted.items()) if k not in self.failed_jobs and not self._waiting_question("jobs|" + k)][: cfg["max_per_cycle"]]:
            try:
                body = self._gh("api", f"repos/{toolconfig.github_owner()}/{row['repo']}/actions/runs/{row['run_id']}/jobs?filter=latest&per_page=100", retries=1)
            except Exception as error:      # a failed question waits (5 minutes, 30, 6 hours) and the others go on
                self._failed_question("jobs|" + key)
                self.error("failed_jobs", error)
                continue
            self._answered_question("jobs|" + key)
            with self.lock:
                self.failed_jobs[key] = causes.summarize_jobs(body, cfg["group_by"])
            did = True
        return did

    def _clone_repos(self, repos):
        """The repositories that have a clone of their own in the workspace (a folder with .git)."""
        return [r for r in repos if workspace.has_workspace() and ((GITHUB_DIR / r / ".git").exists() or (GITHUB_DIR / r / ".github" / "workflows").is_dir())]

    def _sparse_root(self):
        return paths.folder("data") / "sparse"

    def _lint_remote_tick(self):
        """The workflow files of the repositories WITHOUT a clone, when `lint.source` asks for it: `auto` reads them through the API of GitHub (a few calls a tick, inside the hourly budget and the same
        gate of the allowance as A10, a file whose SHA did not change is not read again); `sparse` brings `.github` with a sparse clone of depth 1 in a thread of its own. Returns whether anything was read."""
        cfg = lint_workflows.settings(self.config)
        if not cfg["enabled"] or cfg["source"] == "clone" or not self.repo_info:
            return False
        repos = sorted(self.repo_info)
        clones = set(self._clone_repos(repos))
        pending = [r for r in repos if r not in clones]
        rate = (self.ctx["data_fn"]() or {}).get("rate")
        if rate and rate["remaining"] < self.cfg["min_rate_remaining"] * self.cfg["surface"]["min_rate_factor"]:
            return False      # the allowance is low: the files wait, the page says so (waiting)
        if cfg["source"] == "sparse":
            return self._sparse_start(pending, cfg["sparse"])
        left = min(cfg["api"]["max_calls_per_tick"], self._budget())
        did = False
        for repo in self.remote.due(pending, cfg["api"]["refresh_seconds"]):
            if left < 1:
                break
            left -= self.remote.refresh(repo, left, cfg["api"]["max_files_per_repo"])
            state = self.remote.state(repo)
            self.surface.set_remote(repo, surface.scan_remote(self.remote.texts(repo)) if state and state["state"] != "not_evaluable" else None)
            did = True
        for repo in clones:
            if self.remote.state(repo):      # a clone has appeared: the clone wins
                self.remote.forget([repo])
                self.surface.set_remote(repo, None)
        return did

    def _sparse_start(self, pending, cfg):
        """Starts the thread that refreshes a few sparse clones (git can take a minute: never inside the loop of the sentinel)."""
        now = time.time()
        with self.lock:
            if self.sparse["running"]:
                return False
            due = sorted((r for r in pending if now - (self.sparse["done"].get(r) or {}).get("at", 0.0) > cfg["refresh_seconds"]), key=lambda r: (self.sparse["done"].get(r) or {}).get("at", 0.0))[: cfg["max_repos_per_tick"]]
            if not due:
                return False
            self.sparse["running"] = True
        threading.Thread(target=self._sparse_run, args=(due,), daemon=True, name="lint-sparse").start()
        return True

    def _sparse_run(self, repos):
        try:
            for repo in repos:
                ok, reason = remote_workflows.sparse_refresh(toolconfig.github_owner(), repo, self._sparse_root())
                scan = None
                if ok:
                    scan = surface.scan_clone(self._sparse_root() / repo)
                    if scan:
                        scan = {**scan, "source": "sparse", "not_evaluable": ["stacks", "dependabot_yml", "manifest", "changelog"], "stacks": [], "dependabot_yml": False, "manifest": None, "changelog_top": None}
                with self.lock:
                    self.sparse["done"][repo] = {"at": time.time(), "ok": ok, "reason": reason}
                    self.sparse["version"] += 1
                self.surface.set_remote(repo, scan)
        except Exception as error:   # noqa: BLE001 - a clone that fails never stops the sentinel
            degraded.note("sentinel.lint_sparse", error)
        finally:
            with self.lock:
                self.sparse["running"] = False

    def _sample_caps(self):
        """The run-list sizes of the monitor (runs_per_repo, cold_runs_per_repo) and, per repository, the size really asked on its last read (the mode in force, a cold read): A2 and the minutes compare with those."""
        asked = {}
        try:
            info = self.ctx["sample_fn"]() if "sample_fn" in self.ctx else {}
            asked = {r: v.get("asked") for r, v in dict(info).items() if isinstance(v, dict) and v.get("asked")}
        except Exception:
            asked = {}
        return {"runs_per_repo": self.config.get("runs_per_repo"), "cold_runs_per_repo": self.config.get("cold_runs_per_repo"), "asked": asked}

    def _a2_resolve_tick(self):
        """A2: for a repository with a full run sample that hides a workflow of its clone, asks GitHub for the last run of THAT workflow on the default branch
        (one call each, `gh run list -w <file> --branch <default> -L 1`). Same quota gate as A10, at most `a2_resolve_max_calls_per_tick` calls a tick; the answers are
        kept `a2_resolve_ttl_seconds`. Nothing is written to GitHub."""
        limit = int(self.cfg.get("a2_resolve_max_calls_per_tick") or 0)
        if limit <= 0 or not self.repo_info:
            return False
        repos = self.ctx["repos_fn"]()
        runs = {r: list((self.ctx["runs_fn"]().get(r) or {}).get("runs", [])) for r in repos}
        caps = self._sample_caps()
        missing = a2_missing(runs, caps, dict(self.surface.scans))
        now_ts, ttl = time.time(), float(self.cfg.get("a2_resolve_ttl_seconds") or 0)
        todo = [(repo, name) for repo, files in sorted(missing.items()) for name in files or [] if not a2_fresh(self.a2_resolved.get(f"{repo}|{name}"), now_ts, ttl) and not self._waiting_question(f"a2|{repo}|{name}", now_ts)]
        if not todo:
            self.a2_reason = "pending"
            return False
        rate = (self.ctx["data_fn"]() or {}).get("rate")
        needed = self.cfg["min_rate_remaining"] * self.cfg["surface"]["min_rate_factor"]
        budget = self._budget()
        if budget <= 0 or (rate and rate["remaining"] < needed):
            self.a2_reason = "quota"
            return False
        self.a2_reason = "pending"
        todo.sort(key=lambda x: float((self.a2_resolved.get(f"{x[0]}|{x[1]}") or {}).get("at") or 0))   # never asked first, then the oldest answer
        branches = {r: i.get("branch") for r, i in self.repo_info.items()}
        did = False
        room = min(limit, budget)
        batch_min = int(self.cfg.get("a2_resolve_batch_min") or 0)
        if batch_min > 0:
            wanted = {}
            for repo, name in todo:
                wanted.setdefault(repo, []).append(name)
            for repo, names in sorted(wanted.items(), key=lambda kv: -len(kv[1])):
                if len(names) < batch_min or room <= 0 or now_ts - self.a2_listed.get(repo, 0.0) < ttl:      # a listing already read is not asked for again before the TTL
                    continue
                spent, found = self._a2_resolve_batch(repo, names, branches.get(repo) or "main", room, now_ts)
                room -= spent
                did = did or spent > 0
            todo = [(r, n) for r, n in todo if not a2_fresh(self.a2_resolved.get(f"{r}|{n}"), now_ts, ttl)]      # what the listing did not bring goes on one by one, in this very turn
        for repo, name in todo[: max(0, room)]:
            branch = branches.get(repo) or "main"
            try:
                answer = self._gh("run", "list", "-R", f"{toolconfig.github_owner()}/{repo}", "-w", name, "--branch", branch, "--status", "completed", "-L", str(A2_RESOLVE_DEPTH),
                                  "--json", "databaseId,name,conclusion,status,createdAt,startedAt,url,headSha,event")
            except Exception as error:   # a failed question stays unresolved and waits (5 minutes, 30, 6 hours); the others go on
                self._failed_question(f"a2|{repo}|{name}")
                self.error("a2_resolve", error)
                continue
            self._answered_question(f"a2|{repo}|{name}")
            first = a2_pick_concluded(answer)
            if first:
                entry = {"at": now_ts, "state": "run", "id": first.get("databaseId"), "name": first.get("name") or "", "conclusion": first.get("conclusion") or None,
                         "status": first.get("status") or "completed", "started": first.get("startedAt") or first.get("createdAt"), "url": first.get("url"),
                         "sha": (first.get("headSha") or "")[:7], "branch": branch, "event": first.get("event")}
            else:
                entry = {"at": now_ts, "state": "none", "branch": branch}
            with self.lock:
                self.a2_resolved[f"{repo}|{name}"] = entry
            did = True
        if did:
            self.ok("a2_resolve")
        return did

    def _workflow_marks_tick(self):
        """trend_workflow_marks (off by default): for the repositories whose turn has come, one request for the commits of the last `trend_workflow_marks_days` days that touched
        `.github/workflows`; the days they fall on get a mark in the history of the trend. Same quota gate as A10; a failed read leaves the repository for the next turn. Read only."""
        if self.cfg.get("trend_workflow_marks") is not True or not self.repo_info:
            return False
        now_ts = time.time()
        wait = float(self.cfg.get("trend_workflow_marks_hours") or 24) * 3600
        due = sorted((r for r in self.repo_info if now_ts - self.wf_asked.get(r, 0.0) >= wait), key=lambda r: self.wf_asked.get(r, 0.0))
        rate = (self.ctx["data_fn"]() or {}).get("rate")
        needed = self.cfg["min_rate_remaining"] * self.cfg["surface"]["min_rate_factor"]
        room = min(int(self.cfg.get("trend_workflow_marks_per_tick") or 0), self._budget())
        if not due or room <= 0 or (rate and rate["remaining"] < needed):
            return False
        days = int(self.cfg.get("trend_workflow_marks_days") or 14)
        since = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
        did = failed = False
        for repo in due[:room]:
            self.wf_asked[repo] = now_ts      # a failure also waits its turn: the others are read
            try:
                answer = self._gh("api", f"repos/{toolconfig.github_owner()}/{repo}/commits?path=.github/workflows&since={since}&per_page=20")
            except Exception as error:   # noqa: BLE001 - a repository that cannot be read has no mark, the others go on
                self.error("workflow_marks", error)
                failed = True
                continue
            found = trend_day.commit_days(repo, answer, since[:10])
            with self.lock:
                trend_day.merge_marks(self.history.get("days") or {}, found, "workflows")
                if found:
                    self._save(HISTORY_FILE, self.history)
            did = True
        if did and not failed:
            self.ok("workflow_marks")
        return did

    def _a2_resolve_batch(self, repo, names, branch, room, now_ts):
        """One listing of the completed runs of the default branch (not of pull requests) answers many workflows at once. -> (calls spent, workflows resolved). What the listing
        does not show stays unresolved and is asked one by one later."""
        pages = max(1, int(self.cfg.get("a2_resolve_batch_pages") or 1))
        items, spent = [], 0
        quoted = urllib.parse.quote(branch, safe="/")
        for page in range(1, pages + 1):
            if spent >= room:
                break
            try:
                answer = self._gh("api", f"repos/{toolconfig.github_owner()}/{repo}/actions/runs?branch={quoted}&status=completed&exclude_pull_requests=true&per_page=100&page={page}")
            except Exception as error:   # the one-by-one way is still there
                self.error("a2_resolve", error)
                spent += 1
                break
            spent += 1
            listed = (answer or {}).get("workflow_runs") if isinstance(answer, dict) else None
            listed = listed if isinstance(listed, list) else []
            items.extend(listed)
            if len(listed) < 100 or set(names) <= set(a2_from_listing(items, set(names))):
                break
        found = a2_from_listing(items, set(names))
        with self.lock:
            if spent:
                self.a2_listed[repo] = now_ts      # whatever it brought: the same listing is not asked for again before the TTL
            for name, first in found.items():
                self.a2_resolved[f"{repo}|{name}"] = {"at": now_ts, "state": "run", "id": first.get("databaseId"), "name": first.get("name") or "", "conclusion": first.get("conclusion") or None,
                                                     "status": first.get("status") or "completed", "started": first.get("startedAt") or first.get("createdAt"), "url": first.get("url"),
                                                     "sha": (first.get("headSha") or "")[:7], "branch": branch, "event": first.get("event")}
        return spent, len(found)

    def refresh_repos(self, repos):
        """Called by the local endpoint after `finalize`: forget what we know about THESE repositories only and rewrite ci_red.json at once."""
        names = [r for r in repos if r in self.repo_info]
        with self.lock:
            self.local_cache["at"] = 0.0   # the signed folders / batch records are read again
            for repo in names:
                self.alerts.pop(repo, None)
                self.perms.pop(repo, None)
        self.surface.forget(names)
        self.dirty = True
        try:
            self._export_ci_red(self.snapshot())
        except Exception as error:
            self.error("refresh", error)
        return names

    def _persist(self):
        with self.lock:
            self._save(CACHE_FILE, {"saved": time.time(), "repo_info": self.repo_info, "alerts": self.alerts, "perms": self.perms, "unreleased": self.unreleased, "local_versions": self.local_versions, "unreleased_notes": self.unreleased_notes, "surface": self.surface.dump(), "a2_resolved": self.a2_resolved, "org_files": self.org_files, "upstream": self.upstream,
                                    "upstream_calls": [t for t in self.upstream_calls if t > time.time() - 3600]})      # the requests of the last hour survive a restart: it does not give back the hourly allowance
        snap = self.snapshot()
        self.last_snap = snap
        self._export_ci_red(snap)
        t = snap["totals"]
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        per_repo = {r["repo"]: [r["codeql"] or 0, r["dependabot"] or 0, r["secret"] or 0] for r in snap["a3"]["rows"]}
        if snap["a3"]["alerts_checked"] >= len(self.repo_info) > 0:  # only a complete picture goes into the daily history
            with self.lock:
                update_history(self.history, today, {"codeql": t["codeql"], "dependabot": t["dependabot"], "secret": t["secret"], "prs": t["prs"],
                                                      "red": t["red"], "candidates": t["candidates"], **daily_extras(snap)}, per_repo)
                trend_day.merge_releases(self.history.get("days") or {}, (snap.get("a7") or {}).get("release_days"))
                self._save(HISTORY_FILE, self.history)

    def loop(self):
        while True:
            pending = False
            try:
                pending = self.tick()
                self.ok("module")
            except Exception as error:
                self.error("module", error)
            try:
                self.feed.feed(self.snapshot())
            except Exception as error:   # the feed must never stop the sentinel
                self.error("events", error)
            time.sleep(5 if pending else 30)

    def start(self):
        if self.cfg["enabled"]:
            threading.Thread(target=self.loop, daemon=True, name="sentinel").start()

    # -- views
    def _audits(self):
        if time.time() - self.audit_cache["at"] > 300:
            self.audit_cache = {"at": time.time(), "value": parse_audit_files(AUDIT_DIR, self.cfg.get("audit_files"))}
        return self.audit_cache["value"]

    def snapshot(self):
        if not self.cfg["enabled"]:
            return {"enabled": False, "errors": [], "parte": [{"level": "info", "text": i18n.t("parte.disabled"), "head": True}]}
        now = datetime.now(timezone.utc)
        repos = self.ctx["repos_fn"]()
        runs = {r: list((self.ctx["runs_fn"]().get(r) or {}).get("runs", [])) for r in repos}
        eco = {r: self.ctx["eco_fn"](r) for r in repos}
        # Everything that reads files, runs git or may call GitHub happens BEFORE self.lock: the lock only protects the copy of what the ticks write. A slow scan inside it held every
        # request of the page and the refresh cycle behind it until the watchdog restarted the loop.
        with self.read_lock:
            pins, audits, local = self._pins(repos, eco), self._audits(), self._local()
        lint = self._lint_view(repos)      # the last picture at once; a scan that is due runs in its own thread
        roadmaps, data = self.roadmaps.get(), self.ctx["data_fn"]()
        with self.lock:
            inp = {
                "now": now, "today": now.strftime("%Y-%m-%d"), "cfg": self.cfg, "repos": repos, "eco": eco,
                "repo_info": dict(self.repo_info), "alerts": dict(self.alerts), "perms": dict(self.perms), "runs": runs, "data": data,
                "history": self.history, "unreleased": dict(self.unreleased), "unreleased_notes": dict(self.unreleased_notes), "targets": self.targets,
                "scans": dict(self.surface.scans), "surface_raw": dict(self.surface.raw), "surface_glob": dict(self.surface.glob), "audits": audits, "roadmaps": roadmaps,
                "local": local, "sign_probe": dict(self.sign_probe), "finalize_fn": self.finalize_fn, "reduced": not workspace.has_workspace(),
                "errors": dict(self.errors), "loading": self.loading, "ai": sentinel_ai.status(self.ai_cfg, self.ai_store) if self.ai_cfg["provider"] != "none" else
                {"provider": "none", "enabled": False, "message": i18n.t("ai.off"), "label": i18n.t("ai.label")},
                "cache_age": round(time.time() - self.saved_at) if (self.saved_at and not self.gql_at) else None,
                "api": {"calls_last_hour": len([t for t in self.calls if t > time.time() - 3600]), "budget_per_hour": self.cfg["budget_per_hour"]},
                "sample_caps": self._sample_caps(),
                "surface_paused": self.surface_paused, "a2_resolved": dict(self.a2_resolved), "a2_pending_reason": self.a2_reason, "failed_jobs": dict(self.failed_jobs), "local_versions": dict(self.local_versions), "unreleased_notes": dict(self.unreleased_notes), "pins": pins,
                "upstream": dict(self.upstream), "upstream_calls": self._upstream_requests(), "lint": lint, "org_files": self.org_files["names"] if self.cfg["hygiene"]["community_fallback"] else None,
            }
        snap = compute_snapshot(inp)
        if isinstance(snap, dict):
            if (snap.get("a2") or {}).get("workflows_checked"):      # nothing read yet stays nothing
                with self.lock:
                    snap["a2"]["workflows_checked"] = seen_workflows(self.known_workflows, repos, runs, now.timestamp())
            snap["not_checked"] = self.unchecked_reads()      # the repositories whose alerts or settings were never read: named, never shown as zero
        return snap

    # -- layer B (only on request of the page, only our repositories and actors)
    def gh_text(self, *args, limit=300000):
        import subprocess
        with self.lock:
            self.calls.append(time.time())
        from github_actions_monitor.security import secretstore
        result = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, **secretstore.gh_kwargs())
        if result.returncode != 0:
            raise RuntimeError((result.stderr or "gh failed").strip()[:200])
        return result.stdout[-limit:]

    def ai_explain(self, request):
        """The answer of the model for one request, with the proposals of actions (level 3) found in its text; nothing is run here."""
        result = self._ai_explain(request)
        try:
            from github_actions_monitor.integrations import ai_actions
            repo = str(request.get("repo", ""))
            if result.get("ok") and repo:
                runs = lambda r: (self.ctx["runs_fn"]().get(r) or {}).get("runs", [])   # noqa: E731
                issues = (self.ctx["data_fn"]() or {}).get("issues", [])
                result["proposals"] = ai_actions.ACTIONS.propose(
                    result.get("text", ""), repo, self.config, self.ctx["repos_fn"](), lambda r, n: any(x.get("id") == n for x in runs(r)),
                    lambda r, n: any(i.get("repo") == r and i.get("number") == n for i in issues), toolconfig.github_owner())
        except Exception:   # a proposal problem never hides the answer
            result.setdefault("proposals", [])
        return result

    def _ai_explain(self, request):
        kind, repo = str(request.get("kind", "")), str(request.get("repo", ""))
        if kind == "report":   # the daily report of the sentinel itself: nothing of any repository's files, only the lines the page already shows
            if self.ai_cfg["provider"] == "none":
                return sentinel_ai.explain(kind, "", self.ai_cfg, self.ai_store)
            return sentinel_ai.explain("report", "\n".join(f"[{l.get('level')}] {l.get('text')}" for l in (self.snapshot().get("parte") or [])), self.ai_cfg, self.ai_store)
        if repo not in self.ctx["repos_fn"]():
            return {"ok": False, "error": i18n.t("err.unknown_repo")}
        if self.ai_cfg.get("allowed_repos") and repo not in self.ai_cfg["allowed_repos"]:
            return {"ok": False, "error": i18n.t("ai.repo_not_allowed", repo=repo)}
        if kind == "ask":   # "ask the AI" about one repository: the question (short, sanitised) and the summary of its latest runs
            question = sentinel_ai.sanitize_text(str(request.get("question", "")), 400, keep="head")
            if not question or self.ai_cfg["provider"] == "none":
                return sentinel_ai.explain("ask", "", self.ai_cfg, self.ai_store) if self.ai_cfg["provider"] == "none" else {"ok": False, "error": i18n.t("err.bad_kind")}
            recent = [f"{r.get('name')}: {r.get('conclusion') or r.get('status')} ({r.get('branch')}, {r.get('sha')})" for r in (self.ctx["runs_fn"]().get(repo) or {}).get("runs", [])[:15]]
            return sentinel_ai.explain("ask", f"QUESTION: {question}\nrepo: {repo}\nlatest runs:\n" + "\n".join(recent), self.ai_cfg, self.ai_store)
        if kind == "build":
            try:
                run_id = int(request.get("run_id"))
            except (TypeError, ValueError):
                return {"ok": False, "error": i18n.t("err.bad_run_id")}
            run = next((r for r in (self.ctx["runs_fn"]().get(repo) or {}).get("runs", []) if r["id"] == run_id), None)
            if not run or run.get("conclusion") not in BAD:
                return {"ok": False, "error": i18n.t("err.not_a_failure")}
            if run.get("actor") not in (toolconfig.github_owner(), *BOT_ACTORS):
                return {"ok": False, "error": i18n.t("err.external_actor")}
            if self.ai_cfg["provider"] == "none":
                return sentinel_ai.explain(kind, "", self.ai_cfg, self.ai_store)
            parts = [f"repo: {repo}", f"workflow: {run.get('name')}", f"branch: {run.get('branch')}", f"event: {run.get('event')}"]
            budget = ai_chain.task_cfg(self.ai_cfg, "build")[0]["max_input_chars"] - EXCERPT_ROOM
            try:
                jobs = self._gh("api", f"repos/{toolconfig.github_owner()}/{repo}/actions/runs/{run_id}/jobs?per_page=100", retries=1).get("jobs", [])
                for job in jobs:
                    if job.get("conclusion") in BAD:
                        steps = [s.get("name") for s in job.get("steps") or [] if s.get("conclusion") in BAD]
                        parts.append(f"failed job: {job.get('name')}; failed steps: {', '.join(steps)}")
                from github_actions_monitor.integrations import ai_excerpt
                log = self.gh_text("run", "view", str(run_id), "-R", f"{toolconfig.github_owner()}/{repo}", "--log-failed")
                parts.append(ai_excerpt.excerpt(log, max(1000, budget - len("\n".join(parts)))))
            except Exception as error:
                parts.append("(the log could not be read: " + str(error)[:120] + ")")
            return sentinel_ai.explain("build", "\n".join(parts), self.ai_cfg, self.ai_store)
        if kind == "codeql":
            try:
                number = int(request.get("number"))
            except (TypeError, ValueError):
                return {"ok": False, "error": i18n.t("err.bad_alert_number")}
            alert = next((a for a in (self.alerts.get(repo) or {}).get("codeql") or [] if a["number"] == number), None)
            if not alert:
                return {"ok": False, "error": i18n.t("err.unknown_alert")}
            if self.ai_cfg["provider"] == "none":
                return sentinel_ai.explain(kind, "", self.ai_cfg, self.ai_store)
            parts = [f"repo: {repo}", f"rule: {alert['rule']} ({alert['description']})", f"severity: {alert['severity']}", f"file: {alert['path']}:{alert['line']}",
                     f"message: {alert['message']}"]
            path = alert.get("path") or ""
            if re.fullmatch(r"[A-Za-z0-9._/ -]{1,200}", path) and ".." not in path and alert.get("line"):
                try:
                    from urllib.parse import quote
                    text = self.gh_text("api", f"repos/{toolconfig.github_owner()}/{repo}/contents/{quote(path)}", "-H", "Accept: application/vnd.github.raw", limit=400000)
                    lines, at = text.splitlines(), int(alert["line"])
                    parts.append("--- code around the line ---")
                    parts += [f"{n + 1}: {lines[n]}" for n in range(max(0, at - 11), min(len(lines), at + 10))]
                except Exception as error:
                    parts.append("(the file could not be read: " + str(error)[:100] + ")")
            return sentinel_ai.explain("codeql", "\n".join(parts), self.ai_cfg, self.ai_store)
        return {"ok": False, "error": i18n.t("err.bad_kind")}


def local_request_ok(headers, port):
    """DNS-rebinding / cross-site guard (kept here for the callers of the sentinel; the rule lives in localguard.py, which the lite edition loads without the sentinel)."""
    from github_actions_monitor.security import localguard
    return localguard.local_request_ok(headers, port)
