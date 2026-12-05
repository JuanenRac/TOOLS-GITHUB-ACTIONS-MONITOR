# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""`--doctor`: checks what the monitor needs and says, for each failure, the exact command that fixes it (in the language of the interface). Read-only: it changes nothing and prints no secret.

Checks: python, gh (installed), login (session), quota (allowance left), access (why a read of an organization would come back empty: SSO not authorised, a missing scope, private repositories the login
cannot see), estimate (the reads an hour the account will cost against the allowance), network, folder (write permission), port (which ports are free and which are busy), docker (optional), rich and textual (optional),
targets (your own targets.json or only the neutral example), token (the one-use token of the page) and exposure (only this computer, or the network mode).
`--doctor --json` prints the same checks as one JSON document (no secret, no path of a person) for scripts.
Every check is {"id", "status": ok | warn | fail, "detail", "fix"}; `run()` takes the way of running a command as an argument so the tests need no `gh`.

The complete edition adds the checks of the operation (ORDER_OPS: volumes, supervisor, limits, capacity, sqlite_hot, backup_age, disk, metrics; `ops/checks.py`, read only). The lite edition never runs them.
Exit codes (stable, for cron): 0 all right; 1 at least one check failed; 3 only warnings and `--strict` (or `ops.doctor.strict_exit`); 4 the doctor itself could not run. Without --strict a warning is still 0.
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

from github_actions_monitor.util import paths
from github_actions_monitor.util.paths import ROOT as HERE   # the product folder
ORDER = ("python", "gh", "login", "quota", "access", "estimate", "network", "folder", "port", "running", "docker", "rich", "textual", "targets", "token", "exposure", "risks", "conflicts", "config_values", "backend", "degraded", "credential", "timezone", "github_app", "layout", "storage", "retention", "compare_window", "etag")
FIX = {"plugins": "python bin/monitor_cli.py plugin audit", "access": "gh auth refresh -h github.com -s repo,read:org   |   https://github.com/settings/tokens (Configure SSO)", "estimate": "", "python": "https://www.python.org/downloads/", "gh": "winget install --id GitHub.cli   |   brew install gh   |   sudo apt install gh", "login": "gh auth login",
       "quota": "gh api rate_limit", "network": "gh api rate_limit", "folder": "", "port": "python bin/actions_monitor.py --port 8800", "running": "", "docker": "", "rich": "pip install rich",
       "textual": "pip install textual", "targets": "python bin/actions_monitor.py --init-catalog", "token": "", "exposure": "", "risks": "", "conflicts": "", "config_values": "", "backend": "", "degraded": "", "credential": "", "timezone": "", "github_app": "", "layout": "python -m github_actions_monitor.util.rootmigrate --apply", "storage": "python tools/migrate_storage.py --from file --to sqlite", "retention": "", "compare_window": "", "etag": "",
       "volumes": "", "supervisor": "python bin/monitor_cli.py health --deep", "limits": "", "capacity": "python bin/monitor_cli.py doctor --json", "sqlite_hot": "python tools/backup_storage.py backup FILE.zip --backend sqlite", "backup_age": "python bin/monitor_cli.py backup create", "disk": "", "metrics": "", "latency": "python bin/monitor_cli.py doctor --latency"}
ORDER_OPS = ("volumes", "supervisor", "limits", "capacity", "sqlite_hot", "backup_age", "disk", "metrics", "plugins")
EXIT_OK, EXIT_FAIL, EXIT_WARN, EXIT_DOCTOR_ERROR = 0, 1, 3, 4


def exposure_detail(config, listen):
    """What the monitor says about being reachable from the network: the address, whether the traffic is encrypted (a certificate of its own or a proxy that declares it) and whether people have to sign in
    (the team mode); and the reminder that a page without a login that anyone can reach may be marked as phishing by the browsers, so it must not be indexed or published (`listen.noindex` keeps it out of the search engines)."""
    tls = bool(listen.get("tls_cert_file")) or bool(listen.get("secure_cookie")) or bool(listen.get("proxy_public_host"))
    team = isinstance(config.get("auth"), dict) and config["auth"].get("enabled") is True
    parts = ["network " + str(listen.get("host", "")), "tls" if tls else "no tls", "team login" if team else "token only"]
    if listen.get("noindex") is False:
        parts.append("indexable")
    elif not team:
        parts.append("do not publish: a page open to anyone may be flagged as phishing")
    from github_actions_monitor.security import exposure
    parts.append(exposure.summary({"listen": listen}))      # `verdict: OK`, or `verdict: RISK (codes)` (the token is only measured: security/exposure.py)
    return " · ".join(parts)


