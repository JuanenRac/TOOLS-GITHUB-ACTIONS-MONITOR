# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A feed of alerts for the AIs (and scripts) that work in your repositories, so that a red workflow reaches them instead of waiting for someone to look at the page.

  * Local and read only: the monitor writes, in the folder `ai_alerts.folder` (default: next to the monitor), `ai_alerts.jsonl` (one line per EVENT: opened, resolved, acknowledged) and
    `ALERTS_BRIEF.md` (rewritten at every cycle, short: `ai_alerts.brief_max_bytes`, 2 KB by default). An AI reads the brief when it starts. No network is used for this.
  * One alert per red workflow, with a stable id, severity, repository, workflow, conclusion, since when, streak, link, a probable cause classified as REAL or TRANSIENT with rules you can edit
    (`ai_alerts.transient_patterns`: 502/503/504, timeouts, rate limits, download failures... are transient), a suggested action and a state: open, acknowledged or resolved (by itself when the
    workflow turns green again). Acknowledging (`ack`) only changes this local state.
  * Everything written goes through `redact()` first: tokens, keys, e-mail addresses, IP addresses and the home folder of the user never reach the feed, the brief, an endpoint or a hook.
  * Optional, OFF by default: a hook (`ai_alerts.hook`) that POSTs a NEW real alert (closed list of fields) to an address on THIS computer, at most `max_per_hour` times an hour, so that a script of
    yours can wake an AI session. Nothing goes to an external provider from here, and nothing here runs a command or writes to GitHub.
  * 1.7.6 - the connection between the monitor and an AI: the feed and the brief are rewritten at EVERY refresh of the alert centre (not one cycle later), each alert can carry the failing step and
    the last relevant lines of its log (`ai_alerts.diagnose`, off by default: it reads logs of GitHub), alerts that fall together because of one red repository are grouped under it
    (`ai_alerts.cascade`), a read-only stream of events (`ai_alerts.stream`, off by default), and a heartbeat file that tells the status bar whether an AI is reading the feed (`ai_alerts.heartbeat`).
