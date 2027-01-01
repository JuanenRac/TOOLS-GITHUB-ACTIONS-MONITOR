#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Event feed of the sentinel: turns the difference between two snapshots into one JSON line per thing that CHANGED.

The assistant (or anybody) can follow the file with `tail -F events_monitor.jsonl` and is told the moment something happens, instead of polling.

  events_monitor.jsonl   one JSON object per line: {"at", "kind", "code", "level", "repo", "owner", "text", "url", "args"}
                          `code` is the stable key of the event (it never depends on the language; today it equals `kind`) and `args` the values the text was made
                          from, so a consumer can match on `code` and build its own message; `text` is written in the configured language
  events_state.json     what was already announced (survives restarts, so a restart never floods the feed)

Kinds: red_new, red_fixed, stuck_new, release_due, pending_sign, budget_warn, budget_over, alerts_up, prs_up, rate_low, rate_ok, loaded,
and (1.2.0, from the A10 layer) issue_close_suggest (text of a `gh issue close`, never executed), release_incomplete, workflow_risk, required_check_red,
security_aged, pr_workflow_touch.  Nothing is emitted while the sentinel is still loading.
Only local data is used: it never calls GitHub.
"""
import json
import ntpath
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from github_actions_monitor import i18n
from github_actions_monitor.app import toolconfig
from github_actions_monitor.data_pipeline import causes
from github_actions_monitor.data_pipeline import repo_identity
from github_actions_monitor.data_pipeline import githubstatus
from github_actions_monitor.data_pipeline import alertflow
from github_actions_monitor.security import envguard, private_io
from github_actions_monitor.storage import locks, state_io

from github_actions_monitor.util import paths
EVENTS_FILE = paths.place("events_monitor.jsonl")
STATE_FILE = paths.place("events_state.json")
MAX_BYTES = 512 * 1024   # the feed is trimmed to its newest half when it grows beyond this
LOW_RATE = 1500
DUE_ENTRIES = 2   # a repository with this many entries under [Unreleased] is due for its version and release


def owner_of(repo):
    """"main" for the ecosystems this tool handles, the ecosystem key for one marked "external" in the ecosystems file (reported, never notified)."""
    key = toolconfig.ecosystem_of(repo or "")
    return key if toolconfig.is_external(key) else "main"


def summarize(snapshot):
    """The few facts the feed cares about, as plain comparable data."""
    a1, a2, a3, a4 = (snapshot.get(k) or {} for k in ("a1", "a2", "a3", "a4"))
    reds = {f"{r.get('repo')}|{r.get('workflow')}": {"repo": r.get("repo"), "workflow": r.get("workflow"), "url": r.get("url"), "streak": r.get("streak"), "since": r.get("since"),
                                                     "reusable": r.get("reusable") or [], "sha": r.get("sha"), "branch": r.get("branch"), "file": r.get("file")} for r in a2.get("red") or [] if alertflow.service_allows(r)}      # a workflow of the class "service" is announced only after it failed often enough (alerts.service)
    stuck = {f"{r.get('repo')}|{r.get('name')}": {"repo": r.get("repo"), "name": r.get("name"), "url": r.get("url")} for r in a1.get("stuck") or []}
    alerts = {repo: [0, 0, 0, 0, 0] for repo in a3.get("clean") or []}
    for row in a3.get("rows") or []:
        alerts[row["repo"]] = [row.get("codeql") or 0, row.get("dependabot") or 0, row.get("secret") or 0,
                               (row.get("sev") or {}).get("critical", 0), (row.get("sev") or {}).get("high", 0)]
    prs = {}
    for pr in a4.get("dependabot") or []:
        prs[pr.get("repo")] = prs.get(pr.get("repo"), 0) + 1
    pending = {f"{g.get('repo')}|{g.get('workflow')}": {"repo": g.get("repo"), "hours": g.get("hours"), "url": g.get("url")} for g in (snapshot.get("a5") or {}).get("pending_sign") or []}
    due = {c.get("repo"): c.get("entries") for c in (snapshot.get("a5") or {}).get("candidates") or [] if (c.get("entries") or 0) >= DUE_ENTRIES}
    rate = (snapshot.get("rate") or {}).get("remaining")
    budget = {b.get("ecosystem"): {"level": b.get("level"), "pct": b.get("pct"), "used": b.get("used"), "limit": b.get("limit"), "period": b.get("period")}
              for b in (snapshot.get("a7") or {}).get("budget") or [] if b.get("level") in ("warn", "over")}
    a10 = {k: v for k, v in ((snapshot.get("a10") or {}).get("events") or {}).items() if isinstance(v, dict)}
    return {"reds": reds, "stuck": stuck, "alerts": alerts, "prs": prs, "rate": rate, "pending": pending, "due": due, "budget": budget, "a10ev": a10}


def diff(old, new, loaded):
    """List of events for what is in `new` and was not in `old`. `old` None = first look: only the baseline is stored."""
    if old is None:
        return []
    events = []

    def ev(kind, level, where, url=None, **args):
        events.append({"kind": kind, "code": kind, "level": level, "repo": where, "repo_key": repo_identity.github(toolconfig.github_owner(), where) if where else "", "owner": owner_of(where), "text": i18n.t("evt." + kind, **args), "url": url, "args": args})

    for key, r in new["reds"].items():
        if key not in old["reds"]:
            ev("red_new", "bad", r["repo"], r.get("url"), repo=r["repo"], workflow=r["workflow"])
            events[-1]["reusable"] = r.get("reusable") or []      # the reusable workflows it calls: the same cause for many is told once (ci.group.reusable)
            events[-1].update({k: r[k] for k in ("sha", "branch", "file") if r.get(k)})      # what the silences by pattern and the grouping by commit look at
            if githubstatus.STATUS.incident():      # GitHub Actions has an incident right now: the red may not be a defect of the repository (the red itself is never hidden)
                events[-1]["possible_cause"] = events[-1]["args"]["possible_cause"] = "github_incident"
                events[-1]["text"] += i18n.t("evt.possible_github_incident")
    for key, r in old["reds"].items():
        if key not in new["reds"]:
            ev("red_fixed", "ok", r["repo"], r.get("url"), repo=r["repo"], workflow=r["workflow"])
    for key, r in new["stuck"].items():
        if key not in old["stuck"]:
            ev("stuck_new", "bad", r["repo"], r.get("url"), repo=r["repo"], name=r["name"])
    for repo, count in new.get("due", {}).items():
        if repo not in (old.get("due") or {}):
            ev("release_due", "warn", repo, repo=repo, count=count)
    for key, g in new.get("pending", {}).items():
        if key not in (old.get("pending") or {}):
            ev("pending_sign", "warn", g["repo"], g.get("url"), repo=g["repo"], hours=g.get("hours"))
    for eco, b in new.get("budget", {}).items():   # the 80 % warning, and the ceiling itself: each announced once when it is crossed
        was = (old.get("budget") or {}).get(eco, {}).get("level")
        if b["level"] == "over" and was != "over":
            ev("budget_over", "bad", "", eco=eco, used=b["used"], limit=b["limit"], pct=f"{b['pct']:.0f}", period=b["period"])
        elif b["level"] == "warn" and was is None:
            ev("budget_warn", "warn", "", eco=eco, used=b["used"], limit=b["limit"], pct=f"{b['pct']:.0f}", period=b["period"])
    if "a10ev" in old:   # a state saved by an older version has no baseline for these: announcing them all at once would flood the feed
        for key, item in new.get("a10ev", {}).items():
            if key not in old["a10ev"]:
                events.append({"kind": item.get("kind", "a10"), "code": item.get("code") or item.get("kind", "a10"), "level": item.get("level", "info"), "repo": item.get("repo", ""),
                               "owner": owner_of(item.get("repo", "")), "text": item.get("text", ""), "url": item.get("url"), "args": {}})   # the text was made by the A10 layer
    for repo, now in new["alerts"].items():
        before = old["alerts"].get(repo)
        if before is None:
            continue
        if now[0] > before[0] or now[1] > before[1] or now[2] > before[2]:
            ev("alerts_up", "bad" if (now[3] > before[3] or now[4] > before[4] or now[2] > before[2]) else "warn", repo, repo=repo, codeql=f"{before[0]}→{now[0]}",
               dependabot=f"{before[1]}→{now[1]}", secrets=f"{before[2]}→{now[2]}", critical=now[3], high=now[4])
    for repo, count in new["prs"].items():
        if count > old["prs"].get(repo, 0):
            ev("prs_up", "info", repo, repo=repo, change=f"{old['prs'].get(repo, 0)}→{count}")
    if new["rate"] is not None and old["rate"] is not None:
        if new["rate"] < LOW_RATE <= old["rate"]:
            ev("rate_low", "warn", "", left=new["rate"])
        elif old["rate"] < LOW_RATE <= new["rate"]:
            ev("rate_ok", "ok", "", left=new["rate"])
    return causes.group_events(events)


SHELLS = frozenset({"sh", "bash", "zsh", "dash", "ash", "ksh", "csh", "tcsh", "fish", "cmd", "powershell", "pwsh", "wscript", "cscript", "mshta", "env", "xargs", "busybox"})
SHELL_FLAGS = frozenset({"-c", "/c", "/k", "-command", "-encodedcommand", "-e", "-ec", "-enc", "--command"})
METACHARACTERS = frozenset(";&|<>$`")      # the control characters (new line, NUL ...) are refused separately


def valid_notify_command(command):
    """The list to run (a copy) when `sentinel.notify_command` is a safe one, else None: a list of at most 16 short texts; the first is the ABSOLUTE path of a program that is not a shell or an interpreter of
    commands; no text carries a shell metacharacter or a control character, and no later text has a blank (one argument = one word) or is a flag that makes a program read a command line (-c, /c, -Command)."""
    if not isinstance(command, list) or not 0 < len(command) <= 16 or not all(isinstance(x, str) and 0 < len(x) <= 260 for x in command):
        return None
    if any(c in METACHARACTERS or ord(c) < 32 for x in command for c in x):
        return None
    program = command[0]
    stem = os.path.basename(program.replace("\\", "/")).lower()
    stem = stem.rsplit(".", 1)[0] if stem.rsplit(".", 1)[-1] in ("exe", "bat", "cmd", "com", "sh", "ps1") else stem
    batch = program.rstrip(". ").lower().endswith((".bat", ".cmd"))      # Windows runs these through cmd.exe, which reads the text of the event as commands
    if not (os.path.isabs(program) or ntpath.isabs(program) or program.startswith("/")) or stem in SHELLS or batch:
        return None
    if any(" " in x or chr(9) in x or x.lower() in SHELL_FLAGS for x in command[1:]):
        return None
    return list(command)


class Feed:
    def __init__(self, events_file=EVENTS_FILE, state_file=STATE_FILE, notify_command=None):
        self.events_file, self.state_file = Path(events_file), Path(state_file)
        self.notify_command = valid_notify_command(notify_command)       # an unsafe command is not run at all
        self.notify_rejected = bool(notify_command) and self.notify_command is None
        try:
            self.state = state_io.load_json(self.state_file)
        except (OSError, ValueError):
            self.state = None
        self.was_loading = True
        self.flow = alertflow.Flow()
        if isinstance(self.state, dict) and "flow" in self.state:
            self.flow.restore(self.state.pop("flow"))      # the reminders made and what was held for the summary survive a restart
        self.listeners = []   # functions called with the list of new events (the notifications hang here); a failing one never stops the feed

    def feed(self, snapshot):
        """Call with every snapshot. Returns the events written (possibly none)."""
        if snapshot.get("loading") or not snapshot.get("enabled", True):
            self.was_loading = True
            return []
        new = summarize(snapshot)
        events = diff(self.state, new, True)
        if self.was_loading and self.state is not None:
            events.insert(0, {"kind": "loaded", "code": "loaded", "level": "info", "repo": "", "owner": "main",
                              "text": i18n.t("evt.loaded", reds=len(new["reds"]), rate=new["rate"]), "url": None, "args": {"reds": len(new["reds"]), "rate": new["rate"]}})
        self.was_loading = False
        self.state = new
        self._write_state()
        told, events = self.flow.shape(events, clock())      # silences by pattern, grouping by commit and the summary when there are many (alertflow.py): nothing changes while they are off
        self._write_state()
        self._append(events)
        self._notify(told)
        for listener in self.listeners:
            try:
                if told:
                    listener(told)
            except Exception:   # noqa: BLE001 - a notification problem must never stop the feed
                pass
        return events

    def emit(self, events):
        """Writes events that another sentinel made (their own kind, code, text and url) to the same file and gives them to the same listeners (1.7.3). Returns them."""
        events = [e for e in events if isinstance(e, dict) and e.get("kind")]
        self._append(events)
        for listener in self.listeners:
            try:
                if events:
                    listener(events)
            except Exception:   # noqa: BLE001 - a notification problem must never stop the feed
                pass
        return events

    def _notify(self, events):
        """Optional hook (sentinel.notify_command in actions_monitor.json: a list, run WITHOUT a shell with the text as last argument)
        for what asks for a decision: a new red, a stuck build, a build waiting for its signature. Failures are ignored."""
        if not self.notify_command:
            return
        import subprocess
        for event in events:
            if event.get("kind") in ("red_new", "stuck_new", "pending_sign") and event.get("owner") == "main":
                try:
                    subprocess.Popen(self.notify_command + [event["text"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=envguard.clean_environment())
                except OSError:
                    pass

    def _write_state(self):
        try:
            saved = self.flow.dump()
            state_io.save_text(self.state_file, json.dumps({**self.state, "flow": saved} if saved and isinstance(self.state, dict) else self.state, ensure_ascii=False))
        except OSError:
            pass

    def _append(self, events):
        if not events:
            return
        at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            if state_io.append_events(self.events_file, [{"at": at, **event} for event in events]):      # a storage that is not made of files keeps the feed itself
                return
            with locks.path_lock(self.events_file):      # the purge of the retention rewrites this file under the same lock: no line is lost between the two
                with private_io.open_append(self.events_file) as handle:
                    for event in events:
                        handle.write(json.dumps({"at": at, **event}, ensure_ascii=False) + "\n")
                self._trim()
        except OSError:
            pass

    def _trim(self):
        """Keeps the newest half of the feed once it is past MAX_BYTES. Tolerant: a byte that is not UTF-8 (a cut of power, a bad disk) is read as a replacement character and never raises,
        and a failure here is never allowed to stop the notifications that come after the write."""
        try:
            from github_actions_monitor.storage import retention
            if self.events_file.stat().st_size <= MAX_BYTES or retention.held():
                return
            lines = self.events_file.read_bytes().decode("utf-8", errors="replace").splitlines()
            private_io.write_private(self.events_file, "\n".join(lines[len(lines) // 2:]) + "\n")
        except (OSError, ValueError):
            pass


def clock():
    return time.time()