def default_runner(args, timeout=20):
    try:
        from github_actions_monitor.security import secretstore
        done = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout, **(secretstore.gh_kwargs() if args and args[0] == "gh" else {}))
        return done.returncode, done.stdout, done.stderr
    except (OSError, subprocess.TimeoutExpired) as error:
        return 127, "", str(error)


def _module(name):
    try:
        import importlib.util
        return importlib.util.find_spec(name) is not None
    except (ImportError, ValueError):
        return False


def _port_free(port):
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


def _read_health(port):
    """The /api/health document of a monitor on this computer (None when nothing answers like one). Loopback only, no proxy, a short wait."""
    import urllib.request
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open("http://127.0.0.1:%d/api/health" % int(port), timeout=1.5) as answer:
            document = json.loads(answer.read(65536).decode("utf-8"))
        return document if isinstance(document, dict) else None
    except Exception:   # noqa: BLE001 - a check never stops the doctor
        return None


def running_code(busy, reader=None):
    """("ok" | "warn", detail): when a monitor is running on one of the busy ports, is it running the code that is on the disk? After an update a process keeps the old code until it is restarted
    (`code_stale` of /api/health). Nothing running, or a program that is not a monitor, is "ok": the check of the ports already says what is busy."""
    from github_actions_monitor.app import codestale
    for port in busy:
        document = (reader or _read_health)(port)
        if document and "version" in document:
            if document.get("code_stale") is True:
                return "warn", "running %s, disk %s" % (document.get("version"), codestale.disk_version() or "?")
            return "ok", "running %s" % document.get("version")
    return "ok", "not running"


def _writable(folder):
    try:
        with tempfile.TemporaryFile(dir=str(folder)):
            return True
    except OSError:
        return False


def _part_checks(config, out, order, fixes):
    """The checks the parts of the monitor declare (families/). One that cannot run answers warn: the doctor always answers."""
    from github_actions_monitor import families
    for check in families.checks():
        try:
            out[check.id] = check.run(config)
        except Exception as error:   # noqa: BLE001
            out[check.id] = ("warn", f"could not run ({type(error).__name__})")
        order, fixes[check.id] = order + (check.id,), check.fix
    return order, fixes


