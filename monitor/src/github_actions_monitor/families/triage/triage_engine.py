# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The automatic analysis of the new red runs (`ai.auto.*`, OFF by default).

After a cycle, each alert of the feed that is open, REAL, about a run (not a panel) and newer than the moment the switch was turned on is analysed once:

  * the run is read (`gh`, read only): who started it, the failing step and the lines that say what went wrong. A run started by somebody else is left alone; a failure that the log shows to be of the
    platform (network, allowance, runner) is not sent at all;
  * the same failure (same fingerprint: step and lines without times, commits, numbers and folders) is asked ONCE: a run that was run again, a later run or another repository reuse the answer, and the
    alerts that share it are shown as one;
  * the question goes through `sentinel_ai.explain` (the same cleaner, delimiters, cache, budgets and chain as every question) inside its own caps: calls a day, calls a day per repository and estimated
    cost a day. It never runs, merges, writes or closes anything: it returns text;
  * the answer (cause, where, what to do, confidence, one quoted line that is looked for in what was sent) goes into the alert, the brief, the feed, the page and, if `ai.auto.notify`, the channels;
  * a person says whether it was useful; under `ai.auto.min_useful_percent` it stops by itself. When a later commit turns the workflow green a lesson is PROPOSED; nothing is written without approval.

Everything from a log is data of third parties: it is cleaned, cut and never obeyed. Errors are noted and never stop the monitor."""
import json
import re
import threading
import time
from datetime import datetime, timezone

from github_actions_monitor import families, i18n
from github_actions_monitor.app import degraded, toolconfig
from github_actions_monitor.integrations import ai_alerts, ai_excerpt, lessons
from github_actions_monitor.security import private_io
from github_actions_monitor.sentinels import ai_chain, sentinel_ai
from github_actions_monitor.storage import locks

STATE = "ai_triage.json"
REPO_RE = re.compile(r"^[A-Za-z0-9._-]{1,100}\Z")
CACHE_DAYS = 30
MAX_ITEMS = 200
MAX_PROPOSALS = 20
MIN_VOTES = 10      # fewer votes than this never stop anything
VOTES_KEPT = 50
TRIES = 3
LOOK_EVERY = 1800      # seconds between two looks for the green run that would propose a lesson
LOOKS = 6
ROOM = 1500      # of the input limit, the room kept for the header, the history of the repository and the lessons
BUSY = threading.Lock()


def settings(config):
    block = families.block(config, "ai.auto")

    def number(key, low, high, cast=int):
        value = block.get(key)
        ok = isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high
        return cast(value) if ok else cast(families.default_of("ai.auto." + key))

    return {"enabled": block.get("enabled") is True, "daily_limit": number("daily_limit", 0, 500), "repo_daily_limit": number("repo_daily_limit", 1, 100),
            "daily_cost_limit": number("daily_cost_limit", 0, 100000, float), "max_per_cycle": number("max_per_cycle", 1, 10), "history": number("history", 0, 10),
            "min_useful_percent": number("min_useful_percent", 0, 100), "propose_lessons": block.get("propose_lessons", True) is True, "notify": block.get("notify", True) is True,
            "changes": block.get("changes", True) is True}


# -- the state ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def state_path():
    return lessons._data_folder() / STATE


def _today(now):
    return datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d")


def _empty():
    return {"since": 0, "based": 0, "baseline": {}, "day": "", "calls": 0, "cost": 0.0, "repos": {}, "items": {}, "cache": {}, "votes": [], "proposals": []}


def load(path=None):
    try:
        value = json.loads((path or state_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        value = {}
    out = _empty()
    if isinstance(value, dict):
        out.update({k: v for k, v in value.items() if k in out and isinstance(v, type(out[k]))})
    return out


def change(function, now=None):
    """Reads the state, lets `function(state)` change it and writes it, as one step for every thread and process."""
    path = state_path()
    now = time.time() if now is None else now
    private_io.private_dir(path.parent)
    with locks.os_lock(path, 10.0):
        state = load(path)
        if state["day"] != _today(now):
            state.update({"day": _today(now), "calls": 0, "cost": 0.0, "repos": {}})
        result = function(state)
        state["cache"] = {k: v for k, v in state["cache"].items() if now - v.get("at", 0) < CACHE_DAYS * 86400}
        for key in ("items", "cache"):
            if len(state[key]) > MAX_ITEMS:
                state[key] = dict(sorted(state[key].items(), key=lambda kv: kv[1].get("at", 0))[-MAX_ITEMS:])
        state["votes"], state["proposals"] = state["votes"][-VOTES_KEPT:], state["proposals"][-MAX_PROPOSALS:]
        private_io.write_private(path, json.dumps(ai_alerts.redact_data(state), ensure_ascii=False, indent=1) + "\n")
    return result


def usefulness(state):
    votes = [bool(v.get("useful")) for v in state["votes"]]
    return {"votes": len(votes), "useful": sum(votes), "percent": round(100 * sum(votes) / len(votes)) if votes else None}


def paused(cfg, state):
    """Why the automatic analysis does not call now, or "" ."""
    seen = usefulness(state)
    if seen["votes"] >= MIN_VOTES and seen["percent"] < cfg["min_useful_percent"]:
        return "not_useful"
    return ""


def capped(cfg, state, repo):
    if state["calls"] >= cfg["daily_limit"]:
        return "daily_limit"
    if state["repos"].get(repo, 0) >= cfg["repo_daily_limit"]:
        return "repo_daily_limit"
    if cfg["daily_cost_limit"] and state["cost"] >= cfg["daily_cost_limit"]:
        return "daily_cost_limit"
    return ""


def ai_ready(config):
    """"" when the AI can be asked about a failed run, else why not."""
    cfg = sentinel_ai.ai_config(config)
    if cfg["provider"] == "none":
        return "no_provider"
    if "build" not in (cfg.get("events") or []):
        return "event_off"
    if not cfg["daily_limit"]:
        return "daily_limit"
    return ""


def _store():
    from github_actions_monitor.app import actions_monitor
    return actions_monitor.ai_store()


# -- reading a run -----------------------------------------------------------------------------------------------------------------------------------------------------------------------

def read_failure(owner, repo, run, runner):
    """{"step", "log", "actor", "branch", "sha", "workflow_id", "workflow", "event", "conclusion"} of a run, or None when GitHub did not give its failed log."""
    try:
        code, out, _err = runner(["api", f"repos/{owner}/{repo}/actions/runs/{run}"], 60)
        if code != 0:
            return None
        info = json.loads(out)
        code, out, _err = runner(["api", f"repos/{owner}/{repo}/actions/runs/{run}/jobs?per_page=100"], 60)
        if code != 0:
            return None
        step = ai_alerts._failed_step(out)
        code, log, _err = runner(["run", "view", str(run), "--repo", f"{owner}/{repo}", "--log-failed"], 90)
        if not step and code == 0 and not log.strip():
            earlier = ai_alerts._earlier_attempt(owner, repo, run, runner)
            if earlier[2]:
                step, log, code = earlier[0], earlier[1], 0
        if code != 0 or not log.strip():
            return None
        return {"step": " ".join(ai_alerts.CONTROL_RE.sub(" ", step).split())[:160], "log": log, "actor": str((info.get("actor") or {}).get("login") or ""), "branch": str(info.get("head_branch") or ""),
                "sha": str(info.get("head_sha") or ""), "workflow_id": info.get("workflow_id"), "workflow": str(info.get("name") or ""), "event": str(info.get("event") or ""),
                "conclusion": str(info.get("conclusion") or "")}
    except (ValueError, OSError, AttributeError, TypeError, RuntimeError):
        return None
    except Exception as error:      # noqa: BLE001 - a read that fails (a timeout of gh) says nothing
        degraded.note("triage.read", error)
        return None


def ours(owner, actor):
    """Only runs of the account and of its bots go to the model, as with the button of the page."""
    from github_actions_monitor.sentinels import sentinel_local
    return actor.lower() in {owner.lower(), *(a.lower() for a in sentinel_local.BOT_ACTORS)}


def changes(owner, repo, found, run, runner):
    """What changed between the last green run of the same workflow and branch and this red one (`ai.auto.changes`): commit titles and file names, as lines of data; [] when it cannot be read."""
    branch = str(found.get("branch") or "")
    if not found.get("sha") or not found.get("workflow_id") or not re.fullmatch(r"[A-Za-z0-9._/-]{1,100}", branch):
        return []
    try:
        code, out, _err = runner(["api", f"repos/{owner}/{repo}/actions/workflows/{int(found['workflow_id'])}/runs?branch={branch}&status=success&per_page=10"], 60)
        if code != 0:
            return []
        green = next((str(r.get("head_sha") or "") for r in json.loads(out).get("workflow_runs") or [] if int(r.get("id") or 0) < run), "")
        if not re.fullmatch(r"[0-9a-fA-F]{7,64}", green) or not re.fullmatch(r"[0-9a-fA-F]{7,64}", found["sha"]):
            return []
        if green == found["sha"]:
            return ["the same commit passed before: nothing in the code changed (think of the platform, a dependency or a test that depends on time or network)"]
        code, out, _err = runner(["api", f"repos/{owner}/{repo}/compare/{green}...{found['sha']}"], 60)
        if code != 0:
            return []
        info = json.loads(out)
        commits = [" ".join(str((c.get("commit") or {}).get("message") or "").split("\n")[0].split())[:120] for c in info.get("commits") or []][-8:]
        files = [str(f.get("filename") or "")[:120] for f in info.get("files") or []]
        if not commits and not files:
            return []
        head = ["changed since the last green run of this workflow:"] + [f"- commit: {c}" for c in commits]
        return head + ([f"- files ({len(files)}): " + ", ".join(files[:15])] if files else [])
    except Exception as error:      # noqa: BLE001
        degraded.note("triage.read", error)
        return []


def question(config, repo, found, cfg, changed=()):
    """The data sent for one failed run: what it is, what failed before in that repository (`ai.auto.history`) and the excerpt of the log, inside the input limit."""
    head = [f"repo: {repo}", f"workflow: {found['workflow']}", f"branch: {found['branch']}", f"event: {found['event']}", f"failed job and step: {found['step'] or 'not listed'}"]
    past = lessons.failures(config, repo=repo, limit=cfg["history"]) if cfg["history"] and lessons.settings(config)["enabled"] else []
    if past:
        head.append("earlier failures of this repository (context only, they may be unrelated):")
        head += [f"- {e['workflow']}, {e['category']}: {e['root_cause'][:150]}" for e in past]
    head += [c for c in changed][:12]
    limit = ai_chain.task_cfg(sentinel_ai.ai_config(config), "build")[0]["max_input_chars"]
    top = "\n".join(head)
    return top + "\n" + ai_excerpt.excerpt(found["log"], max(1000, limit - len(top) - ROOM))


def rule_advice(config, found, lines):
    """What the monitor says without any model: the category of the lessons and its "do". Kept next to the answer of the AI, so that the two can be compared."""
    own = lessons.settings(config)
    category, _avoidable, label = lessons.classify(" ".join([found["step"], *lines]), lessons.load_rules(egress=own["blocked_egress"], exchange=own["oidc_exchange"]), found["conclusion"])
    lesson = lessons.lesson_for(category) or {}
    return {"category": category, "label": label, "do": lesson.get("do", ""), "lines": [x[:200] for x in lines[:3]]}


def ask(config, data, own_cap):
    """(answer of sentinel_ai.explain, estimated cost of this call)."""
    cfg, store = sentinel_ai.ai_config(config), _store()
    spent = lambda: float(((store.data.get("usage") or {}).get("cost")) or 0.0) if (store.data.get("usage") or {}).get("day") == store.today() else 0.0   # noqa: E731
    before = spent()
    answer = sentinel_ai.explain("build", data, cfg, store, own_cap=own_cap)
    return answer, max(0.0, spent() - before)


def shaped(answer, found, rules, run, now):
    """The analysis as it is kept and shown, from the answer of the model."""
    form = answer.get("form") or {"cause": " ".join(answer.get("text", "").split())[:400], "where": "", "do": "", "confidence": "unknown", "quote": "", "proof": False}
    return {**form, "run": run, "at": int(now), "model": answer.get("model", ""), "step": found["step"], "rules": rules, "sha": found["sha"][:12], "branch": found["branch"], "workflow_id": found["workflow_id"]}


# -- one pass ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def backlog(config, since):
    """{alert id: run} of what was already open before the switch was turned on: those runs are left alone, the next run of the same alert is not."""
    return {a["id"]: ai_alerts.run_id_of(a.get("url")) for a in ai_alerts.alerts(config, states=("open", "acknowledged")) if (a.get("first_seen") or 0) < since}


def candidates(config, since, left=None):
    """The alerts to analyse, oldest first: open, real, about a run, and either opened since the switch was turned on or red with a later run than the one it had then (`left`, see `backlog`)."""
    allowed = sentinel_ai.ai_config(config).get("allowed_repos") or []
    rows = [a for a in ai_alerts.alerts(config, states=("open",))
            if a["class"] == "real" and a.get("conclusion") != "panel" and ai_alerts.run_id_of(a.get("url"))
            and ((a.get("first_seen") or 0) >= since or (left is not None and a["id"] in left and ai_alerts.run_id_of(a.get("url")) != left[a["id"]]))
            and REPO_RE.match(str(a.get("repo") or "")) and (not allowed or a["repo"] in allowed)]
    return sorted(rows, key=lambda a: (a.get("first_seen") or 0, a["repo"], a["workflow"]))


def analyse_alert(config, cfg, alert, owner, runner, now):
    """Analyses one alert and returns its analysis, or None (the reason stays in the state)."""
    run, repo, ident = ai_alerts.run_id_of(alert["url"]), alert["repo"], alert["id"]
    state = load()
    item = state["items"].get(ident) or {}
    if item.get("run") == run:
        if item.get("cause"):
            return None
        waiting = item.get("skip", "")
        if waiting in ("external_actor", "transient") or (waiting == "failed" and item.get("tries", 0) >= TRIES) or (waiting.endswith("_limit") and item.get("day") == _today(now)):
            return None
    tries = item.get("tries", 0) if item.get("run") == run else 0

    def skip(why, count=0):
        change(lambda s: s["items"].__setitem__(ident, {"run": run, "repo": repo, "workflow": alert["workflow"], "skip": why, "tries": tries + count, "day": _today(now), "at": int(now)}), now)

    found = read_failure(owner, repo, run, runner)
    if found is None:
        skip("failed", 1)
        return None
    if not ours(owner, found["actor"]):
        skip("external_actor")
        return None
    lines = ai_excerpt.error_lines(found["log"])
    patterns = [] if any(ai_alerts.ASSERTION_RE.search(x) for x in lines) else ai_alerts.settings(config)["transient_patterns"]
    if ai_alerts.classify(found["conclusion"], "\n".join(lines), patterns)[0] == "transient":
        skip("transient")
        return None
    mark = ai_excerpt.fingerprint(found["step"], lines, repo)
    rules = rule_advice(config, found, lines)
    known = load()["cache"].get(mark) if mark else None
    if known:
        head = next((k for k, v in load()["items"].items() if v.get("fingerprint") == mark and k != ident and not v.get("same_as")), "")
        analysis = {**known, "run": run, "at": int(now), "cached": True, "sha": found["sha"][:12], "branch": found["branch"], "workflow_id": found["workflow_id"], "rules": rules}
        analysis.pop("same_as", None)
        if head:
            analysis["same_as"] = head
    else:
        why = capped(cfg, load(), repo)
        if why:
            skip(why)
            return None
        changed = changes(owner, repo, found, run, runner) if cfg["changes"] else []
        answer, cost = ask(config, question(config, repo, found, cfg, changed), own_cap=True)
        if not answer["ok"]:
            def spent(s):      # a request that fails counts against the caps: a provider that is down is never asked without end
                s["calls"] += 1
                s["repos"][repo] = s["repos"].get(repo, 0) + 1
                s["cost"] = round(s["cost"] + cost, 6)
            change(spent, now)
            skip("failed", 1)
            return {}
        analysis = shaped(answer, found, rules, run, now)

        def count(s):
            if not answer["cached"]:
                s["calls"] += 1
                s["repos"][repo] = s["repos"].get(repo, 0) + 1
                s["cost"] = round(s["cost"] + cost, 6)
            if mark:
                s["cache"][mark] = dict(analysis)
        change(count, now)
    analysis["fingerprint"] = mark
    change(lambda s: s["items"].__setitem__(ident, {**analysis, "repo": repo, "workflow": alert["workflow"], "url": alert["url"]}), now)
    if not analysis.get("cached"):
        remember(config, repo, alert["workflow"], analysis)
    return analysis


def remember(config, repo, workflow, analysis):
    """What the analysis says goes to the panel of the AI (families/aipanel)."""
    from github_actions_monitor.families.aipanel import panel_engine
    said = " ".join(str(analysis.get("cause") or "").split())
    if analysis.get("do"):
        said += " -> " + " ".join(str(analysis["do"]).split())
    panel_engine.note(config, "red", said, repo=repo, scope=(repo,), question=f"{repo} / {workflow}", model=analysis.get("model", ""))


def public(analysis):
    """What goes into the alert, the brief and the feed."""
    return {k: analysis[k] for k in ("run", "at", "cause", "where", "do", "confidence", "quote", "proof", "model", "same_as") if k in analysis}


def tell(config, alert, analysis):
    try:
        from github_actions_monitor.integrations import notifiers
        notifiers.notify(config, {"kind": "ai_alert", "code": "ai_analysis", "level": "warn", "repo": alert["repo"], "owner": "main", "url": alert.get("url"), "args": {},
                                  "text": i18n.t("ui.triage.notice", repo=alert["repo"], workflow=alert["workflow"], cause=" ".join(analysis["cause"].split())[:200])})
    except Exception as error:      # noqa: BLE001 - a channel that fails never stops the analysis
        degraded.note("triage.notify", error)


def run_once(config, runner=None, now=None):
    """One pass: the lessons of what turned green and the analyses of what is new. Returns the ids analysed."""
    cfg = settings(config)
    now = time.time() if now is None else now
    if not cfg["enabled"]:
        if load()["since"]:
            change(lambda s: s.__setitem__("since", 0), now)      # turned off: turning it on again starts from then, never from the backlog
        return []
    if ai_ready(config) or not ai_alerts.settings(config)["enabled"]:
        return []
    runner = runner or ai_alerts.gh_runner
    owner = toolconfig.github_owner(config)
    since = load()["since"]
    if not since:
        since = int(now)
        change(lambda s: s.__setitem__("since", since), now)
    if load()["based"] != since:
        left = backlog(config, since)
        change(lambda s: s.update({"based": since, "baseline": left}), now)
    if cfg["propose_lessons"]:
        propose(config, owner, runner, now)
    if paused(cfg, load()):
        return []
    done, told, asked = {}, [], 0
    for alert in candidates(config, since, load()["baseline"]):
        if asked >= cfg["max_per_cycle"]:
            break
        analysis = analyse_alert(config, cfg, alert, owner, runner, now)
        if analysis is None:
            continue
        if not analysis:      # the provider failed: the rest waits for the next cycle
            break
        asked += 0 if analysis.get("cached") else 1
        done[alert["id"]] = public(analysis)
        if not analysis.get("cached"):      # one cause, one notice: what reuses an answer is shown with it, not told again
            told.append((alert, analysis))
    ai_alerts.annotate(config, done, now)
    if cfg["notify"]:
        for alert, analysis in told:
            tell(config, alert, analysis)
    return list(done)


def tick(config, data):
    """After a cycle: the pass runs in a thread of its own, so that a slow model never holds the monitor; only one at a time."""
    from github_actions_monitor.app import actions_monitor
    if actions_monitor.DEMO["on"] or not (settings(config)["enabled"] or state_path().is_file()) or not BUSY.acquire(blocking=False):      # --demo writes nothing and calls nothing
        return

    def work():
        try:
            run_once(config)
        except Exception as error:      # noqa: BLE001
            degraded.note("triage.pass", error)
        finally:
            BUSY.release()

    threading.Thread(target=work, name="ai-triage", daemon=True).start()


# -- lessons -----------------------------------------------------------------------------------------------------------------------------------------------------------------------------

def propose(config, owner, runner, now):
    """For an analysed alert that is now resolved: when the workflow is green on a LATER commit (not a re-run of the same one), a lesson is proposed for a person to approve."""
    resolved = {a["id"]: a for a in ai_alerts.alerts(config, states=("resolved",))}
    for ident, item in load()["items"].items():
        if ident not in resolved or item.get("closed") or not item.get("cause") or not item.get("workflow_id") or not item.get("proof"):
            continue
        if ("looked" in item and now - item["looked"] < LOOK_EVERY) or item.get("looks", 0) >= LOOKS:
            continue
        branch = str(item.get("branch") or "")
        if not re.fullmatch(r"[A-Za-z0-9._/-]{1,100}", branch):
            continue
        try:
            code, out, _err = runner(["api", f"repos/{owner}/{item['repo']}/actions/workflows/{int(item['workflow_id'])}/runs?branch={branch}&status=success&per_page=1"], 60)
            rows = json.loads(out).get("workflow_runs") or [] if code == 0 else None
        except Exception as error:      # noqa: BLE001
            degraded.note("triage.read", error)
            continue
        if rows is None:
            continue
        sha = str(rows[0].get("head_sha") or "")[:12] if rows and int(rows[0].get("id") or 0) > int(item.get("run") or 0) else ""

        def close(s, ident=ident, item=item, sha=sha):
            kept = s["items"].get(ident, {})
            kept.update({"closed": bool(sha) or kept.get("looks", 0) + 1 >= LOOKS, "looked": int(now), "looks": kept.get("looks", 0) + 1})
            if sha and re.fullmatch(r"[0-9a-fA-F]{7,12}", str(item.get("sha") or "")) and sha != item.get("sha") and not any(p["id"] == ident for p in s["proposals"]):
                s["proposals"].append({"id": ident, "repo": item["repo"], "workflow": item["workflow"], "at": int(now), "category": (item.get("rules") or {}).get("category", "other"),
                                       "what": item["cause"][:300], "why": f"{item['repo']} / {item['workflow']}: {item.get('quote', '')}"[:300],
                                       "do": f"{item.get('do') or item['cause']} (turned green with commit {sha[:7]})"[:300], "guard": ""})
        change(close, now)


def decide_lesson(config, ident, action):
    """approve = the proposed lesson is written to the library (needs `lessons.allow_write`; it replaces the lesson of your own of the same category); reject = it is forgotten."""
    proposal = next((p for p in load()["proposals"] if p["id"] == ident), None)
    if proposal is None or action not in ("approve", "reject"):
        return 404, {"ok": False, "status": "unknown"}
    if action == "approve":
        result = lessons.register(config, {k: proposal[k] for k in ("category", "what", "why", "do", "guard")}, confirm=True, admin=True)
        if not result["ok"]:
            return 409, result
    change(lambda s: s.__setitem__("proposals", [p for p in s["proposals"] if p["id"] != ident]))
    return {"ok": True, "status": "approved" if action == "approve" else "rejected"}


# -- what a person asks ------------------------------------------------------------------------------------------------------------------------------------------------------------------

def vote(config, ident, useful, reset=False):
    if reset:
        change(lambda s: s.__setitem__("votes", []))
        return {"ok": True, "usefulness": usefulness(load())}

    def keep(s):
        item = s["items"].get(str(ident))
        if item is None or not item.get("cause") or not isinstance(useful, bool):
            return False
        item["useful"] = useful
        s["votes"] = [v for v in s["votes"] if v.get("key") != f"{ident}:{item['run']}"] + [{"key": f"{ident}:{item['run']}", "useful": useful}]
        return True
    if not change(keep):
        return 404, {"ok": False, "status": "unknown"}
    return {"ok": True, "usefulness": usefulness(load())}


def explain_now(config, repo, run, runner=None, now=None):
    """One failed run analysed because somebody asked (the command `ai explain`, the MCP tool): counts against `ai.daily_limit`; only a watched repository and a run of the account or its bots."""
    from github_actions_monitor.integrations import mcp_server
    if not isinstance(repo, str) or not REPO_RE.match(repo) or not isinstance(run, int) or isinstance(run, bool) or run <= 0:
        return 400, {"ok": False, "error": "request"}
    allowed = sentinel_ai.ai_config(config).get("allowed_repos") or []
    if not mcp_server.watched(config, repo) or (allowed and repo not in allowed):
        return 403, {"ok": False, "error": i18n.t("err.unknown_repo")}
    why = ai_ready(config)
    if why:
        return 409, {"ok": False, "error": i18n.t("ui.triage.state_" + why)}
    now = time.time() if now is None else now
    owner = toolconfig.github_owner(config)
    found = read_failure(owner, repo, run, runner or ai_alerts.gh_runner)
    if found is None:
        return 502, {"ok": False, "error": i18n.t("ui.triage.no_log")}
    if not ours(owner, found["actor"]):
        return 403, {"ok": False, "error": i18n.t("err.external_actor")}
    lines = ai_excerpt.error_lines(found["log"])
    rules = rule_advice(config, found, lines)
    mark = ai_excerpt.fingerprint(found["step"], lines, repo)
    known = load()["cache"].get(mark) if mark else None
    if known:
        analysis = {**known, "run": run, "cached": True, "rules": rules}
    else:
        cfg = settings(config)
        changed = changes(owner, repo, found, run, runner or ai_alerts.gh_runner) if cfg["changes"] else []
        answer, _cost = ask(config, question(config, repo, found, cfg, changed), own_cap=False)
        if not answer["ok"]:
            return 409, {"ok": False, "error": answer["error"]}
        analysis = {**shaped(answer, found, rules, run, now), "cached": answer["cached"]}
        if mark:
            change(lambda s: s["cache"].__setitem__(mark, dict(analysis)), now)
        if not answer["cached"]:
            remember(config, repo, f"run {run}", analysis)
    return {"ok": True, "repo": repo, **ai_alerts.redact_data(public(analysis)), "cached": bool(analysis.get("cached")), "step": found["step"], "rules": rules, "label": i18n.t(sentinel_ai.LABEL)}


def view(config):
    cfg = settings(config)
    state = load()
    today = _today(time.time()) == state["day"]
    why = "off" if not cfg["enabled"] else (ai_ready(config) or ("feed_off" if not ai_alerts.settings(config)["enabled"] else paused(cfg, state)))
    items = [{"id": k, **{f: v.get(f) for f in ("repo", "workflow", "url", "run", "at", "cause", "where", "do", "confidence", "quote", "proof", "model", "rules", "useful", "same_as", "skip", "cached")}}
             for k, v in sorted(state["items"].items(), key=lambda kv: -kv[1].get("at", 0))[:30]]
    return ai_alerts.redact_data({"enabled": cfg["enabled"], "state": why or "on", "calls": state["calls"] if today else 0, "daily_limit": cfg["daily_limit"],
                                  "cost": state["cost"] if today else 0.0, "daily_cost_limit": cfg["daily_cost_limit"], "usefulness": usefulness(state), "min_useful_percent": cfg["min_useful_percent"],
                                  "items": items, "proposals": state["proposals"], "can_write_lessons": lessons.settings(config)["allow_write"]})