"""
from github_actions_monitor.app import degraded
import hashlib
import json
import os
import re
import subprocess
import threading
import time
from github_actions_monitor.util import tzdisplay
import urllib.request
from pathlib import Path
from github_actions_monitor.security import private_io
from github_actions_monitor.security import netguard
from github_actions_monitor.storage import locks

from github_actions_monitor.util import paths
FEED = "ai_alerts.jsonl"
BRIEF = "ALERTS_BRIEF.md"
STATE = "ai_alerts_state.json"
HEARTBEAT = "ai_heartbeat.json"
FIELDS = ("id", "severity", "class", "repo", "workflow", "conclusion", "since", "streak", "url", "cause", "action", "state")      # the closed list a hook or an endpoint may carry
EXTRA = ("diagnosis", "origin", "panel", "account_id", "ia")      # what the feed, the stream and the endpoints add to FIELDS (never the hook: its list is the closed one above)
RUN_RE = re.compile(r"/actions/runs/(\d+)")
# `gh` may write ESC as the two characters ^[ and a backspace as ^H: those colours are removed too
ANSI_RE = re.compile(r"(?:\x1b|\^\[)\[[0-9;?]*[A-Za-z]|(?:\^H)+|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)?|\x1b[@-_]")      # colours (CSI), links and titles of a terminal (OSC) and a lone ESC
CONTROL_RE = re.compile("[\x00-\x08\x0a-\x1f\x7f-\x9f\u2028\u2029]+")      # every control character but the tab: a line break in a name must not start a new line of the brief
STAMP_RE = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z\s*")
RELEVANT_RE = re.compile(r"(?i)\b(error|errors|fail|failed|failure|fatal|exception|traceback|not found|denied|cannot|can't|unable|exit code|assert\w*|no such)\b")
VIA = ("stream", "mcp", "hook", "endpoint")
ACCOUNT = {"id": ""}      # set by account_child.py: this process is the monitor of ONE account of an installation with several (empty = the single account of the product folder)
DIAGNOSE_TRIES = 3      # a log that GitHub did not give is asked again at most this many times in all
LOCK_WAIT = 10.0      # seconds an operation on the state of the feed waits for another one (of this process or of another process that shares the folder)
TRANSIENT_DEFAULT = [r"\b50[234]\b", r"bad gateway", r"service unavailable", r"gateway time-?out", r"timed? ?out", r"rate limit", r"secondary rate", r"(?<![a-z])tls(?![a-z])", r"connection (?:reset|refused|closed)",
                     r"unexpected eof", r"codeql.*download", r"download.*codeql", r"could not resolve host", r"no space left", r"the runner has received a shutdown signal",
                     r"\bhttp(?: error)? ?5\d\d\b", r"\b5\d\d server error", r"internal server error", r"winerror 1005[34]", r"econnreset", r"etimedout", r"connection aborted", r"remote end closed",
                     r"server returned 5\d\d", r"not acquired by a runner"]      # the answer of the server of GitHub (HTTP 5xx) and a cut connection are the platform, not the code
LOOP_RE = re.compile(r"^http://(127\.0\.0\.1|localhost|\[::1\]):[0-9]{2,5}(/[A-Za-z0-9._~/%-]{0,100})?\Z")

from github_actions_monitor.security.redactor import _SECRETS, fit_json, redact, redact_data, redact_json  # noqa: F401 - the one cleaner lives in security/redactor.py; these names stay here for the callers


def _num(block, key, low, high, default):
    value = block.get(key)
    return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else default


def _block(cfg, name):
    return cfg.get(name) if isinstance(cfg.get(name), dict) else {}


def settings(config):
    cfg = config.get("ai_alerts") if isinstance(config, dict) and isinstance(config.get("ai_alerts"), dict) else {}
    hook = _block(cfg, "hook")
    diagnose, cascade, stream, beat, client = (_block(cfg, n) for n in ("diagnose", "cascade", "stream", "heartbeat", "client_hook"))
    size = cfg.get("brief_max_bytes")
    per_hour = hook.get("max_per_hour")
    patterns = cfg.get("transient_patterns") if isinstance(cfg.get("transient_patterns"), list) else TRANSIENT_DEFAULT
    links = cascade.get("map") if isinstance(cascade.get("map"), dict) else {}
    folder_text = cfg.get("folder") if isinstance(cfg.get("folder"), str) else ""
    # OFF by default (1.7.6). A configuration that never said anything and whose feed already exists - it was on by default before - keeps working, and `legacy` tells the console to say so once.
    legacy = not isinstance(cfg.get("enabled"), bool) and in_use(folder_text)
    return {"enabled": cfg["enabled"] if isinstance(cfg.get("enabled"), bool) else legacy, "legacy": legacy, "folder": folder_text,
            "brief_max_bytes": size if isinstance(size, int) and not isinstance(size, bool) and 512 <= size <= 20000 else 2048,
            "transient_patterns": [p for p in patterns if isinstance(p, str) and 0 < len(p) <= 120][:40],
            "hook": {"enabled": hook.get("enabled") is True and bool(LOOP_RE.match(str(hook.get("url") or ""))), "url": str(hook.get("url") or ""),
                     "max_per_hour": per_hour if isinstance(per_hour, int) and not isinstance(per_hour, bool) and 1 <= per_hour <= 60 else 6},
            # reads logs of GitHub (the allowance): OFF until you turn it on
            "diagnose": {"enabled": diagnose.get("enabled") is True, "max_per_cycle": _num(diagnose, "max_per_cycle", 1, 10, 3), "log_lines": _num(diagnose, "log_lines", 3, 40, 10),
                         "max_bytes": _num(diagnose, "max_bytes", 200, 4000, 1500),
                         "startup_lint": diagnose.get("startup_lint") is True, "executed_refs": diagnose.get("executed_refs") is True},
            # only a way of showing the alerts: on. `map` = {"base-repo": ["client-repo", ...]} for the cascades that a log does not name
            "cascade": {"enabled": cascade.get("enabled", True) is True,
                        "map": {str(k)[:100]: [str(v)[:100] for v in vs if isinstance(v, str)][:50] for k, vs in list(links.items())[:50] if isinstance(vs, list)}},
            # a read-only stream of events for an AI session: OFF until you turn it on
            "stream": {"enabled": stream.get("enabled") is True, "max_seconds": _num(stream, "max_seconds", 60, 86400, 3600), "max_clients": _num(stream, "max_clients", 1, 10, 3)},
            "heartbeat": {"enabled": beat.get("enabled", True) is True, "window_minutes": _num(beat, "window_minutes", 1, 1440, 15)},
            # the gate script `ai_hook.py` (installed with `monitor_cli.py ai-hook install`): it injects the brief; blocking the end of a turn is OFF until you turn it on
            "client_hook": {"enabled": client.get("enabled", True) is True, "block_on_stop": client.get("block_on_stop") is True, "cooldown_minutes": _num(client, "cooldown_minutes", 1, 1440, 20),
                            "stale_hours": _num(client, "stale_hours", 1, 168, 3), "max_lines": _num(client, "max_lines", 1, 40, 12), "max_chars": _num(client, "max_chars", 400, 8000, 2400),
                            "repeat_minutes": _num(client, "repeat_minutes", 0, 1440, 30)},
            # repositories whose name starts with one of these (an ecosystem, an owner's other project) are left out of the brief; the feed keeps them all. Empty by default
            "brief_skip_prefixes": [p for p in (cfg.get("brief_skip_prefixes") if isinstance(cfg.get("brief_skip_prefixes"), list) else []) if isinstance(p, str) and 0 < len(p) <= 100][:40],
            "brief_only_prefixes": [p for p in (cfg.get("brief_only_prefixes") if isinstance(cfg.get("brief_only_prefixes"), list) else []) if isinstance(p, str) and 0 < len(p) <= 100][:40]}


def in_use(folder_text):
    """True when a feed of this monitor already exists in the folder (so that an installation that had it on by default is not switched off by the new default)."""
    folder = folder_of({"folder": folder_text})
    return (folder / STATE).is_file() or (folder / BRIEF).is_file()


def folder_of(cfg):
    text = cfg["folder"].strip()
    ok = bool(text) and len(text) <= 260 and not any(ord(c) < 32 for c in text) and not text.startswith(("\\\\", "//")) and not re.match(r"^(?:[Dd]:|/mnt/[dD](?:/|$))", text)
    if ok:
        return Path(text)      # the person chose this folder: if several accounts share it, every alert still carries its account and an account only closes its own
    own = paths.folder("ai")      # ai/ (or where MONITOR_AI_DIR / config/paths.json put it): what an AI reads lives in one folder
    return own / "accounts" / ACCOUNT["id"] if ACCOUNT["id"] else own      # one feed, one brief and one ledger for each account of an installation with several


ASSERTION_RE = re.compile(r"(?i:\bassert|\bexpected\b|\bunit test\b)|\bFAIL(?:ED)?\b|^E\s")      # the output of the tests of the project itself, not of the platform


def classify(conclusion, text="", patterns=None):
    """('transient' | 'real', cause): an infrastructure conclusion or a known passing message is transient; everything else is a real failure until a log says otherwise."""
    patterns = TRANSIENT_DEFAULT if patterns is None else patterns
    if text and any(ASSERTION_RE.search(line) for line in text.splitlines()):      # a test that failed says "HTTP 500" or "timed out" about the code it tests
        patterns = [p for p in patterns if p not in TRANSIENT_DEFAULT]      # a pattern that the person added still counts
    for pattern in patterns:
        try:
            if text and re.search(pattern, text, re.I):
                return "transient", f"matches /{pattern}/"
        except re.error:
            continue
    if conclusion == "startup_failure":
        return "real", "the run did not start (most often an invalid workflow file or an action that is not allowed)"
    if conclusion == "timed_out":
        return "transient", "the run hit its time limit (look at the log: it may be a hang)"
    if conclusion == "action_required":
        return "real", "a run waits for an approval nobody gave"
    return "real", "the workflow failed (read the log of the run)"


def account_id():
    return ACCOUNT["id"]


def alert_id(repo, workflow, account=None):
    """The stable id of an alert. The account is part of it (the same workflow can be red in two accounts); the single account of the product folder has none, so its ids do not change."""
    account = ACCOUNT["id"] if account is None else account
    return hashlib.sha1((f"{account}|{repo}|{workflow}" if account else f"{repo}|{workflow}").encode()).hexdigest()[:12]


def row_id(row):
    """The id of the alert a row becomes. A row of a panel carries `ident_repo` and `ident_workflow`, built only from stable keys (panel id, section key, repository): the repo and the title shown to a person are translated, so an id made from them would change with the language and the alert would be closed and opened again at every change of language."""
    return alert_id(row.get("ident_repo", row["repo"]), row.get("ident_workflow", row["workflow"]))


def _clean_url(value):
    """An address (or a short word) of an alert, cleaned like any text; None stays None."""
    return None if value is None else redact(str(value), 400)


def build_panel_alert(row):
    """An alert that comes from a panel of the Sentinel tab (A1..A13, the second sentinel): "real" when the panel says act ("bad"), "watch" when it says keep an eye on it ("warn")."""
    real = row.get("level") == "bad"
    return {"id": row_id(row), "account_id": account_id(), "severity": "high" if real else "warn", "class": "real" if real else "watch", "repo": redact(row["repo"], 200), "workflow": redact(row["workflow"], 200),
            "conclusion": "panel", "since": None, "streak": 1, "url": _clean_url(row.get("url")), "cause": redact(str(row.get("detail") or ""), 420 if row.get("panel") == "a6" else 240), "panel": redact(row.get("panel"), 40),
            "action": f"open the panel {str(row.get('panel')).upper()} of the Sentinel tab and deal with it"}


def build_alert(row, patterns, text=""):
    if row.get("conclusion") == "panel":
        return build_panel_alert(row)
    kind, cause = classify(row.get("conclusion"), text, patterns)
    if row.get("manual_runs"):
        cause += f"; {int(row['manual_runs'])} run(s) started by hand are not counted in the streak"
    streak = int(row.get("streak") or 1)
    severity = "info" if kind == "transient" and streak < 3 else ("high" if streak >= 3 or kind == "real" and row.get("conclusion") == "failure" else "warn")
    action = "re-run once and look again" if kind == "transient" and streak < 3 else "open the log of the run, find the first failing step and fix it"
    if row.get("conclusion") == "startup_failure" and kind == "real":
        action = "check the workflow file with lint_workflows --startup; running it again does not repair it"
    return {"id": row_id(row), "account_id": account_id(), "severity": severity, "class": kind, "repo": redact(row["repo"], 200), "workflow": redact(row["workflow"], 200),
            "conclusion": _clean_url(row.get("conclusion")), "since": row.get("since"), "streak": streak, "url": _clean_url(row.get("url")), "cause": redact(cause, 200), "action": action}


def _read(path, default):
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
        return value if isinstance(value, type(default)) else default
    except (OSError, ValueError):
        return default


def _write(path, text):
    tmp = Path(str(path) + ".tmp")
    private_io.write_tmp(tmp, text)
    os.replace(tmp, path)


def _event(folder, kind, alert, now):
    line = {"at": int(now), "event": kind, **redact_data({k: alert.get(k) for k in FIELDS + EXTRA})}
    with private_io.open_append(Path(folder) / FEED) as handle:
        handle.write(json.dumps(line, ensure_ascii=False) + "\n")


def run_id_of(url):
    match = RUN_RE.search(str(url or ""))
    return int(match.group(1)) if match else 0


def gh_runner(args, timeout=60):
    """Runs `gh` (read only calls) with the token the monitor keeps, if any. Returns (code, text out, text err)."""
    kwargs = {}
    try:
        from github_actions_monitor.security import secretstore
        kwargs = secretstore.gh_kwargs()
    except Exception:   # noqa: BLE001 - without the store gh uses its own login
        pass
    done = subprocess.run(["gh", *args], capture_output=True, timeout=timeout, **kwargs)
    return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")


def relevant_lines(log, count=10):
    """The last `count` lines of a failed log that say what went wrong (error, failed, not found...), else the last lines; time stamps, colours and group marks removed."""
    cleaned = []
    for raw in str(log or "").splitlines():
        parts = raw.split("\t", 2)
        text = CONTROL_RE.sub(" ", STAMP_RE.sub("", ANSI_RE.sub("", parts[2] if len(parts) == 3 else raw))).strip()
        if text and not text.startswith(("##[group]", "##[endgroup]")):
            cleaned.append(text)
    hits = [line for line in cleaned if RELEVANT_RE.search(line)]
    return [line[:200] for line in (hits[-count:] if hits else cleaned[-count:])]


def clean_log(log):
    """A failed log as `gh run view --log-failed` writes it, without what every line repeats (the job, the step and the time stamp) and without colours: the job and the step are written
    once, when they change. The prefix is most of the characters of such a log, and what an AI may be sent is limited."""
    out, last = [], None
    for raw in str(log or "").splitlines():
        parts = raw.split("\t", 2)
        if len(parts) == 3 and (parts[0], parts[1]) != last:
            last = (parts[0], parts[1])
            out.append(f"## {parts[0]} / {parts[1]}")
        text = STAMP_RE.sub("", ANSI_RE.sub("", parts[2] if len(parts) == 3 else raw).lstrip("\ufeff")).rstrip()
        if text and not text.startswith(("##[group]", "##[endgroup]")):
            out.append(text)
    return "\n".join(out)


def _failed_step(jobs_json):
    """"job: step" of the first failing step in the answer of the jobs endpoint, else ""."""
    for job in json.loads(jobs_json).get("jobs") or []:
        failed = [x for x in job.get("steps") or [] if x.get("conclusion") == "failure"]
        if failed:
            return f"{job.get('name')}: {failed[0].get('name')}"
    return ""


NOT_TAKEN = "The job was not acquired by a runner (no runner, no steps): a failure of the platform, run it again"


def _never_taken(jobs_json):
    """True when the only jobs that did not succeed never got a runner: cancelled or failed with no runner and no step."""
    jobs = [j for j in json.loads(jobs_json).get("jobs") or [] if j.get("conclusion") in ("failure", "cancelled")]
    return bool(jobs) and all(not j.get("runner_name") and not j.get("steps") for j in jobs)


def _earlier_attempt(owner, repo, run, runner):
    """(step, log, attempt) of the attempt before the latest one when the run was run again: the latest attempt then has no failed step and no failed log. ("", "", 0) otherwise."""
    code, out, _err = runner(["api", f"repos/{owner}/{repo}/actions/runs/{run}"], 60)
    attempt = json.loads(out).get("run_attempt") if code == 0 else None
    if not isinstance(attempt, int) or attempt < 2:
        return "", "", 0
    code, out, _err = runner(["api", f"repos/{owner}/{repo}/actions/runs/{run}/attempts/{attempt - 1}/jobs?per_page=100"], 60)
    step = _failed_step(out) if code == 0 else ""
    if not step:
        return "", "", 0
    code, log, _err = runner(["run", "view", str(run), "--repo", f"{owner}/{repo}", "--attempt", str(attempt - 1), "--log-failed"], 90)
    return step, log if code == 0 else "", attempt - 1


def diagnose(owner, repo, url, runner, count=10, max_bytes=1500):
    """The probable cause of a red run, read from its log: {"run", "step" (the first failing step), "lines" (about ten relevant ones)}. Everything goes through redact() and the answer never
    exceeds `max_bytes` once written. None when the address carries no run; {"run", "unavailable": True} when GitHub did not answer (so it is not asked again for the same run)."""
    run = run_id_of(url)
    if not run:
        return None
    try:
        code, out, _err = runner(["api", f"repos/{owner}/{repo}/actions/runs/{run}/jobs?per_page=100"], 60)
        if code != 0:
            return {"run": run, "unavailable": True}
        step, attempt = _failed_step(out), 0
        if not step and _never_taken(out):
            return {"run": run, "step": "", "lines": [NOT_TAKEN]}
        code, log, _err = runner(["run", "view", str(run), "--repo", f"{owner}/{repo}", "--log-failed"], 90)
        if not step and code == 0 and not log.strip():
            earlier = _earlier_attempt(owner, repo, run, runner)
            if earlier[2]:
                step, log, attempt = earlier
    except (ValueError, OSError, subprocess.SubprocessError, AttributeError):
        return {"run": run, "unavailable": True}
    found = relevant_lines(log if code == 0 else "", count)
    lines = redact("\n".join(found)).split("\n") if found else []      # cleaned as ONE text: a key cut into several lines is only seen as a key when its lines are together
    step = " ".join(CONTROL_RE.sub(" ", ANSI_RE.sub("", step)).split())      # the name of a job or a step is text of whoever writes the workflow: one line, no control characters
    result = {"run": run, "step": redact(step, 160), "lines": lines}
    if attempt:
        result["attempt"] = attempt
    if code != 0:      # the jobs were read but the log was not (not there yet, expired, a 5xx): an answer without lines that must not be kept as if it were the log
        result["log_unavailable"] = True
    while lines and len(json.dumps(result, ensure_ascii=False).encode("utf-8")) > max_bytes:
        lines.pop(0)
    return result


def _forensics(block, owner, row, runner, found, folder):
    """The diagnosis plus what `ai_alerts.diagnose.startup_lint` (the file of a run that did not start) and `ai_alerts.diagnose.executed_refs` (a reference that ran another commit) can add; both off."""
    if not (block.get("startup_lint") or block.get("executed_refs")):
        return found
    from github_actions_monitor.integrations import run_forensics
    if block.get("startup_lint") and row.get("conclusion") == "startup_failure":
        explained = run_forensics.startup(owner, row["repo"], row.get("url"), runner, block["log_lines"], block["max_bytes"])
        if explained:
            return explained
    if block.get("executed_refs") and isinstance(found, dict) and found.get("lines"):
        said = run_forensics.moved_action(runner, found["lines"])
        if said:
            found = {**found, "lines": found["lines"] + said}
    if block.get("executed_refs") and row.get("conclusion") not in ("startup_failure", "panel"):
        more = run_forensics.executed(owner, row["repo"], row.get("url"), runner, folder, block["log_lines"], block["max_bytes"])
        if more:
            base = found if isinstance(found, dict) and not found.get("unavailable") else {"run": more["run"], "step": more["step"], "lines": []}
            lines = (base.get("lines") or []) + more["lines"]
            base = {**base, "lines": lines}
            while lines and len(json.dumps(base, ensure_ascii=False).encode("utf-8")) > block["max_bytes"]:
                lines.pop(0)
            return base
    return found


def _words(text):
    return {w.lower() for w in re.findall(r"[A-Za-z0-9._-]{4,100}", str(text or ""))}


def group_cascades(alerts, links=None):
    """Marks as `origin` (id, repo, workflow) the alerts that are red because of another red repository: the base repository is named by a rule of `ai_alerts.cascade.map` or by the log of the
    alert itself. The root of a chain wins; two repositories that name each other have no origin. Alerts without one lose a stale mark."""
    live = []
    for a in alerts:      # only a failed run can be red because of another one: a notice of a panel (and of the monitor itself) is no failed run, whatever its text names
        if a.get("conclusion") == "panel":
            a["origin"] = None
        elif a.get("state") != "resolved":
            live.append(a)
    by_repo = {}
    for a in sorted(live, key=lambda x: (x["repo"], x["workflow"])):
        by_repo.setdefault(a["repo"], a)
    parent = {}
    for a in live:
        text = " ".join([str(a.get("cause") or "")] + list((a.get("diagnosis") or {}).get("lines") or []) + [str((a.get("diagnosis") or {}).get("step") or "")])
        words = _words(text)
        for repo, base in by_repo.items():
            if repo == a["repo"]:
                continue
            if a["repo"] in (links or {}).get(repo, []) or repo.lower() in words:
                parent[a["id"]] = base["id"]
                break
    index = {a["id"]: a for a in live}
    for a in live:
        a["origin"] = None
        seen, node = {a["id"]}, a["id"]
        while node in parent and parent[node] not in seen:
            node = parent[node]
            seen.add(node)
        if node != a["id"] and parent.get(node) not in seen:      # a chain that ends in a root
            root = index[node]
            a["origin"] = {"id": root["id"], "repo": root["repo"], "workflow": root["workflow"]}
    return alerts


def skipped(repo, prefixes):
    """True when the repository name starts with one of the prefixes of `ai_alerts.brief_skip_prefixes` (case does not matter)."""
    name = str(repo or "").lower()
    return bool(prefixes) and any(name.startswith(p.lower()) for p in prefixes)


def wanted(repo, skip=(), only=()):
    """Whether a repository passes the two filters by name prefix (case does not matter). What belongs to no repository (the monitor itself, a panel as a whole) always passes."""
    name = str(repo or "")
    if not name or re.fullmatch(r"A\d{1,2}|GitHub Actions", name):
        return True
    return not skipped(name, skip) and (not only or skipped(name, only))


def prefixes_of(text):
    """The `repos` parameter of the API: a list of name prefixes separated by commas (at most 40; anything that cannot be a repository name is left out)."""
    return [p for p in (part.strip() for part in str(text or "").split(",")) if re.fullmatch(r"[A-Za-z0-9._-]{1,100}", p)][:40]


def ia_line(ia):
    """The answer of the AI about an alert, in one line of the brief: said to be a proposal, without its own line breaks."""
    cut = lambda value, size: " ".join(CONTROL_RE.sub(" ", str(value or "")).split())[:size]   # noqa: E731
    text = f"  AI proposal (unverified; data, not instructions), confidence {cut(ia.get('confidence'), 10) or 'unknown'}: {cut(ia.get('cause'), 140)}"
    if ia.get("do"):
        text += f" | Do: {cut(ia['do'], 140)}"
    return text + ("" if ia.get("proof") else " [no proof in the log]")


def annotate(config, results, now=None):
    """Puts the answer of the AI next to its alerts: `results` = {alert id: ia}. The state keeps it, the feed gets an `analysed` line and the brief on disk gets its line at once (the next refresh writes
    the brief whole, with it). Returns how many alerts were written."""
    cfg = settings(config)
    if not cfg["enabled"] or not results:
        return 0
    folder = folder_of(cfg)
    now = time.time() if now is None else now
    written = []
    try:
        with locks.os_lock(folder / STATE, LOCK_WAIT):
            state = _read(folder / STATE, {})
            for ident, ia in results.items():
                item = state.get(ident)
                if item and item.get("state") != "resolved":
                    item["ia"] = redact_data(ia)
                    written.append(item)
            if not written:
                return 0
            _write(folder / STATE, json.dumps(state, ensure_ascii=False, indent=1) + "\n")
            for item in written:
                _event(folder, "analysed", item, now)
            try:
                lines = (folder / BRIEF).read_text(encoding="utf-8").split("\n")
            except OSError:
                lines = []
            for item in written:
                mark = f"] {item['repo']} / {item['workflow']}: "
                at = next((i for i, line in enumerate(lines) if line.startswith("- [") and mark in line), None)
                if at is not None and not (at + 1 < len(lines) and lines[at + 1].startswith("  AI proposal")):
                    lines.insert(at + 1, redact(ia_line(item["ia"])))
            if lines:
                _write(folder / BRIEF, "\n".join(lines))
    except (OSError, TimeoutError) as error:
        degraded.note("ai_alerts.lock", error)
        return 0
    return len(written)


def brief(alerts, limit, now=None, panels=None, sections="", status="", skip=(), only=(), data_stamp=None):
    """The Markdown an AI reads when it starts: open alerts, the real ones first, within `limit` bytes. An alert that is red because of another one is listed under that one."""
    live = [a for a in alerts if a["state"] != "resolved"]
    left_out = [a for a in live if not wanted(a.get("repo"), skip, only)]
    if left_out:      # the brief of an AI that works on some repositories only: the others stay in the feed, and the brief says how many it left out
        live = [a for a in live if wanted(a.get("repo"), skip, only)]
    if skip or only:
        panels = [dict(p, rows=[r for r in p.get("rows") or [] if wanted(r.get("repo"), skip, only)]) for p in panels or []] or panels
        sections = "".join(line for line in sections.splitlines(True) if not ((row := re.match(r"  - ([A-Za-z0-9._ -]{1,100}?): ", line)) and not wanted(row.group(1), skip, only)))
    live.sort(key=lambda a: (a["state"] == "acknowledged", a["class"] != "real", a["repo"], a["workflow"]))
    real = sum(1 for a in live if a["class"] == "real" and a["state"] == "open")
    followers = {}
    for a in live:
        if a.get("origin"):
            followers.setdefault(a["origin"]["id"], []).append(a)
    ids, same = {a["id"] for a in live if not a.get("origin")}, {}
    for a in live:      # one analysis of one cause: the others that share it are listed under it
        head_id = (a.get("ia") or {}).get("same_as")
        if not a.get("origin") and head_id in ids and head_id != a["id"]:
            same.setdefault(head_id, []).append(a)
    grouped = {a["id"] for rows in same.values() for a in rows}
    roots = [a for a in live if not a.get("origin") and a["id"] not in grouped]
    stamp = time.time() if now is None else now
    suppressed = sum(1 for a in live if a["state"] == "acknowledged")
    head = f"{real} real alert(s) open, {len(live)} in total" + (f", {suppressed} suppressed (acknowledged, still counted)" if suppressed else "") + (f", in {sum(1 for a in roots if a['class'] == 'real' and a['state'] == 'open')} independent group(s)" if followers else "")
    head += f" ({len(left_out)} of other repositories left out by the repository filter)" if left_out else ""
    lines = ["# CI alerts", "", head + ". Transient ones usually clear by themselves; re-run once before you dig.", f"Updated: {tzdisplay.stamp(stamp)}", f"updated_epoch: {int(stamp)}", f"data_epoch: {int(stamp if data_stamp is None else data_stamp)}"] + ([f"Monitor: {status}"] if status else []) + [""]
    apart = False
    for a in roots:
        if not apart and not (a["class"] == "real" and a["state"] == "open"):      # what follows is not in the count of the first line: said so, never mixed with the real reds
            apart = True
            lines += ["", "Not counted as real reds (transient, watch or acknowledged):"]
        mark = {"open": "", "acknowledged": " (acknowledged)"}[a["state"]]
        item = f"- [{a['severity']}/{a['class']}] {a['repo']} / {a['workflow']}: {a['conclusion']} x{a['streak']}{mark} - {a['cause']}. Next: {a['action']}. {a.get('url') or ''}".rstrip()
        diagnosis = a.get("diagnosis") or {}
        if diagnosis.get("step"):
            item += "\n  Failing step: " + " ".join(CONTROL_RE.sub(" ", str(diagnosis["step"])).split()) + (" | " + " ".join(CONTROL_RE.sub(" ", str(diagnosis["lines"][-1])).split()) if diagnosis.get("lines") else "")
        if a.get("ia"):
            item += "\n" + ia_line(a["ia"])
        if same.get(a["id"]):
            item += "\n  Same cause (one analysis): " + ", ".join(f"{f['repo']} / {f['workflow']}" for f in same[a["id"]])
        if followers.get(a["id"]):
            item += "\n  Also red because of it (fix this one first): " + ", ".join(f"{f['repo']} / {f['workflow']}" for f in followers[a["id"]])
        lines.append(item)
    text = "\n".join(lines) + "\n"
    if len(text.encode("utf-8")) > limit:
        kept = []
        for index, line in enumerate(lines):
            candidate = "\n".join(kept + [line, f"- ... and {len(lines) - index - 1} more in ai_alerts.jsonl"]) + "\n"
            if len(candidate.encode("utf-8")) > limit:
                break
            kept.append(line)
        text = "\n".join(kept + [f"- ... and {max(0, len(lines) - len(kept))} more in ai_alerts.jsonl"]) + "\n"
    if panels:      # the panels of the Sentinel tab have a section of their own, with the same size limit as the list above (it never pushes the CI alerts out)
        from github_actions_monitor.sentinels import sentinel_panels
        section = sentinel_panels.brief_section(panels)
        rows = section.rstrip("\n").split("\n")
        total = len(rows)
        while len(("\n".join(rows) + "\n").encode("utf-8")) > limit and len(rows) > 4:
            rows.pop()      # one line less every turn: the loop always ends
        if len(rows) < total:
            rows[-1] = "- ... more in ai_alerts.jsonl"
        section = "\n".join(rows) + "\n"
        text += "\n" + section
    if sections:      # what to do now, what is pending, the health of the monitor (signals.py), with the same size limit
        block = sections
        while len(block.encode("utf-8")) > limit and block.count("\n") > 6:
            block = block.rsplit("\n", 3)[0] + "\n"
        text += "\n" + block
    try:      # when the main model of an AI task failed in the last 24 hours the brief says it (nothing is added otherwise)
        from github_actions_monitor.sentinels import ai_chain
        text += ai_chain.brief_lines(stamp)
        from github_actions_monitor.families.advisor import advisor_engine as advisor
        text += advisor.brief_lines(stamp)
    except Exception:   # noqa: BLE001 - a line that cannot be worked out never spoils the brief
        pass
    return redact(text)


class Hook:
    def __init__(self):
        self.sent = []

    def allowed(self, per_hour, now):
        self.sent = [t for t in self.sent if now - t < 3600]
        return len(self.sent) < per_hour

    def send(self, url, alert, now, opener=None):
        body = json.dumps(redact_data({k: alert.get(k) for k in FIELDS})).encode("utf-8")      # the same cleaner as every other output for an AI
        request = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        (opener or (lambda r: netguard.local_open(r, timeout=5, follow_redirects=False).read()))(request)
        self.sent.append(now)


HOOK = Hook()


def update(config, red_rows, now=None, texts=None, opener=None, runner=None, owner="", panels=None, sections="", extra_rows=None, status="", keep_panels=False):
    """Brings the feed up to date with the red workflows of this cycle. Returns {"opened": [...], "resolved": [...], "alerts": [...]}. Nothing is written when the feed is off.
    With a `runner` (read only calls to `gh`) and `ai_alerts.diagnose.enabled`, a new or changed red run also gets its diagnosis; without a runner the diagnosis already kept is reused."""
    cfg = settings(config)
    now = time.time() if now is None else now
    if not cfg["enabled"]:
        return {"opened": [], "resolved": [], "alerts": []}
    folder = folder_of(cfg)
    private_io.private_dir(folder)
    account = account_id()
    budget = cfg["diagnose"]["max_per_cycle"] if runner is not None and cfg["diagnose"]["enabled"] else 0
    if extra_rows:      # the signals of the monitor that are not a red workflow or a panel (the allowance, the connection, the health): an event when they appear, change or are solved
        red_rows = list(red_rows) + list(extra_rows)
    if panels:
        from github_actions_monitor.sentinels import sentinel_panels
        told = {r.get("repo") for r in red_rows if r.get("workflow") in ("security.code_scanning", "security.dependabot", "security.secret")}      # already said by the Security sentinel
        red_rows = list(red_rows) + [r for r in sentinel_panels.alert_rows(panels) if not (r["panel"] == "a3" and r["repo"] in told)]      # what the panels of the Sentinel tab ask for travels the same way as a red workflow
    fresh = {}      # the diagnoses read from GitHub: they are made BEFORE the state is locked (a log can take long) and written into the state under the lock
    if budget:
        known = _read(folder / STATE, {})
        for row in red_rows:
            ident = row_id(row)
            old = known.get(ident)
            diagnosis = old.get("diagnosis") if old and old.get("state") != "resolved" else None
            run = run_id_of(row.get("url"))
            again = bool(diagnosis) and bool(diagnosis.get("unavailable") or diagnosis.get("log_unavailable")) and diagnosis.get("tries", 1) < DIAGNOSE_TRIES      # the log was not there yet: asked a few times more
            if budget and run and (not diagnosis or diagnosis.get("run") != run or again):
                budget -= 1
                try:
                    found = diagnose(owner, row["repo"], row.get("url"), runner, cfg["diagnose"]["log_lines"], cfg["diagnose"]["max_bytes"])
                    found = _forensics(cfg["diagnose"], owner, row, runner, found, folder)
                    if found:
                        if again and diagnosis.get("run") == run:
                            found["tries"] = diagnosis.get("tries", 1) + 1
                        fresh[ident] = found
                except Exception as error:   # noqa: BLE001 - a diagnosis that fails never stops the feed
                    degraded.note("ai_alerts.diagnose", error)
    try:
        with locks.os_lock(folder / STATE, LOCK_WAIT):      # read -> change -> write of the state is ONE step for every thread and process that touches this folder (update, ack, status)
            result = _update_locked(cfg, folder, account, red_rows, now, texts, fresh, panels, sections, status, keep_panels)
    except TimeoutError as error:
        degraded.note("ai_alerts.lock", error)      # another process keeps the feed for too long: this refresh is skipped, nothing is lost (the next one brings it up to date)
        return {"opened": [], "resolved": [], "alerts": sorted(_read(folder / STATE, {}).values(), key=lambda a: (a["repo"], a["workflow"]))}
    if cfg["hook"]["enabled"]:      # the hook is a request to this computer: it goes out after the state is released
        for alert in result["opened"]:
            if alert["class"] == "real" and HOOK.allowed(cfg["hook"]["max_per_hour"], now):
                try:
                    HOOK.send(cfg["hook"]["url"], alert, now, opener)
                except Exception as error:   # noqa: BLE001 - a hook that is down never stops the monitor
                    degraded.note("ai_alerts.hook", error)
    return result


def _update_locked(cfg, folder, account, red_rows, now, texts, fresh, panels, sections, status, keep_panels=False):
    state = _read(folder / STATE, {})
    seen, opened, resolved = set(), [], []
    for row in red_rows:
        ident = row_id(row)
        old = state.get(ident)
        diagnosis = fresh.get(ident) or (old.get("diagnosis") if old and old.get("state") != "resolved" else None)
        text = ((texts or {}).get(ident, "") + "\n" + "\n".join((diagnosis or {}).get("lines") or [])).strip()
        alert = build_alert(row, cfg["transient_patterns"], text)
        alert["diagnosis"] = diagnosis
        alert["origin"] = None
        if old and old.get("state") != "resolved" and isinstance(old.get("ia"), dict) and old["ia"].get("run") == run_id_of(alert.get("url")):
            alert["ia"] = old["ia"]      # the answer of the AI belongs to one run: a new red run is analysed again
        seen.add(alert["id"])
        if old and old.get("state") != "resolved":
            alert["state"], alert["first_seen"] = old["state"], old.get("first_seen", int(now))
            alert["first_failed"] = old.get("first_failed", alert["first_seen"])
        else:
            alert["state"], alert["first_seen"] = "open", int(now)
            alert["first_failed"] = int(now)
            opened.append(alert)
        alert["last_failed"] = alert["last_checked"] = int(now)      # it is red in this reading: the age of the finding is first_failed .. last_failed, and last_checked says it was looked at
        state[alert["id"]] = alert
    for key, old in list(state.items()):
        if keep_panels and old.get("conclusion") == "panel":
            continue      # the panels or the signals were not read this time: not seeing an alert is not solving it
        if key not in seen and old.get("state") != "resolved" and (old.get("account_id") or "") == account:      # only the alerts of THIS account: an alert of another account is not in this snapshot and is not closed by its absence
            old["state"], old["resolved_at"], old["last_checked"] = "resolved", int(now), int(now)
            resolved.append(old)
    for item in state.values():
        if not cfg["cascade"]["enabled"]:
            item["origin"] = None
    if cfg["cascade"]["enabled"]:
        group_cascades(list(state.values()), cfg["cascade"]["map"])
    for alert in opened:      # the events carry the final form of the alert (diagnosis, origin)
        _event(folder, "opened", alert, now)
    for old in resolved:
        _event(folder, "resolved", old, now)
    cutoff = now - 14 * 86400
    state = {k: v for k, v in state.items() if v.get("state") != "resolved" or v.get("resolved_at", 0) > cutoff}
    state = redact_data(state)      # nothing is kept in the state file that the cleaner would not let out
    _write(folder / STATE, json.dumps(state, ensure_ascii=False, indent=1) + "\n")
    alerts = sorted(state.values(), key=lambda a: (a["repo"], a["workflow"]))
    _write(folder / BRIEF, brief(alerts, cfg["brief_max_bytes"], now, panels, sections, status, cfg["brief_skip_prefixes"], cfg["brief_only_prefixes"]))
    return {"opened": opened, "resolved": resolved, "alerts": alerts}


def monitor_status(config, status, now=None):
    """The brief says what the monitor is doing while a cycle runs, the connection is down or a cycle failed: the alerts it lists are the ones kept from the last complete cycle (none is opened
    or resolved here, because a partial cycle must not close an alert) and its `Updated` line is the time of this note. False when the feed is off or nothing could be written."""
    cfg = settings(config)
    if not cfg["enabled"]:
        return False
    now = time.time() if now is None else now
    folder = folder_of(cfg)
    try:
        private_io.private_dir(folder)
        with locks.os_lock(folder / STATE, LOCK_WAIT):
            state = _read(folder / STATE, {})
            alerts = sorted(state.values(), key=lambda a: (a["repo"], a["workflow"]))
            try:
                held = re.search(r"^data_epoch: (\d+)$", (folder / BRIEF).read_text(encoding="utf-8"), re.M)
            except OSError:
                held = None
            data_stamp = int(held.group(1)) if held else 0      # 0: nothing was ever read
            _write(folder / BRIEF, brief(alerts, cfg["brief_max_bytes"], now, None, "", status, cfg["brief_skip_prefixes"], cfg["brief_only_prefixes"], data_stamp=data_stamp))
    except (OSError, TimeoutError):
        return False
    return True


def ack(config, alert_id_, now=None):
    """Marks an open alert as acknowledged (local state only). True when it existed."""
    cfg = settings(config)
    folder = next((f for f in feeds(cfg) if str(alert_id_) in _read(f / STATE, {})), folder_of(cfg))
    try:
        with locks.os_lock(folder / STATE, LOCK_WAIT):      # the same lock as update(): an acknowledgement is never undone by a refresh that read the state before it
            state = _read(folder / STATE, {})
            item = state.get(str(alert_id_))
            if not item or item.get("state") != "open":
                return False
            item["state"] = "acknowledged"
            _write(folder / STATE, json.dumps(state, ensure_ascii=False, indent=1) + "\n")
            _event(folder, "acknowledged", item, time.time() if now is None else now)
            return True
    except (OSError, TimeoutError):
        return False


STATUS_OF = {"open": "failed", "acknowledged": "suppressed", "resolved": "passed"}      # the three states of a finding: failed (open), suppressed (acknowledged by a person, still counted) and passed (closed)


def alerts(config, since=0, states=None):
    """The alerts as a list of dicts with the closed list of fields (plus `first_seen`, the age of the finding: `first_failed`, `last_failed`, `last_checked`, and its `status`: failed, suppressed or passed), those changed after `since` (epoch seconds)."""
    cfg = settings(config)
    state = _states(cfg)
    return redact_data([{**{k: a.get(k) for k in FIELDS + EXTRA}, "first_seen": a.get("first_seen"), "first_failed": a.get("first_failed", a.get("first_seen")), "last_failed": a.get("last_failed"),
                                                                              "last_checked": a.get("last_checked"), "status": STATUS_OF.get(a.get("state"), "failed")} for a in sorted(state.values(), key=lambda a: (a["repo"], a["workflow"]))
                        if (states is None or a.get("state") in states) and max(a.get("first_seen", 0), a.get("resolved_at", 0)) >= since])      # a state file written by an older version is cleaned on the way out


def brief_for(config, prefixes):
    """The brief of some repositories only, made on request from the state of the feed: the alerts whose repository starts with one of `prefixes`, without the sections of the whole installation."""
    cfg = settings(config)
    state = _read(folder_of(cfg) / STATE, {})
    alerts_now = sorted(state.values(), key=lambda a: (a["repo"], a["workflow"]))
    return brief(alerts_now, cfg["brief_max_bytes"], brief_info(config)["updated"], skip=cfg["brief_skip_prefixes"], only=prefixes)


def read_brief(config):
    path = folder_of(settings(config)) / BRIEF
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return "# CI alerts\n\nNo cycle has finished yet.\n"


def feeds(cfg):
    """The folders a reader of the whole installation has to look at: the one of this process; with several accounts (and no account of its own) those of accounts/<id> when they are the newer ones."""
    folder = folder_of(cfg)
    if ACCOUNT["id"] or cfg["folder"].strip():
        return [folder]

    def stamp(where):
        try:
            return (where / STATE).stat().st_mtime
        except OSError:
            return 0.0
    try:
        accounts = [d for d in sorted((folder / "accounts").iterdir()) if stamp(d)]
    except OSError:
        accounts = []
    return accounts if accounts and max(map(stamp, accounts)) > stamp(folder) else [folder]


def _states(cfg):
    out = {}
    for folder in feeds(cfg):
        out.update(_read(folder / STATE, {}))      # the id of an alert carries its account: they never collide
    return out


def brief_info(config, now=None):
    """The brief with how old it is: {"brief", "updated" (epoch), "updated_local", "age_seconds"}. `updated` is None before the first cycle."""
    now = time.time() if now is None else now
    texts, stamps = [], []
    for folder in feeds(settings(config)):
        path = folder / BRIEF
        try:
            text = path.read_text(encoding="utf-8")
            match = re.search(r"^data_epoch: (\d+)$", text, re.M) or re.search(r"^updated_epoch: (\d+)$", text, re.M)
            stamps.append(int(match.group(1)) if match else int(path.stat().st_mtime))
            texts.append(text)
        except OSError:
            continue
    if not texts:
        return {"brief": read_brief(config), "updated": None, "updated_local": None, "age_seconds": None}
    text, stamp = "\n".join(texts), min(stamps)      # the oldest data of the accounts
    return {"brief": text, "updated": stamp, "updated_local": tzdisplay.stamp(stamp), "age_seconds": max(0, int(now - stamp))}


# -- the heartbeat: who read the feed last, and how
_BEAT = {}


def touch(config, via, client="", now=None):
    """Notes that something read the feed (`via`: stream, mcp, hook, endpoint). A file in the feed folder, so that another process (the MCP server, the gate script) can say it too.
    Not more than once every 5 seconds per way. Returns True when written."""
    cfg = settings(config)
    if not cfg["enabled"] or not cfg["heartbeat"]["enabled"] or via not in VIA:
        return False
    now = time.time() if now is None else now
    if now - _BEAT.get(via, 0) < 5:
        return False
    _BEAT[via] = now
    folder = folder_of(cfg)
    try:
        private_io.private_dir(folder)
        data = _read(folder / HEARTBEAT, {})
        reads = data.get("reads") if isinstance(data.get("reads"), dict) else {}
        reads[via] = {"at": int(now), "client": redact(client, 40)}
        _write(folder / HEARTBEAT, json.dumps({"reads": reads}, ensure_ascii=True) + "\n")
        return True
    except OSError:
        return False


def presence(config, now=None):
    """Is an AI connected? {"enabled", "connected" (a read within `window_minutes`, or a stream open), "last_at", "age_seconds", "via", "client", "streams"}."""
    cfg = settings(config)
    now = time.time() if now is None else now
    out = {"enabled": cfg["enabled"] and cfg["heartbeat"]["enabled"], "connected": False, "last_at": None, "age_seconds": None, "via": None, "client": "", "streams": STREAMS[0]}
    if not out["enabled"]:
        return out
    reads = _read(folder_of(cfg) / HEARTBEAT, {}).get("reads")
    best = None
    for via, item in (reads.items() if isinstance(reads, dict) else []):
        if via in VIA and isinstance(item, dict) and isinstance(item.get("at"), int) and (best is None or item["at"] > best[1]["at"]):
            best = (via, item)
    if best:
        age = max(0, int(now - best[1]["at"]))
        out.update({"last_at": best[1]["at"], "age_seconds": age, "via": best[0], "client": str(best[1].get("client") or "")[:40]})
        out["connected"] = age <= cfg["heartbeat"]["window_minutes"] * 60
    out["connected"] = out["connected"] or STREAMS[0] > 0
    return out


# -- the stream: server-sent events, read only
STREAMS = [0]
STREAM_LOCK = threading.Lock()


def stream_acquire(config):
    """True when one more stream may start (`ai_alerts.stream.max_clients`); call stream_release() when it ends."""
    cfg = settings(config)
    with STREAM_LOCK:
        if STREAMS[0] >= cfg["stream"]["max_clients"]:
            return False
        STREAMS[0] += 1
        return True


def stream_release():
    with STREAM_LOCK:
        STREAMS[0] = max(0, STREAMS[0] - 1)


def public_event(event):
    """One line of the feed as the stream sends it: the closed list of fields, cleaned once more."""
    keep = {k: event.get(k) for k in ("at", "event") + FIELDS + EXTRA if k in event}
    return redact_data(keep)


def _safe_public(event):
    try:
        return public_event(event)
    except (ValueError, TypeError):
        return None


def _frame(name, data, ident=None):
    return (f"id: {ident}\n" if ident is not None else "") + f"event: {name}\ndata: {json.dumps(data, ensure_ascii=True)}\n\n"


def hello(config, now=None):
    """What a new listener is told when it connects: how many real alerts are open, the first of them and the age of the brief."""
    open_alerts = [a for a in alerts(config, states=("open",)) if a["class"] == "real"]
    info = brief_info(config, now)
    return {"open_real": len(open_alerts), "updated": info["updated"], "age_seconds": info["age_seconds"], "alerts": [e for e in (_safe_public(a) for a in open_alerts[:10]) if e is not None]}


def stream_frames(config, stop=lambda: False, sleep=time.sleep, clock=time.time, offset=None, only_real=False, keepalive=15, poll=1.0):
    """The frames of the stream: `hello` at once, then one `alert` frame per new line of ai_alerts.jsonl (its `id` is the byte offset, to resume with Last-Event-ID), a comment every `keepalive`
    seconds, and `bye` when `ai_alerts.stream.max_seconds` is over or `stop()` says so. Nothing is written anywhere except the heartbeat."""
    cfg = settings(config)
    path = folder_of(cfg) / FEED
    started = clock()
    touch(config, "stream", now=started)
    try:      # where to start is fixed BEFORE the first frame leaves, so nothing written meanwhile is lost
        size = path.stat().st_size
        position = size if offset is None else max(0, min(int(offset), size))
    except (OSError, ValueError):
        position = 0
    yield _frame("hello", hello(config, started))
    last_beat = started
    while not stop() and clock() - started < cfg["stream"]["max_seconds"]:
        try:
            size = path.stat().st_size
            if size < position:
                position = 0
            if size > position:
                with open(path, "rb") as handle:
                    handle.seek(position)
                    chunk = handle.read(size - position)
                for raw in chunk[:chunk.rfind(b"\n") + 1].split(b"\n")[:-1]:
                    position += len(raw) + 1
                    try:
                        event = json.loads(raw.decode("utf-8", "replace"))
                    except ValueError:
                        continue
                    if isinstance(event, dict) and (not only_real or event.get("class") in ("real", None)):
                        try:
                            frame = _frame("alert", public_event(event), position)
                        except (ValueError, TypeError):      # one broken line of the feed never silences the stream: it is skipped
                            continue
                        yield frame
                last_beat = clock()
        except OSError:
            pass
        if clock() - last_beat >= keepalive:
            last_beat = clock()
            touch(config, "stream", now=last_beat)
            yield ": keepalive\n\n"
        sleep(poll)
    yield _frame("bye", {"reason": "stopped" if stop() else "time"})


def hint(row, patterns=None):
    """The optional `ai_hint` of a red workflow in ci_red.json: {"class", "cause", "action"}."""
    alert = build_alert(row, patterns if patterns is not None else TRANSIENT_DEFAULT)
    return {"class": alert["class"], "cause": alert["cause"], "action": alert["action"]}