def run(runner=default_runner, folder=HERE, ports=None, python=None, config=None, edition=None, reader=None, etag_reader=None):
    """The list of checks, in ORDER (and, for edition="complete", ORDER_OPS after them). `config` is the content of the configuration file ({} when there is none)."""
    config = config if isinstance(config, dict) else {}
    version = python or sys.version_info[:3]
    out = {}
    out["python"] = ("ok" if tuple(version) >= (3, 11) else "fail", "%d.%d.%d" % tuple(version[:3]))
    have_gh = shutil.which("gh") is not None
    out["gh"] = ("ok" if have_gh else "fail", "")
    if have_gh:
        code, stdout, stderr = runner(["gh", "auth", "status"])
        out["login"] = ("ok" if code == 0 else "fail", "")
        code, stdout, stderr = runner(["gh", "api", "rate_limit"])
        if code == 0:
            try:
                core = json.loads(stdout)["resources"]["core"]
                out["quota"] = ("ok" if core["remaining"] > 200 else "warn", "%d/%d" % (core["remaining"], core["limit"]))      # the allowance left, as the page shows it
            except (ValueError, KeyError, TypeError):
                out["quota"] = ("warn", "")
            out["network"] = ("ok", "")
            from github_actions_monitor.integrations import access_diag
            found = access_diag.probe(runner, config.get("github_owner") if isinstance(config.get("github_owner"), str) else "")
            out["access"] = access_diag.result(found)
            out["estimate"] = access_diag.estimate_result(found, config)
        else:
            out["quota"] = ("warn", "")
            out["network"] = ("fail", (stderr or "").strip()[:120])
            out["access"] = out["estimate"] = ("warn", "network")
    else:
        for name in ("login", "quota", "access", "estimate", "network"):
            out[name] = ("warn", "gh")
    out["folder"] = ("ok" if _writable(folder) else "fail", str(folder))
    if ports is None:      # the ports of the two editions as the configuration files set them
        from github_actions_monitor.util import ports as port_rules
        ports = tuple(port_rules.both().values())
    free = [p for p in ports if _port_free(p)]
    busy = [p for p in ports if p not in free]
    out["port"] = ("ok" if free else "warn", ("free " + ", ".join(str(p) for p in free) if free else "") + (" · " if free and busy else "") + ("busy " + ", ".join(str(p) for p in busy) if busy else ""))
    out["running"] = running_code(busy, reader=reader)
    out["docker"] = ("ok" if shutil.which("docker") else "warn", "")
    out["rich"] = ("ok" if _module("rich") else "warn", "")
    out["textual"] = ("ok" if _module("textual") else "warn", "")
    own = [n for n in ("targets.json", "ecosystems.json", "profiles.json") if paths.place(n, folder).is_file()]
    out["targets"] = ("ok" if paths.place("targets.json", folder).is_file() else "warn", ", ".join(own) if own else "example only")
    guard = config.get("session_guard", True) is True
    out["token"] = ("ok" if guard else "warn", "one-use, 10 min" if guard else "off")
    listen = config.get("listen") if isinstance(config.get("listen"), dict) else {}
    network = listen.get("network") is True
    out["exposure"] = ("warn" if network else "ok", exposure_detail(config, listen) if network else "127.0.0.1")
    out["risks"] = risks(config)
    out["conflicts"] = conflicts(config)
    out["config_values"] = config_values(config)
    out["backend"] = token_backend(config)
    from github_actions_monitor.app import degraded, selfwatch
    swallowed, origins = degraded.read(paths.folder("data", folder))
    loud = bool(swallowed and selfwatch.settings(config)["swallowed_warns"])      # off by default: failures swallowed on purpose are information
    out["degraded"] = ("warn" if loud else "ok", (("" if loud else "information, swallowed on purpose - ") + f"{swallowed}: " + ", ".join(f"{k} {v}" for k, v in sorted(origins.items(), key=lambda kv: -kv[1])[:5])) if swallowed else "0")
    out["credential"] = shared_credential(folder)
    out["timezone"] = time_zone(config)
    out["github_app"] = github_app_check(config)
    out["layout"] = layout_check(folder)
    out["storage"] = storage_check(config, folder, "off" if edition == "complete" else "integrity")
    out["retention"] = retention_check(config, folder)
    out["compare_window"] = compare_window_check(config)
    out["etag"] = etag_check(config, busy, reader=etag_reader)
    order = ORDER
    if edition == "complete":
        from github_actions_monitor.ops import checks as ops_checks
        out.update(ops_checks.run_all(config, folder))
        order = ORDER + ORDER_OPS
    fixes = dict(FIX)
    if edition == "complete":
        order, fixes = _part_checks(config, out, order, fixes)
    return [{"id": name, "status": out[name][0], "detail": out[name][1], "fix": fixes[name] if out[name][0] != "ok" else ""} for name in order]


LATENCY_WARN_SECONDS = 120      # a push that GitHub tells in its events more than this long after the run began makes `--latency` warn
LATENCY_REPOS = 3


def _epoch(text):
    """Seconds since the epoch of a time of GitHub ("2026-01-05T12:00:00Z"), or None."""
    import calendar
    import time
    try:
        return calendar.timegm(time.strptime(str(text), "%Y-%m-%dT%H:%M:%SZ"))
    except (ValueError, OverflowError):
        return None


def _gh_json(runner, endpoint):
    """(parsed answer or None, why not): one read-only `gh api` with the way of running given by the caller."""
    code, out, err = runner(["gh", "api", endpoint])
    if code != 0:
        return None, ((err or out or "gh failed").strip().splitlines() or ["gh failed"])[0][:120]
    try:
        return json.loads(out), ""
    except ValueError:
        return None, "not json"


def latency_check(runner=default_runner, config=None, clock=None):
    """`doctor --latency`: how late the free change detector (the events of the account) learns what the runs already show. Read only: it writes nothing on GitHub and creates no test issue or run. For the
    newest pushes in the events of the account it compares the time of the event with the time the run of that very commit began; the difference is how long a change waits in the events before the
    monitor could know it (the interval of `events_feed` comes on top). A read that fails is "not evaluable" with its cause, never a defect: the status is warn, not fail. Returns the check
    {"id", "status", "detail", "fix", "data"}."""
    import statistics
    import time
    config = config if isinstance(config, dict) else {}
    clock = clock or time.monotonic
    check = {"id": "latency", "status": "ok", "detail": "", "fix": "", "data": {"evaluable": False}}
    owner = config.get("github_owner") if isinstance(config.get("github_owner"), str) else ""
    if not owner:
        code, out, _err = runner(["gh", "api", "user", "--jq", ".login"])
        owner = out.strip() if code == 0 else ""
    if not owner or not all(c.isalnum() or c == "-" for c in owner):
        return {**check, "status": "warn", "detail": "not evaluable: owner unknown", "fix": "gh auth login"}
    started = clock()
    events, why = _gh_json(runner, "orgs/%s/events?per_page=30" % owner)
    kind = "orgs"
    if events is None:
        events, why = _gh_json(runner, "users/%s/events?per_page=30" % owner)
        kind = "users"
    round_trip = int((clock() - started) * 1000)
    if not isinstance(events, list):
        return {**check, "status": "warn", "detail": "not evaluable: " + (why or "no events"), "fix": FIX["network"]}
    pushes, seen = [], set()
    for event in events:
        if not isinstance(event, dict) or event.get("type") != "PushEvent":
            continue
        name = ((event.get("repo") or {}).get("name") or "") if isinstance(event.get("repo"), dict) else ""
        sha = ((event.get("payload") or {}).get("head") or "") if isinstance(event.get("payload"), dict) else ""
        at = _epoch(event.get("created_at"))
        if "/" not in name or not sha or at is None or name in seen:
            continue
        seen.add(name)
        pushes.append((name, sha, at))
        if len(pushes) >= LATENCY_REPOS:
            break
    lags, unknown = [], 0
    for name, sha, at in pushes:
        runs, _why = _gh_json(runner, "repos/%s/actions/runs?per_page=10&event=push" % name)
        began = None
        for run in (runs.get("workflow_runs") if isinstance(runs, dict) else None) or []:
            if isinstance(run, dict) and run.get("head_sha") == sha and _epoch(run.get("created_at")) is not None:
                began = _epoch(run.get("created_at"))
                break
        if began is None:
            unknown += 1
        else:
            lags.append(max(0, at - began))
    data = {"evaluable": True, "endpoint": kind, "round_trip_ms": round_trip, "pushes": len(pushes), "measured": len(lags), "unmatched": unknown}
    if not lags:
        check["detail"] = "events %d ms · nothing to measure (no recent push with a run)" % round_trip
        check["data"] = data
        return check
    data.update({"lag_median_s": int(statistics.median(lags)), "lag_max_s": max(lags)})
    interval = (config.get("events_feed") or {}).get("interval_seconds") if isinstance(config.get("events_feed"), dict) else None
    data["detect_worst_s"] = data["lag_max_s"] + (interval if isinstance(interval, int) and not isinstance(interval, bool) and 30 <= interval <= 3600 else 60)
    check["detail"] = "events %d ms · %d pushes · lag median %d s, max %d s" % (round_trip, len(lags), data["lag_median_s"], data["lag_max_s"])
    check["data"] = data
    if data["lag_max_s"] > LATENCY_WARN_SECONDS:
        check["status"], check["fix"] = "warn", FIX["latency"]
    return check


def time_zone(config):
    """("ok" | "warn", the setting): the zone of the times for people. A name that neither the system nor the built-in table knows would be shown in UTC (the settings page refuses it, a hand-edited file
    or MONITOR_TIMEZONE can still carry it)."""
    from github_actions_monitor.util import tzdisplay
    display = config.get("display") if isinstance(config.get("display"), dict) else {}
    setting = os.environ.get("MONITOR_TIMEZONE", "").strip() or (display.get("timezone") if isinstance(display.get("timezone"), str) else "") or "local"
    return ("ok" if tzdisplay.valid_setting(setting) else "warn"), setting[:64]


def layout_check(folder=HERE):
    """("ok" | "warn", detail): files of the old flat layout (versions up to 1.7.9) or data of 1.8.1 and older (state, logs, AI files) still lying next to the launchers. The monitor starts by moving
    the second kind by itself (rootmigrate); tools/migrate_layout.py moves the first away."""
    from github_actions_monitor.util import layout, rootmigrate
    left = [p.as_posix() for p in layout.stale(folder)] + [source.name for source, _destination in rootmigrate.plan(folder)]
    if not left:
        return "ok", "src/ assets/ config/ data/ logs/ ai/"
    return "warn", f"{len(left)}: " + ", ".join(left[:5])


def _account_configs(config, folder):
    """[(account id or '', its configuration)] the storage and the retention checks look at: every enabled account of an accounts/ layout, else the one configuration."""
    from github_actions_monitor.accounts import accounts
    try:
        ids = accounts.enabled_accounts(folder) if accounts.layout(folder) == "accounts" else []
    except Exception:       # noqa: BLE001 - the doctor must always answer
        ids = []
    out = []
    for account_id in ids:
        try:
            cfg = json.loads(accounts.config_path(account_id, folder).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cfg = {}
        out.append((account_id, cfg if isinstance(cfg, dict) else {}))
    return out or [("", config)]


def storage_check(config, folder=HERE, check="integrity"):
    """("ok" | "warn", detail): the backend of the state. Files = ok. SQLite = the database exists, passes SQLite's integrity check and has a schema this version understands (read only: nothing is
    created or migrated here). `check` is how thorough the look at the database is ("integrity", the default, or "off" when the complete edition does it apart, with a time limit, in the `sqlite_hot` check)."""
    from github_actions_monitor.accounts import accounts
    from github_actions_monitor.storage import factory
    problems, backends = [], set()
    for account_id, cfg in _account_configs(config, folder):
        settings = factory.settings(cfg.get("storage"))
        backends.add(settings["backend"])
        if settings["backend"] != "sqlite":
            continue
        from github_actions_monitor.storage import sqlite_storage
        path = Path(settings["path"]) if settings["path"] else (accounts.account_dir(account_id, folder) / factory.DB_NAME if account_id else paths.place(factory.DB_NAME, folder))
        info = sqlite_storage.inspect(path, mode=check)
        label = account_id or "default"
        if not info["exists"]:
            problems.append(f"{label}: no database yet")
        problems += [f"{label}: {p}" for p in info["problems"]]
    detail = "+".join(sorted(backends)) or "file"
    return ("warn", detail + " - " + "; ".join(problems[:3])) if problems else ("ok", detail)


def _folder_bytes(path):
    total = 0
    try:
        for item in Path(path).rglob("*"):
            if item.is_file():
                total += item.stat().st_size
    except OSError:
        pass
    return total


def retention_check(config, folder=HERE, env=None):
    """("ok" | "warn", detail): the size of the events of every account against `retention.warn_events_mb`, and, for a monitor that runs as a service, whether a `retention` block exists at all
    (without one the defaults apply, which is fine, but a service that is left alone for months should say what it keeps). Read only."""
    from github_actions_monitor.accounts import accounts
    from github_actions_monitor.storage import factory, retention
    service = retention.service_mode(config, env)
    notes, biggest = [], 0
    for account_id, cfg in _account_configs(config, folder):
        cfg_r = retention.settings(cfg)
        sqlite = factory.settings(cfg.get("storage"))["backend"] == "sqlite"
        base = accounts.account_dir(account_id, folder) if account_id else paths.folder("data", folder)
        if sqlite:
            size = (base / "storage.sqlite3").stat().st_size if (base / "storage.sqlite3").is_file() else 0
        else:
            size = (_folder_bytes(base / "events") if account_id else sum(p.stat().st_size for p in base.glob("events_monitor.jsonl") if p.is_file()))
        biggest = max(biggest, size)
        label = account_id or "default"
        if size > cfg_r["warn_events_mb"] * 1024 * 1024:
            notes.append(f"{label}: {size // (1024 * 1024)} MB > {cfg_r['warn_events_mb']} MB")
        if cfg_r["enabled"] is False and service:
            notes.append(f"{label}: off")
        elif service and not retention.configured(cfg):
            notes.append(f"{label}: not configured")
    detail = f"{biggest // 1024} KB" if biggest < 1024 * 1024 else f"{biggest // (1024 * 1024)} MB"
    return ("warn", detail + " - " + "; ".join(notes[:3])) if notes else ("ok", detail)


def compare_window_check(config):
    """("ok" | "warn", detail): can the comparison of two periods (`compare.enabled`) work with the window it is set to? The baseline `previous` is the window of the same length right before, so it
    reaches back two windows; the monitor must have watched that long (`compare.min_days_of_history` is the floor it asks for) and keeps the events that long (the retention is raised to it by itself).
    Off when the comparison is off. A window the monitor cannot look back far enough for does not fail: the answer of the comparison says `baseline_unavailable` with the reason, and this check says it first."""
    from github_actions_monitor.compare import config as compare_config
    try:
        cfg = compare_config.settings(config)
    except Exception:       # noqa: BLE001 - a check never stops the doctor
        return "warn", "?"
    if not cfg["enabled"]:
        return "ok", "off"
    window = cfg["default_window_days"]
    need = 2 * window
    detail = "%d d + %d d = %d d of history" % (window, window, need)
    notes = []
    if need > cfg["min_days_of_history"]:
        notes.append("compare.min_days_of_history is %d: before %d d of watching the baseline of the last %d d says baseline_unavailable" % (cfg["min_days_of_history"], need, window))
    from github_actions_monitor.storage import retention
    asked = retention.settings(config)
    if asked["enabled"] and asked["events_days"] < need + 1:
        notes.append("retention.events_days is %d and is raised to %d for it" % (asked["events_days"], need + 1))
    return ("warn", detail + " - " + "; ".join(notes)) if notes else ("ok", detail)


ETAG_MIN_CALLS = 50          # fewer conditional reads than this say nothing yet


def _read_quota(port):
    """The /api/quota document of a monitor on this computer (None when nothing answers like one). Loopback only, no proxy, a short wait."""
    import urllib.request
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open("http://127.0.0.1:%d/api/quota" % int(port), timeout=2.0) as answer:
            document = json.loads(answer.read(262144).decode("utf-8"))
        return document if isinstance(document, dict) else None
    except Exception:   # noqa: BLE001 - a check never stops the doctor
        return None


def etag_check(config, busy, reader=None):
    """("ok" | "warn", detail): how the conditional reads (ETag, `network.etag`) are doing in the monitor that runs here: the share of reads GitHub answered with 304 (no quota spent), and whether
    answers come back without an ETag (something between this computer and GitHub strips it, and then nothing is spared). "off" when `network.etag` or `cache.etag.enabled` is off; "not running" when
    no monitor answers; "few reads yet" below ETAG_MIN_CALLS. Read only, from /api/quota of this computer."""
    network = config.get("network") if isinstance(config.get("network"), dict) else {}
    cache = config.get("cache") if isinstance(config.get("cache"), dict) else {}
    cache_etag = cache.get("etag") if isinstance(cache.get("etag"), dict) else {}
    if network.get("etag") is False or cache_etag.get("enabled") is False:
        return "ok", "off"
    for port in busy:
        document = (reader or _read_quota)(port)
        ways = ((document or {}).get("savings") or {}).get("ways") if isinstance((document or {}).get("savings"), dict) else None
        way = next((w for w in (ways or []) if isinstance(w, dict) and w.get("id") == "etag"), None)
        if way is None:
            continue
        calls, saved, missing = way.get("calls"), way.get("saved", way.get("spared")), way.get("no_etag") or 0
        if not isinstance(calls, int) or isinstance(calls, bool):
            return "ok", "running, no figures yet"
        if calls < ETAG_MIN_CALLS:
            return "ok", "%d reads, few reads yet" % calls
        share = way.get("hit_pct")
        detail = "%s %% of %d reads were 304 (%d spared)" % (share if share is not None else "?", calls, saved if isinstance(saved, int) else 0)
        cycles = [c for c in (way.get("recent_cycles") or []) if isinstance(c, dict) and c.get("calls")]
        if cycles:      # I-155: the last cycle with reads, as the log of the cycle writes it (etag=spared/reads)
            detail += "; last cycle %s/%s" % (cycles[-1].get("saved", 0), cycles[-1].get("calls"))
        if missing and missing * 5 > calls:
            return "warn", detail + ", %d answers without ETag" % missing
        return "ok", detail
    return "ok", "not running"


def github_app_check(config):
    """("ok" | "warn", detail): off = ok; on = the key (read and signed with by the monitor itself; openssl is only the fallback), its permissions and the last reason the App was not used. Never the key,
    never a token."""
    from github_actions_monitor.integrations import github_app
    cfg = github_app.settings(config)
    if not cfg["enabled"]:
        return "ok", "off"
    problems = []
    program = github_app.find_openssl()
    if not cfg["app_id"]:
        problems.append("app_id missing")
    if not cfg["key_path"]:
        problems.append("key_path missing")
    else:
        warning = github_app.key_warning(cfg["key_path"])
        if warning:
            problems.append(warning)
        else:
            from github_actions_monitor.integrations import rsa_sign
            try:
                rsa_sign.load(cfg["key_path"])
            except rsa_sign.KeyError_ as error:      # the monitor cannot sign with it: openssl may still, if there is one
                problems.append(f"key unreadable: {error}" + ("" if program else " (and no openssl to try)"))
    shown = github_app.notice(config)
    if shown["state"] == "fallback" and shown["reason"] and not problems:
        problems.append(f"the App is not used, the token of the user is ({shown['code']}): {shown['reason']}")      # the allowance of the user is smaller than the one of the App
    where = f"on (openssl: {program})" if program and not shutil.which("openssl") else "on"      # found outside the PATH (Git for Windows): said, so that nobody wonders which one signs
    return ("warn", "; ".join(problems)) if problems else ("ok", where)


def fingerprint(secret):
    """A short digest that tells two equal credentials apart from two different ones without showing either: the first 8 hexadecimal digits of the SHA-256. Never the credential itself."""
    import hashlib
    return hashlib.sha256(str(secret).encode("utf-8")).hexdigest()[:8]


def shared_credential(folder=HERE, env=None, loader=None):
    """("ok" | "warn", detail): whether two or more accounts of the supervisor would read GitHub with the SAME personal access token. The credential of an account is the token kept by the
    monitor when the configuration of that account turns `github_token.enabled` on (the store is one per user, so every such account gets the same one), else the token of the environment
    (GH_TOKEN, GITHUB_TOKEN) that every account process inherits, else nothing (the login of `gh`, which is not compared). Only a fingerprint is compared and shown, never a token."""
    from github_actions_monitor.accounts import accounts
    env = os.environ if env is None else env
    try:
        ids = accounts.enabled_accounts(folder)
    except Exception:       # noqa: BLE001 - the doctor must always answer
        ids = []
    if len(ids) < 2:
        return "ok", "single account" if not ids else "1"
    inherited = next((env.get(name) for name in ("GH_TOKEN", "GITHUB_TOKEN") if (env.get(name) or "").strip()), "")
    kept = None
    groups = {}
    for account_id in ids:
        try:
            cfg = json.loads(accounts.config_path(account_id, folder).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cfg = {}
        settings = cfg.get("github_token") if isinstance(cfg, dict) and isinstance(cfg.get("github_token"), dict) else {}
        secret = ""
        if settings.get("enabled") is True:
            if kept is None:
                try:
                    from github_actions_monitor.security import secretstore
                    kept = (loader or secretstore.Store(settings.get("store") if settings.get("store") in ("auto", "system", "file") else "auto").load)() or ""
                except Exception:       # noqa: BLE001
                    kept = ""
            secret = kept
        try:      # a login put in place for this account alone (security/credential.py) is the one it uses before any other
            from github_actions_monitor.security import credential
            own = credential.read_file(credential.path_in(accounts.account_dir(account_id, folder)))
        except Exception:       # noqa: BLE001
            own = ""
        secret = own or secret or inherited
        if secret:
            groups.setdefault(fingerprint(secret), []).append(account_id)
    shared = {fp: names for fp, names in groups.items() if len(names) > 1}
    if not shared:
        return "ok", "%d accounts" % len(ids)
    return "warn", "; ".join("%s: %s" % (fp, ", ".join(names[:6])) for fp, names in sorted(shared.items()))


def risks(config):
    """("ok" | "warn", codes): the dangerous combinations of options. network_all = listening on every interface (prefer one private address); execute_network = the AI may run
    actions while the monitor is reachable from the network; token_file = the own GitHub token kept in a plain 600 file (the weakest store); act_network = local runs of act while
    the monitor is reachable from the network."""
    listen = config.get("listen") if isinstance(config.get("listen"), dict) else {}
    network = listen.get("network") is True
    found = []
    if network and listen.get("host") == "0.0.0.0":
        found.append("network_all")
    ai_actions = (config.get("ai") or {}).get("actions") if isinstance(config.get("ai"), dict) else None
    if network and isinstance(ai_actions, dict) and ai_actions.get("enabled") is True and ai_actions.get("execute") is True:
        found.append("execute_network")
    token = config.get("github_token") if isinstance(config.get("github_token"), dict) else {}
    if token.get("enabled") is True and token.get("store") == "file":
        found.append("token_file")
    if network and isinstance(config.get("act"), dict) and config["act"].get("enabled") is True:
        found.append("act_network")
    return ("warn" if found else "ok", ", ".join(found))


def conflicts(config):
    """("ok" | "warn", ids): settings that are valid one by one and cannot work together (configcheck.conflicts); the detail names each one and the settings that disagree."""
    from github_actions_monitor.app import configcheck
    try:
        found = configcheck.conflicts(config)
    except Exception:   # noqa: BLE001 - a check never stops the doctor
        return "warn", "?"
    return ("warn" if found else "ok"), "; ".join("%s (%s)" % (item["id"], ", ".join(item["paths"])) for item in found)


def config_values(config):
    """("ok" | "warn", paths): keys of the configuration file that nobody reads, values of the wrong type and numbers out of their range (configcheck.check), read from the file as it was written."""
    from github_actions_monitor.app import configcheck, toolconfig
    try:
        try:
            written = json.loads(toolconfig.CONFIG_FILE.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            written = config
        found = configcheck.check(written)
    except Exception:   # noqa: BLE001 - a check never stops the doctor
        return "warn", "?"
    return ("warn" if found else "ok"), ", ".join("%s (%s)" % (item["path"], item["problem"]) for item in found[:10])


def token_backend(config, store_factory=None):
    """The place the own token is kept (never the token). "ok" for the store of the system, "warn" for the plain file; "ok" and `off` when the feature is off."""
    token = config.get("github_token") if isinstance(config.get("github_token"), dict) else {}
    if token.get("enabled") is not True:
        return "ok", "off"
    try:
        from github_actions_monitor.security import secretstore
        kind = (store_factory or secretstore.Store)(token.get("store") if token.get("store") in ("auto", "system", "file") else "auto").backend()
    except Exception:
        return "warn", "?"
    return ("warn" if kind == "file" else "ok"), str(kind)


def text(checks, translate, banner_for=None):
    sign = {"ok": "[ OK ]", "warn": "[warn]", "fail": "[FAIL]"}
    from github_actions_monitor.util import banner
    from github_actions_monitor.util import ports as port_rules
    lines = [translate("doctor.title"), "=" * 40] if not banner_for else [banner.line(banner_for == "lite", port_rules.resolve("lite" if banner_for == "lite" else "complete"), "actions_monitor_lite.json" if banner_for == "lite" else "actions_monitor.json", translate), translate("doctor.title"), "=" * 40]
    for item in checks:
        row = f"{sign[item['status']]} {translate('doctor.t.' + item['id'])}" + (f" ({item['detail']})" if item["detail"] else "")
        lines.append(row)
        if item["status"] != "ok":
            lines.append("       " + translate("doctor.f." + item["id"]) + (f"\n       > {item['fix']}" if item["fix"] else ""))
    bad = sum(1 for c in checks if c["status"] == "fail")
    lines += ["", translate("doctor.all_ok") if not bad else translate("doctor.n_fail", n=bad)]
    return "\n".join(lines) + "\n"


def as_json(checks, edition="complete", strict=False):
    """The checks as one JSON-ready dictionary: {"version", "edition", "ok", "checks": [{"id", "status", "detail", "fix"}]} and, in the complete edition, "exit" (the code `exit_code` gives) and "warnings". No secret and no path of a person."""
    from github_actions_monitor.tool_version import TOOL_VERSION
    from github_actions_monitor.ui import about
    document = {"version": TOOL_VERSION, "edition": "lite" if edition == "lite" else "complete", "ok": not any(c["status"] == "fail" for c in checks),
                "checks": [{**c, "detail": about.home_free(c["detail"])} for c in checks]}
    if edition != "lite":      # the lite document stays exactly what it was
        document.update(exit=exit_code(checks, strict), warnings=sum(1 for c in checks if c["status"] == "warn"))
    return document


def strict_from(config):
    """True when the configuration makes a warning exit 3 (`ops.doctor.strict_exit`)."""
    block = config.get("ops") if isinstance(config, dict) and isinstance(config.get("ops"), dict) else {}
    doctor_block = block.get("doctor") if isinstance(block.get("doctor"), dict) else {}
    return doctor_block.get("strict_exit") is True


def exit_code(checks, strict=False):
    """0 all right; 1 a check failed; 3 only warnings and `strict`. (4, the doctor could not run, is returned by the caller that catches the failure.)"""
    if any(c["status"] == "fail" for c in checks):
        return EXIT_FAIL
    return EXIT_WARN if strict and any(c["status"] == "warn" for c in checks) else EXIT_OK
