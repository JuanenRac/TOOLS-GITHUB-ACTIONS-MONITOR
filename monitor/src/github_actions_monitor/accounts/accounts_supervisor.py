# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The supervisor of the complete edition when there are several accounts: one small process that starts one monitor per account (account_child.py), keeps them apart, and gives the page
and the tools a single address.

  * Every account is a separate process with its own folder, its own port (on 127.0.0.1 only) and its own GitHub allowance reading, so a crash, a slow account or a rate limit of one never
    touches another: the supervisor notices (a dead process or a failed health check), starts it again with a growing wait, and says so in the summary.
  * It reads nothing from GitHub and writes nothing: it forwards what the children already say. `GET /api/accounts` is the summary, `GET /api/accounts/<id>/status` one account, and every
    other `/api/...` request is forwarded to the account asked for with `?account=<id>` or the header `X-Account-Id` (the default account when none is given).
  * The page itself (`/`) is the same page: the supervisor serves it from the default account and adds the selector.

The supervisor keeps the rules of the monitor: the same host and origin guard, the same access token in the network mode (see localguard.py); it never listens beyond 127.0.0.1 unless the
network mode is on, exactly like a single monitor. The lite edition never runs this.
"""
import json
import os
import secrets
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path  # noqa: F401

from github_actions_monitor.util import exclusive, paths
from github_actions_monitor.util.paths import ROOT as HERE   # the product folder

from github_actions_monitor.accounts import accounts  # noqa: E402
from github_actions_monitor.app import codestale  # noqa: E402
from github_actions_monitor.security import auth_http
from github_actions_monitor.security import envguard
from github_actions_monitor.security import exposure
from github_actions_monitor.security import netguard
CHILD_PORT_START = 18800          # the children listen on 127.0.0.1 from here; the supervisor asks the system for a free one when it is taken
HEALTH_EVERY = 5.0
STALE_AFTER = max(60.0, 12 * HEALTH_EVERY)    # a supervision loop that has not turned for this long is stuck: the deep health check fails
START_GRACE = 120.0                            # an account that is still starting is not a failure for this long
SUPERVISOR_KEY_ENV = "MONITOR_SUPERVISOR_KEY"      # the same names as actions_monitor.py (it cannot be imported from here: it imports this module on demand)
SUPERVISOR_PID_ENV = "MONITOR_SUPERVISOR_PID"      # the account process ends by itself when this one is gone (account_child.follow_supervisor)
SUPERVISOR_KEY_HEADER = "X-Monitor-Supervisor"
REMOTE_HEADER = "X-Monitor-Remote"
BACKOFF = (2, 5, 15, 30, 60, 120)  # seconds to wait before starting a dead account again, growing; the last value repeats
FORWARD_TIMEOUT = 30
MAX_BODY = 1_048_576
DRAIN_MAX = 32 * 1_048_576      # a refused body up to this size is read and thrown away before the 413, so the sender sees the answer and not a cut connection
CHAT_HEADERS = ("content-type", "user-agent", "x-slack-request-timestamp", "x-slack-signature", "x-signature-ed25519", "x-signature-timestamp")
CHAT_ROUTES = ("/api/chatops/slack", "/api/chatops/discord")
STREAM_ROUTES = ("/api/live-events/stream", "/api/ai/stream", "/api/updates/stream")      # the streams of events of an account: they are passed on as they are written, not read whole
STREAM_LOOK = 5.0      # seconds a stream waits for a byte before it looks again at the session of the client
STREAM_IDLE = 90.0      # seconds without a single byte (the account sends a keep-alive every 15) after which the stream is let go


def webhook_names(account_id=None, others=False):
    """The names of the variables that hold the secret of the incoming webhook: with `account_id` and `others` False the one that account's configuration names; with `others` True every other name
    (the main configuration and the other accounts), which the process of that account must not receive. Without `account_id`, all of them."""
    from github_actions_monitor.app import toolconfig
    from github_actions_monitor.security import webhook
    found = {}
    try:
        found[""] = webhook.secret_env_name(toolconfig.raw_config())
    except Exception:   # noqa: BLE001 - an unreadable configuration names the default
        found[""] = webhook.SECRET_ENV
    for other in accounts.list_accounts():
        try:
            found[other] = webhook.secret_env_name(json.loads(accounts.config_path(other).read_text(encoding="utf-8")))
        except (OSError, ValueError):
            found[other] = webhook.SECRET_ENV
    if account_id is None:
        return sorted(set(found.values()))
    own = found.get(account_id, webhook.SECRET_ENV)
    return sorted({name for name in found.values() if name != own}) if others else [own]


def arm_union(base=None):
    """The supervisor holds the union of security.* of every account that is on: restrictions only add up, and what one account forbids is not done by the process that serves them all. True when something is restricted."""
    from github_actions_monitor.security import compliance_guard
    for account_id in accounts.enabled_accounts(base):
        compliance_guard.arm_from_file(accounts.config_path(account_id, base))
    return compliance_guard.restricted()


def free_port(start=CHILD_PORT_START, taken=()):
    """A free TCP port on 127.0.0.1, from `start` upwards, never one of `taken`: a child that was given its port but has not started yet has not bound it, so the system alone cannot tell it is spoken for."""
    import socket
    for port in range(start, min(start + 400, 65536)):
        if port in taken:
            continue
        with socket.socket() as probe:
            try:
                probe.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise OSError("no free port")


class Child:
    """One account: its process, its port and what the supervisor knows about it."""

    def __init__(self, account_id, port, command=None, key=""):
        self.id, self.port, self.proc, self.key = account_id, port, None, key
        CHILD_KEYS[port] = key         # every request of this supervisor to that port carries the key (see fetch): the process of an account answers to nobody else
        self.command = command or [sys.executable, "-I", str(paths.BIN / "account_child.py"), account_id, "--port", str(port)]
        self.started = 0.0
        self.failures = 0              # starts in a row that did not get healthy
        self.next_start = 0.0
        self.health = None             # the last answer of /api/health, or None
        self.unhealthy = False         # the deep check answered 503: the account answers, but its refresh cycle is stuck or gone
        self.error = ""
        self.restarts = 0

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self):
        try:
            own_group = {"start_new_session": True} if sys.platform != "win32" else {"creationflags": 0x08000000}       # a group of its own, so that stopping it reaches everything it started
            self.proc = subprocess.Popen(self.command, cwd=str(HERE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, env=envguard.for_account_process({auth_http.CHILD_ENV: "1", SUPERVISOR_KEY_ENV: self.key, SUPERVISOR_PID_ENV: str(os.getpid())}, other_secrets=webhook_names(self.id, others=True)), **own_group)
            self.started, self.error = time.time(), ""
            self.misses, self.last_good = 0, 0.0
        except OSError as error:
            self.proc, self.error = None, str(error)[:120]

    def stop(self):
        """Ends the monitor of this account and everything it started: on Windows the interpreter of a virtual environment is a launcher with a child of its own, so `terminate()` alone leaves
        the real monitor running; `taskkill /T` on its own PID ends the whole tree (and only this tree). Elsewhere the process group is ended."""
        proc, self.proc = self.proc, None
        if proc is None or proc.poll() is not None:
            return
        try:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True, timeout=15, stdin=subprocess.DEVNULL)
            else:
                import os
                import signal
                os.killpg(proc.pid, signal.SIGTERM)
        except (OSError, subprocess.SubprocessError, ProcessLookupError):
            proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()

    def url(self, path):
        return f"http://127.0.0.1:{self.port}{path}"


MISSES_BEFORE_RESTART = 3
SILENT_BEFORE_RESTART = 60      # seconds
CHILD_KEYS = {}      # port of an account process -> the key the supervisor gave it


def fetch(url, timeout=6, data=None, headers=None, method=None):
    """(status, body bytes, headers dict) of one local request; (0, b'', {}) when the child does not answer. Never raises. A request to the port of an account process carries the key of the supervisor."""
    try:
        key = CHILD_KEYS.get(urllib.parse.urlsplit(url).port)
    except ValueError:
        key = None
    if key:
        headers = {**(headers or {}), SUPERVISOR_KEY_HEADER: key}
    request = urllib.request.Request(url, data=data, headers=headers or {}, method=method or ("POST" if data is not None else "GET"))
    try:
        with netguard.local_open(request, timeout=timeout) as answer:
            return answer.status, answer.read(MAX_BODY * 8), dict(answer.headers)
    except urllib.error.HTTPError as error:
        try:
            return error.code, error.read(MAX_BODY), dict(error.headers)
        except OSError:
            return error.code, b"", {}
    except (urllib.error.URLError, OSError, ValueError):
        return 0, b"", {}


class Supervisor:
    def __init__(self, base=None, command_for=None, port_start=None):
        self.base = base
        self.port_start = port_start or CHILD_PORT_START
        self.lock = threading.Lock()
        self.children = {}
        self.command_for = command_for          # tests pass their own command (a stub); None = account_child.py
        self.stopping = False
        self.thread = None
        self.key = secrets.token_hex(16)        # given to every account process: the proof that a request to change its login comes from this supervisor
        self.started_at = time.time()           # for the uptime of /api/health
        self.beat = time.time()                 # when the supervision loop last turned: a loop that stops turning makes the deep health check fail

    def sync(self):
        """Makes the set of children match the enabled accounts: starts the new ones, stops the ones that were switched off or deleted."""
        wanted = accounts.enabled_accounts(self.base)
        with self.lock:
            for account_id in [a for a in self.children if a not in wanted]:
                self.children.pop(account_id).stop()
            for account_id in wanted:
                if account_id not in self.children:
                    port = free_port(self.port_start, {c.port for c in self.children.values()})
                    command = self.command_for(account_id, port) if self.command_for else None
                    self.children[account_id] = Child(account_id, port, command, self.key)
        return wanted

    def check(self, now=None):
        """One round of supervision: start what must run, look at the health of what runs, and schedule a new start (with a growing wait) for what died or never became healthy."""
        now = time.time() if now is None else now
        with self.lock:
            children = list(self.children.values())
        for child in children:
            if not child.alive():
                if child.proc is not None:
                    child.failures += 1
                    child.error = child.error or "stopped"
                    child.proc = None
                    child.next_start = now + BACKOFF[min(child.failures - 1, len(BACKOFF) - 1)]
                if now >= child.next_start:
                    child.restarts += 1 if child.started else 0
                    child.start()
                child.health = None
                continue
            status, body, _ = fetch(child.url("/api/health?deep=1"), timeout=4)
            try:
                parsed = json.loads(body) if status in (200, 503) else None      # 503 = it answers but its refresh cycle is stuck: it is alive, and the deep check of the supervisor says so
            except ValueError:
                parsed = None
            if isinstance(parsed, dict):
                child.health, child.unhealthy = parsed, status == 503
                child.failures, child.error = 0, ""
                child.misses, child.last_good = 0, now
                continue
            child.misses = getattr(child, "misses", 0) + 1
            silent = now - max(child.started, getattr(child, "last_good", 0.0))
            if child.misses < MISSES_BEFORE_RESTART:
                continue      # one slow check (a loaded computer, coming back from sleep) changes nothing: what it said last stays
            child.health, child.unhealthy = None, False
            if silent > SILENT_BEFORE_RESTART:          # several checks and a whole minute without an answer: it is stuck, start it again
                child.error = "not answering"
                child.stop()
                child.misses = 0
                child.failures += 1
                child.next_start = now + BACKOFF[min(child.failures - 1, len(BACKOFF) - 1)]

    def run(self):
        def loop():
            while not self.stopping:
                try:
                    self.sync()
                    self.check()
                except Exception as error:      # noqa: BLE001 - the supervisor itself must never stop
                    print("supervisor:", str(error)[:120], flush=True)
                self.beat = time.time()
                time.sleep(HEALTH_EVERY)
        self.thread = threading.Thread(target=loop, daemon=True)
        self.thread.start()

    def stop(self):
        self.stopping = True
        with self.lock:
            for child in self.children.values():
                child.stop()

    def child(self, account_id):
        with self.lock:
            return self.children.get(account_id)

    def shallow_health(self):
        """The answer of GET /api/health: the keys the frozen contract lists for the monitor of one account (taken from the default account while it answers) plus the ones of the supervisor."""
        from github_actions_monitor.tool_version import TOOL_VERSION
        default = accounts.default_account(self.base)
        child = self.child(default)
        inner = child.health if child is not None and isinstance(child.health, dict) else {}
        cycle = {"phase": "", "running_seconds": 0, "seconds_since_ok": None, "stuck": False, "dead": False, "blocked": False, "abandoned_calls": 0}
        credential = {"state": "", "reason": "", "since": None, "seconds": 0, "replaced_at": None, "source": None}
        document = {"ok": True, "lite": False, "version": TOOL_VERSION, "uptime_seconds": int(max(0, time.time() - self.started_at)), "loaded": bool(inner.get("loaded", False)),
                    "offline": bool(inner.get("offline", False)), "degraded": int(inner.get("degraded") or 0), "code_stale": codestale.stale(TOOL_VERSION),
                    "cycle": {**cycle, **(inner.get("cycle") if isinstance(inner.get("cycle"), dict) else {})},
                    "credential": {**credential, **(inner.get("credential") if isinstance(inner.get("credential"), dict) else {})}}
        document.update({"supervisor": True, "accounts": len(self.children), "default": default, "listening": localguard.listening()["mode"]})
        return document

    def deep_health(self, now=None):
        """(ok, document) of the deep check: it fails when the supervision loop itself has stopped turning, when the refresh cycle of any account is stuck, or when not one account answers once the start
        grace is over. A blind account (its login is no good) is told but is not a failure of the service: the way out is a new login, not a restart."""
        now = time.time() if now is None else now
        states, problems, blind = {}, [], []
        for account_id in accounts.enabled_accounts(self.base):
            child = self.child(account_id)
            if child is None or (child.health is None and now - child.started < START_GRACE):
                state = "starting"
            elif child.health is None:
                state = "down"
            elif child.unhealthy:
                state = "stuck"
            elif (child.health.get("credential") or {}).get("state") == "blind":
                state = "blind"
                blind.append(account_id)
            else:
                state = "ok"
            states[account_id] = state
            if state == "stuck":
                problems.append({"id": account_id, "state": state})
        stale = now - self.beat > STALE_AFTER
        answering = [a for a, s in states.items() if s in ("ok", "blind")]
        nobody = bool(states) and not answering and all(s == "down" for s in states.values())
        if nobody:
            problems.extend({"id": a, "state": "down"} for a in states)
        ok = not stale and not problems
        return ok, {"ok": ok, "supervisor": True, "accounts": len(states), "default": accounts.default_account(self.base), "stale": stale, "states": states, "problems": problems, "blind": blind}

    def credential(self, account_id, action, token=""):
        """Asks the process of one account to replace its login (`replace`) or to read its files again (`reload`). (status, document): the answer of that process, which never repeats the token."""
        child = self.child(account_id)
        if child is None or child.health is None:
            return 503, {"ok": False, "status": "not_ready"}
        body = json.dumps({"action": action, "token": token}).encode("utf-8") if action == "replace" else json.dumps({"action": action}).encode("utf-8")
        headers = {"Content-Type": "application/json", "Host": f"127.0.0.1:{child.port}", SUPERVISOR_KEY_HEADER: self.key}
        status, data, _ = fetch(child.url("/api/credential"), timeout=FORWARD_TIMEOUT, data=body, headers=headers, method="POST")
        try:
            answer = json.loads(data) if status else {"ok": False, "status": "not_answering"}
        except ValueError:
            answer = {"ok": False, "status": "bad_answer"}
        return status or 502, answer if isinstance(answer, dict) else {"ok": False, "status": "bad_answer"}

    def reload_credentials(self):
        """Every account reads its credential files again (SIGHUP): {account: status}. An account that is not running yet reads them when it starts."""
        out = {}
        for account_id in accounts.enabled_accounts(self.base):
            code, answer = self.credential(account_id, "reload")
            out[account_id] = answer.get("status") if code else "not_ready"
        return out


    def summary(self):
        """The document of GET /api/accounts: one entry per account with the figures its monitor already computes (nothing is read from GitHub here)."""
        out = []
        for account_id in accounts.enabled_accounts(self.base):
            child = self.child(account_id)
            entry = {"id": account_id, "state": "starting", "port": child.port if child else 0, "restarts": child.restarts if child else 0, "error": child.error if child else ""}
            if child is not None and child.health is not None:
                entry["state"] = "ok" if not child.health.get("offline") else "offline"
                cred = child.health.get("credential") if isinstance(child.health.get("credential"), dict) else {}
                if child.unhealthy:
                    entry["state"] = "stuck"
                elif cred.get("state") == "blind":
                    entry["state"] = "blind"          # only this account: its login is no good; the others go on
                if cred:
                    entry["credential"] = {"state": cred.get("state"), "reason": cred.get("reason") or "", "since": cred.get("since")}
                entry["version"] = child.health.get("version")
                entry["loaded"] = bool(child.health.get("loaded"))
                status, body, _ = fetch(child.url("/api/data"), timeout=5)
                try:
                    data = json.loads(body).get("data") if status == 200 else None
                except (ValueError, AttributeError):
                    data = None
                if not isinstance(data, dict):      # not read (it did not answer, or the answer was cut): no figure is better than a zero that looks like "all green"
                    if entry["state"] == "ok":
                        entry["state"] = "unread"
                    entry.update({"owner": "", "repos": None, "running": None, "failing": None, "fail24": None, "ok24": None, "done24": None, "rate": {}})
                    out.append(entry)
                    continue
                figures = data.get("figures") or {}
                entry.update({"owner": data.get("owner") or "", "repos": len(data.get("repos") or []), "running": len(data.get("active") or []), "failing": len(data.get("failing") or []),
                              "fail24": figures.get("fail24", 0), "ok24": figures.get("ok24", 0), "done24": figures.get("done24", 0), "rate": data.get("rate") or {}})
            elif child is not None and child.failures:
                entry["state"] = "down"
            out.append(entry)
        return {"accounts": out, "default": accounts.default_account(self.base), "layout": "accounts", "listening": localguard.listening()["mode"]}

    def status(self, account_id):
        """One account: its entry of the summary plus its own status document; None for an account that is not enabled."""
        if account_id not in accounts.enabled_accounts(self.base):
            return None
        entry = next((e for e in self.summary()["accounts"] if e["id"] == account_id), None)
        child = self.child(account_id)
        extra = {}
        if child is not None and child.health is not None:
            status, body, _ = fetch(child.url("/api/data"), timeout=6)
            try:
                extra = json.loads(body) if status == 200 else {}
            except ValueError:
                extra = {}
        return {**(entry or {}), "data": extra.get("data"), "error": extra.get("error")}


def account_of(path, headers, base=None):
    """The account a request is for: `?account=<id>` or the header X-Account-Id, else the default; None for one that is not enabled (the answer is then 404)."""
    chosen, state = resolve_account(path, headers, base)
    return chosen if state == "ok" else None


def resolve_account(path, headers, base=None):
    """The ONE place that decides which account a request is for. Returns `(account, state)`: state is "ok" (the account is enabled), "unknown" (named but not enabled: 404) or "repeated"
    (`account` given more than once: 400). The gate of the team mode judges this value and the forwarding uses this same value, so what is checked is what is served."""
    asked, repeated = accounts.asked_account(path, headers)
    if repeated:
        return "", "repeated"
    chosen = asked or accounts.default_account(base)
    return chosen, ("ok" if chosen in accounts.enabled_accounts(base) else "unknown")


def account_of_event(body, base=None):
    """The account that watches the repository named in a webhook payload (`repository.full_name`): the one whose `github_owner` is the owner of the repository, found in the configuration of
    every enabled account. None when the payload is not readable or no account watches that owner. Reads only the owner and never trusts the payload for anything else: the child that gets
    the event checks the signature with its own secret before it does anything."""
    try:
        full = json.loads(body)["repository"]["full_name"]
        owner = full.split("/", 1)[0].lower()
    except (ValueError, KeyError, TypeError, AttributeError, IndexError):
        return None
    for account_id in accounts.enabled_accounts(base):
        try:
            wanted = json.loads(accounts.config_path(account_id, base).read_text(encoding="utf-8")).get("github_owner")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(wanted, str) and wanted.lower() == owner:
            return account_id
    return None


def strip_account(path):
    """The path without the `account=` parameter, so the child sees the request as if it were alone."""
    route, _, query = path.partition("?")
    from urllib.parse import unquote_plus
    kept = [p for p in query.split("&") if p and unquote_plus(p.partition("=")[0]) != "account"]
    return route + ("?" + "&".join(kept) if kept else "")


# --- the HTTP face of the supervisor ---------------------------------------------------------------------------------------------------------------------------------------------------
from github_actions_monitor import i18n  # noqa: E402
from github_actions_monitor.security import localguard  # noqa: E402
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer  # noqa: E402

SUPERVISOR = {"obj": None}
#: what the supervisor answers itself; everything else under /api/ goes to the account asked for
OWN_PATHS = ("/api/accounts", "/api/health", "/api/paths", "/api/score/global")
MAX_SCORE_ACCOUNTS = 50      # accounts asked for the score of the installation
NO_FORWARD = ("host", "connection", "content-length", "transfer-encoding", "accept-encoding", "x-account-id", "x-monitor-remote", "x-monitor-supervisor", "x-monitor-peer", "x-monitor-context", "x-monitor-team")
#: the headers of a child's answer that are passed on
PASS_BACK = ("content-type", "set-cookie", "cache-control", "location", "referrer-policy", "x-api-version", "content-security-policy")


class Handler(exclusive.RequestDeadline, BaseHTTPRequestHandler):
    server_version = "GhaMonitorSupervisor"
    door = False      # True only on the second port that listens on loopback (listen.local_port): the way in of the person at this computer when a reverse proxy is declared
    timeout = exclusive.REQUEST_TIMEOUT      # a connection that sends nothing for this long is closed

    def log_message(self, *args):
        pass

    def end_headers(self):
        """Every answer of the supervisor carries the same protection against framing as the one of an account (the browser talks to the supervisor when there are several accounts)."""
        sent = {line.split(b":", 1)[0].decode("latin-1").lower() for line in getattr(self, "_headers_buffer", []) if b":" in line}
        for name, value in localguard.SECURITY_HEADERS:
            if name.lower() not in sent:
                self.send_header(name, value)
        if "x-robots-tag" not in sent:
            try:      # `listen.noindex` (on unless it is a real false): no search engine indexes the monitor
                from github_actions_monitor.app import toolconfig
                listen = toolconfig.raw_config().get("listen")
                indexable = isinstance(listen, dict) and listen.get("noindex") is False
            except Exception:   # noqa: BLE001 - a header never stops an answer
                indexable = False
            if not indexable:
                self.send_header("X-Robots-Tag", "noindex, nofollow")
        super().end_headers()

    def reply(self, code, body, kind="application/json; charset=utf-8", extra=None):
        payload = body if isinstance(body, bytes) else body.encode("utf-8")
        try:
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", "no-store")
            for name, value in (extra or {}).items():
                self.send_header(name, str(value).replace("\r", "").replace("\n", ""))      # a header never carries a line break, whoever built the value
            self.end_headers()
            self.wfile.write(payload)
        except (ConnectionError, OSError):
            pass

    def json(self, payload, code=200):
        self.reply(code, json.dumps(payload))

    def gate(self):
        """The rules of a single monitor, unchanged: the Host and Origin must be ours, and in the network mode every request carries the access token (cookie, header or bearer), a wrong one counts
        against the address and locks it for a while, and the first visit of a page may bring it in the address (`listen.query_access`) to receive the cookie."""
        if not localguard.local_request_ok(self.headers, self.server.server_address[1], door=self.door):
            self.json({"error": "forbidden"}, 403)
            return False
        if not localguard.STATE["network"]:
            return True
        from urllib.parse import parse_qs
        config = self.team_config()
        query_token = (parse_qs(self.path.partition("?")[2]).get("access") or [""])[0]
        if query_token and not localguard.query_token_counts(self.command, self.path, config):
            query_token = ""
        peer = localguard.client_key(self.client_address, self.headers)
        if not self.this_computer() and not localguard.network_allowed(self.client_address, self.headers):      # listen.allowed_networks: an address outside the list is refused before its token is looked at
            exposure.refuse("network", peer, self.path)
            self.json({"error": "forbidden"}, 403)
            return False
        if not self.this_computer() and localguard.is_locked_out(self.client_address, self.headers, token_ok=localguard.access_ok(self.headers, query_token)):
            exposure.refuse("locked", peer, self.path)
            self.json({"error": "locked"}, 429)
            return False
        if not localguard.access_ok(self.headers, query_token):
            if localguard.presented(self.headers) or query_token:      # a request that carries NO token is not a guess: it is refused but it does not count against its address
                localguard.note_failure(peer, localguard.max_failed(config))
                localguard.note_proxy_failure(self.client_address, self.headers, localguard.max_failed(config))
                if not self.this_computer():
                    exposure.refuse("token", peer, self.path)
            self.json({"error": "access"}, 401)
            return False
        if localguard.read_only_device(self.command, self.path.split("?")[0], self.headers, query_token):
            self.json({"ok": False, "code": "read_only_device", "error": i18n.t("mon.device_read_only")}, 403)
            return False
        # the token of the ADDRESS must be right by itself (a right cookie or header does not make a wrong address token one that may become the cookie)
        if query_token and localguard.access_ok({}, query_token) and self.command == "GET" and "text/html" in (self.headers.get("Accept") or "text/html"):
            self.reply(302, b"", "text/plain", {"Set-Cookie": localguard.cookie_header(query_token, secure=False if self.door else None), "Referrer-Policy": "no-referrer", "Location": self.path.split("?")[0]})      # the token must not stay in the address
            return False
        return True

    def this_computer(self):
        """True when the person really is at this computer (see localguard.is_this_computer): the only origin that may change what decides exposure or reaches GitHub while the network mode is on."""
        return localguard.is_this_computer(self.client_address, self.headers, door=self.door)

    def open_session(self):
        """POST /api/access {"token": "..."}: the access token of the network mode travels in the body, never in an address; the cookie comes back. Same checks and the same lock-out as every request."""
        if not localguard.STATE["network"]:
            self.json({"ok": False, "error": "not_network"}, 404)
            return
        if not localguard.local_request_ok(self.headers, self.server.server_address[1], door=self.door):
            self.json({"error": "forbidden"}, 403)
            return
        config = self.team_config()
        peer = localguard.client_key(self.client_address, self.headers)
        if not self.this_computer() and not localguard.network_allowed(self.client_address, self.headers):
            exposure.refuse("network", peer, self.path)
            self.json({"error": "forbidden"}, 403)
            return
        if not self.this_computer() and localguard.is_locked_out(self.client_address, self.headers, token_ok=True):
            self.json({"error": "locked"}, 429)
            return
        try:
            size = int(self.headers.get("Content-Length") or 0)
            if "application/json" not in (self.headers.get("Content-Type") or "").lower() or not 0 < size <= 512:
                raise ValueError("shape")
            body = json.loads(self.rfile.read(size))
            candidate = body.get("token") if isinstance(body, dict) else None
            if not isinstance(candidate, str) or not candidate or len(candidate) > 200:
                raise ValueError("token")
        except (ValueError, TypeError, OSError):
            self.json({"ok": False, "error": "request"}, 400)
            return
        right = localguard.access_ok({}, candidate)
        if not self.this_computer() and localguard.is_locked_out(self.client_address, self.headers, token_ok=right):
            self.json({"error": "locked"}, 429)
            return
        if not right:
            localguard.note_failure(peer, localguard.max_failed(config))
            localguard.note_proxy_failure(self.client_address, self.headers, localguard.max_failed(config))
            self.json({"error": "access"}, 401)
            return
        self.reply(200, json.dumps({"ok": True}), "application/json; charset=utf-8", {"Set-Cookie": localguard.cookie_header(candidate, secure=False if self.door else None), "Referrer-Policy": "no-referrer"})

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def body_limit(self, sup):
        """The largest body the supervisor takes for a delivery: the one of the account that admits the most (`webhook.max_body_kb` of each, 1 MiB by default), never less than 1 MiB. The account judges its own limit."""
        from github_actions_monitor.security import webhook
        best = MAX_BODY
        for account_id in accounts.enabled_accounts(sup.base):
            try:
                config = json.loads(accounts.config_path(account_id, sup.base).read_text(encoding="utf-8"))
                best = max(best, webhook.guard_settings(config if isinstance(config, dict) else {})["max_body"])
            except (OSError, ValueError, AttributeError):
                continue
        return best

    def refuse_size(self, size):
        """413 for a body that is too big, after reading and throwing away what the sender is still sending (up to DRAIN_MAX), so that it receives the 413 and not a closed connection."""
        left = size if 0 < size <= DRAIN_MAX else 0
        try:
            while left > 0:
                chunk = self.rfile.read(min(65536, left))
                if not chunk:
                    break
                left -= len(chunk)
        except (OSError, ValueError):
            pass
        self.close_connection = True
        self.json({"ok": False}, 413)

    def webhook(self, sup):
        """POST /api/webhook, one address for the whole installation. Like in a single monitor it has no Host check (a tunnel or a proxy changes it) and no access token: its proof is the HMAC of
        GitHub, which the account that receives the event verifies with its own secret. The supervisor only chooses the account by the owner of the repository in the payload."""
        self.relay(sup, "/api/webhook", None, ("content-type", "x-hub-signature-256", "x-github-event", "x-github-delivery", "user-agent"))

    def chatops(self, sup, route):
        """POST /api/chatops/slack and /api/chatops/discord, like the webhook: no Host check and no access token (the proof is the signature of the platform, which the account verifies with its own secret).
        The account is the one asked for with `?account=` or the default one; the address the chat came from travels signed, so the account counts the bad signatures against it."""
        from github_actions_monitor.chatops import inbound
        self.relay(sup, route, inbound.MAX_BODY, CHAT_HEADERS)

    def relay(self, sup, route, limit, kept):
        """The common part of the two deliveries that have a proof of their own: size (the one of the most generous account, or `limit`), account, and the same request to that account with the real sender."""
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = -1
        if not 0 <= size <= (limit or self.body_limit(sup)):
            self.refuse_size(size)
            return
        body = self.rfile.read(size)      # no limit of requests here: the supervisor cannot tell a good signature from a bad one, the account that owns the secret counts them apart (and is told who sent each one)
        asked, repeated = accounts.asked_account(self.path, self.headers)
        if repeated:
            self.json({"ok": False, "error": "account_repeated"}, 400)
            return
        account_id = account_of(self.path, self.headers, sup.base) if (asked or route != "/api/webhook") else account_of_event(body, sup.base)
        child = sup.child(account_id) if account_id else None
        if child is None:
            self.json({"ok": True, "ignored": True}, 202)          # no account watches that owner: answered, never acted on (what a single monitor says for a repository it does not watch)
            return
        if child.health is None:
            self.json({"ok": False, "error": "account not ready"}, 503)
            return
        headers = {k: v for k, v in self.headers.items() if k.lower() in kept}
        headers["Host"] = f"127.0.0.1:{child.port}"
        headers[auth_http.WEBHOOK_PEER_HEADER] = localguard.client_key(self.client_address, self.headers)
        status, data, back = fetch(child.url(route), timeout=FORWARD_TIMEOUT, data=body, headers=headers, method="POST")
        self.reply(status or 502, data if status else b'{"ok": false}', back.get("Content-Type", "application/json"))

    def team_gate(self):
        """The door of the team mode, judging the route WITHOUT its version prefix: `/api/v1/advanced` is the route `/api/advanced` and needs the same role. The account behind takes the prefix off itself
        (it keeps its own `api.v1_enabled` switch), so the request is forwarded with the prefix and only judged here without it. The three routes of the prefix (me, repos, openapi.json) keep their path."""
        from github_actions_monitor.app import api_v1
        from github_actions_monitor.app import toolconfig
        if toolconfig.unreadable() and not auth_http.at_this_computer(self):      # whether there are users and roles is not known: only the person at this computer, who can mend the file
            self.json({"error": "the configuration file cannot be read", "code": "config_unreadable"}, 503)
            return False
        real = self.path
        route = real.split("?")[0]
        version, rest = api_v1.route_of(route)
        if version is not None and route not in api_v1.OWN_ROUTES:
            self.path = rest + real[len(route):]
        try:
            return auth_http.gate(self, self.team_config())
        finally:
            self.path = real

    @staticmethod
    def team_config():
        from github_actions_monitor.app import toolconfig
        return toolconfig.raw_config()

    def route(self, method):
        sup = SUPERVISOR["obj"]
        route = self.path.split("?")[0]
        if method == "POST" and route == "/api/webhook" and sup is not None:
            self.webhook(sup)
            return
        if method == "POST" and route in CHAT_ROUTES and sup is not None:
            self.chatops(sup, route)
            return
        if method == "POST" and route == "/api/access":
            self.open_session()
            return
        if not self.gate():
            return
        self.resolved_account, state = resolve_account(self.path, self.headers, sup.base) if sup is not None else ("", "ok")      # the account is decided ONCE: the gate judges it and the forwarding serves it
        if state == "repeated":
            self.json({"error": "the account is given more than once", "code": "account_repeated"}, 400)
            return
        if not self.team_gate():      # team mode (off by default): the login and the roles are asked here, once, for every account
            return
        if sup is None:
            self.json({"error": "not ready"}, 503)
            return
        asked = "account=" in self.path or self.headers.get("X-Account-Id")
        if method == "GET" and route == "/api/health" and not asked:       # with an account asked for, health is the one of that account
            if "deep=1" in self.path.partition("?")[2].split("&"):
                ok, document = sup.deep_health()
                self.json(document, 200 if ok else 503)
                return
            self.json(sup.shallow_health())
            return
        if method == "POST" and route.startswith("/api/accounts/") and route.endswith("/credential"):
            self.credential(sup, route[len("/api/accounts/"):-len("/credential")])
            return
        if method == "GET" and route == "/api/paths":
            from github_actions_monitor.integrations import ai_index
            self.json(ai_index.paths_report("complete", remote=localguard.STATE["network"] and not self.this_computer()))      # a client of the network does not get the folders of this computer
            return
        if method == "GET" and route == "/api/accounts":
            listed = sup.summary()
            seen = auth_http.visible_accounts(self, [a["id"] for a in listed["accounts"]])
            self.json({**listed, "accounts": [a for a in listed["accounts"] if a["id"] in seen]})
            return
        if method == "GET" and route == "/api/score/global":
            self.score_global(sup)
            return
        if method == "GET" and route in ("/", "/index.html"):
            self.page(sup)
            return
        if method == "GET" and route.startswith("/api/accounts/") and route.endswith("/status"):
            account_id = route[len("/api/accounts/"):-len("/status")]
            if accounts.valid_id(account_id) and not auth_http.visible_accounts(self, [account_id]):
                self.json({"error": "this account is not yours", "code": "account_scope"}, 403)
                return
            result = sup.status(account_id) if accounts.valid_id(account_id) else None
            self.json(result if result is not None else {"error": "unknown account"}, 200 if result is not None else 404)
            return
        self.forward(sup, method, route)


    def score_global(self, sup):
        """GET /api/score/global: the score of the whole installation, FOR INFORMATION: the mean of the scored accounts the asker may see, weighted by their repositories with a number, always with who is
        in it (see scoring/overview.py). Each account is asked its own /api/score with the same headers a forwarded request carries, so the team mode judges it the same; one that does not answer is listed
        as unreachable and left out of the mean. At most 50 accounts, eight at a time, four seconds each."""
        from concurrent.futures import ThreadPoolExecutor
        from github_actions_monitor.scoring import overview
        ids = auth_http.visible_accounts(self, [a["id"] for a in sup.summary()["accounts"]])[:MAX_SCORE_ACCOUNTS]
        context = getattr(self, "auth_user", None)
        base_headers = {k: v for k, v in self.headers.items() if k.lower() not in NO_FORWARD and k.lower() not in (auth_http.USER_HEADER.lower(), auth_http.ACCOUNT_HEADER.lower())}
        remote = localguard.STATE["network"] and not self.this_computer()

        def ask(account_id):
            child = sup.child(account_id)
            if child is None or child.health is None:
                return account_id, None
            headers = dict(base_headers)
            headers["Host"] = f"127.0.0.1:{child.port}"
            if context:
                headers[auth_http.USER_HEADER] = context["user"]
                headers[auth_http.ACCOUNT_HEADER] = account_id
                headers[auth_http.CONTEXT_HEADER] = auth_http.sign_context(child.key, context, account_id)
            if remote:
                headers[REMOTE_HEADER] = "1"
            headers.pop("Origin", None)
            status, data, _ = fetch(child.url("/api/score"), timeout=4, headers=headers)
            try:
                return account_id, (json.loads(data) if status == 200 else None)
            except (ValueError, TypeError):
                return account_id, None

        with ThreadPoolExecutor(max_workers=max(1, min(8, len(ids)))) as pool:
            answers = dict(pool.map(ask, ids))
        self.json(overview.combine(answers))

    def credential(self, sup, account_id):
        """POST /api/accounts/<id>/credential {"action": "replace", "token": "..."} | {"action": "reload"}: put another login in place of the one of ONE account (or read its files again) while everything
        runs. The team mode already asked for an administrator and the CSRF token (an unlisted POST is for admins); without it, while the network mode is on, only the person at this computer may. The
        token is checked against GitHub by the account before it is kept, and is never repeated in an answer, a log or the audit."""
        user = getattr(self, "auth_user", None)
        if localguard.STATE["network"] and not user and not self.this_computer():
            self.json({"ok": False, "status": "local_only", "error": "local_only"}, 403)
            return
        if not accounts.valid_id(account_id) or account_id not in accounts.enabled_accounts(sup.base):
            self.json({"ok": False, "status": "unknown_account"}, 404)
            return
        if user and user.get("accounts") is not None and not auth_http.visible_accounts(self, [account_id]):      # the gate lets the three listing routes through because the supervisor filters them: this is the filter
            self.json({"ok": False, "status": "account_scope", "code": "account_scope"}, 403)
            return
        try:
            size = int(self.headers.get("Content-Length") or 0)
            request = json.loads(self.rfile.read(size)) if 0 < size <= 1024 else None
        except (ValueError, OSError):
            request = None
        if not isinstance(request, dict) or request.get("action") not in ("replace", "reload") or (request.get("action") == "replace" and not isinstance(request.get("token"), str)):
            self.json({"ok": False, "status": "request"}, 400)
            return
        code, answer = sup.credential(account_id, request["action"], request.get("token") or "")
        try:
            from github_actions_monitor.security import auth
            if user:
                auth.audit(auth.settings(self.team_config()), "credential_" + request["action"], user["user"], user["role"], localguard.client_key(self.client_address, self.headers), account_id, "ok" if answer.get("ok") else "denied", str(answer.get("status") or ""))
        except Exception:   # noqa: BLE001 - the audit never changes the answer
            pass
        self.json(answer, code)

    def page(self, sup):
        """The page of the monitor of the account asked for (the default one without `?account=`), with the list of accounts embedded so the selector is there from the first paint. The page is the
        one of the child: the supervisor only adds `accounts` to its data, never a secret."""
        wants_all = "account=all" in self.path.partition("?")[2].split("&")        # the page of all accounts is the page of the default one with the grid of accounts on top of it
        account_id = accounts.default_account(sup.base) if wants_all else account_of(self.path, self.headers, sup.base)
        child = sup.child(account_id) if account_id else None
        if child is None or child.health is None:
            self.reply(503, "<!doctype html><meta charset=utf-8><title>GitHub Actions</title><p>Starting... reload in a few seconds.</p>", "text/html; charset=utf-8")
            return
        headers = {k: v for k, v in self.headers.items() if k.lower() in ("accept-language", "cookie", "x-monitor-access")}
        headers["Host"] = f"127.0.0.1:{child.port}"
        if localguard.STATE["network"] and not self.this_computer():
            headers[REMOTE_HEADER] = "1"
        status, data, back = fetch(child.url("/" + ("?" + strip_account(self.path).partition("?")[2] if "?" in self.path else "")), timeout=FORWARD_TIMEOUT, headers=headers)
        if status != 200:
            self.json({"error": "account not answering", "account": account_id}, 502)
            return
        page = data.decode("utf-8", "replace")
        info = json.dumps({"current": account_id, "default": accounts.default_account(sup.base), "listening": localguard.listening(), "accounts": auth_http.visible_accounts(self, [a["id"] for a in sup.summary()["accounts"]])}).replace("</", "<\\/")
        policy = {k: v for k, v in back.items() if k.lower() == "content-security-policy"}      # listen.script_policy: the nonces of the page are only good with the header that names them
        self.reply(200, page.replace("/*ACCOUNTS_DATA*/null", info, 1), "text/html; charset=utf-8", policy)

    def forward(self, sup, method, route):
        account_id = self.resolved_account if self.resolved_account in accounts.enabled_accounts(sup.base) else None      # the very account the gate of the team mode judged
        if account_id is None:
            self.json({"error": "unknown account"}, 404)
            return
        child = sup.child(account_id)
        if child is None or child.health is None:
            self.json({"error": "account not ready", "account": account_id}, 503)
            return
        body = None
        if method == "POST":
            try:
                size = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                size = -1
            if not 0 <= size <= MAX_BODY:
                self.json({"error": "size"}, 413)
                return
            body = self.rfile.read(size)
        headers = {k: v for k, v in self.headers.items() if k.lower() not in NO_FORWARD and k.lower() not in (auth_http.USER_HEADER.lower(), auth_http.ACCOUNT_HEADER.lower())}      # a header of the client never says who is acting
        context = getattr(self, "auth_user", None)
        if context:
            headers[auth_http.USER_HEADER] = context["user"]
            headers[auth_http.CONTEXT_HEADER] = auth_http.sign_context(child.key, context, account_id)
            headers[auth_http.ACCOUNT_HEADER] = account_id          # and for which account: the process of that account refuses a user that is not its own
        from github_actions_monitor.security import auth as team_auth
        if not team_auth.settings(self.team_config())["enabled"]:
            headers[auth_http.TEAM_HEADER] = "off"      # the users that stay stored are nobody while the team mode is off
        headers["Host"] = f"127.0.0.1:{child.port}"           # the child answers to its own address: the supervisor already checked the one the browser used
        if localguard.STATE["network"] and not self.this_computer():
            headers[REMOTE_HEADER] = "1"          # the account then treats the request like a remote one: the keys that decide exposure and the actions on GitHub stay with the computer of the monitor
        if "Origin" in headers:
            headers["Origin"] = f"http://127.0.0.1:{child.port}"
        if method == "GET" and route in STREAM_ROUTES:
            self.stream(child, route, headers)
            return
        status, data, back = fetch(child.url(strip_account(self.path)), timeout=FORWARD_TIMEOUT, data=body, headers=headers, method=method)
        if status == 0:
            self.json({"error": "account not answering", "account": account_id}, 502)
            return
        extra = {k: v for k, v in back.items() if k.lower() in PASS_BACK and k.lower() not in ("content-type", "cache-control")}
        self.reply(status, data, back.get("Content-Type", "application/json"), extra)

    def stream(self, child, route, headers):
        """GET of a stream of events of an account (`text/event-stream`): what the account writes goes to the client as it is written. It used to be read whole (up to the end of the stream, cut at 30 seconds with a
        502), which held one of the few places for streams of the account for nothing. While it is open it makes the two checks a single monitor makes: the access token or the token of a device, on every turn, and
        the session of the team mode every `auth.stream_revalidate_min` minutes; it ends with the account, with the client, or after STREAM_IDLE seconds of silence."""
        from github_actions_monitor.security import auth
        key = CHILD_KEYS.get(child.port)
        if key:
            headers = {**headers, SUPERVISOR_KEY_HEADER: key}
        request = urllib.request.Request(child.url(strip_account(self.path)), headers=headers, method="GET")
        try:
            answer = netguard.local_open(request, timeout=STREAM_LOOK)
        except urllib.error.HTTPError as error:
            try:
                data = error.read(MAX_BODY)
            except OSError:
                data = b""
            self.reply(error.code, data, error.headers.get("Content-Type", "application/json"))
            return
        except (urllib.error.URLError, OSError, ValueError):
            self.json({"error": "account not answering"}, 502)
            return
        config = self.team_config()
        every = auth.settings(config)["stream_revalidate_min"] * 60
        last, quiet = time.time(), 0.0
        try:
            self.send_response(answer.status)
            self.send_header("Content-Type", answer.headers.get("Content-Type", "text/event-stream"))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Accel-Buffering", "no")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            while quiet < STREAM_IDLE:
                if localguard.STATE["network"] and not localguard.access_ok(self.headers, ""):      # a revoked device or a switched-off pairing ends what it was listening to
                    break
                if time.time() - last >= every:
                    last = time.time()
                    if not auth_http.revalidate(self, config, route):
                        break
                try:
                    chunk = answer.read1(8192)
                except (TimeoutError, socket.timeout):
                    quiet += STREAM_LOOK
                    continue
                if not chunk:
                    break
                quiet = 0.0
                self.wfile.write(chunk)
                self.wfile.flush()
        except (OSError, ValueError):
            pass      # the client went away, or the account did: nothing more to say
        finally:
            answer.close()


class DoorHandler(Handler):
    """The same supervisor on the second port (`listen.local_port`), bound to loopback only: with a reverse proxy declared nothing that arrives on the main port counts as "this computer", so the person
    at this computer (and `monitor_cli.py` inside the container) comes in here. The access token is still asked for."""

    door = True


class Server(exclusive.BoundedThreads, exclusive.ExclusiveBind, ThreadingHTTPServer):
    """The server of the supervisor: with a certificate (`listen.tls_cert_file`) every connection is wrapped in TLS in the thread of its own, and a client that goes away is not worth a traceback."""

    tls_context = None

    def get_request(self):
        sock, address = super().get_request()
        if self.tls_context is not None:
            sock = self.tls_context.wrap_socket(sock, server_side=True, do_handshake_on_connect=False)
            sock.settimeout(20)
        return sock, address

    def handle_error(self, request, client_address):
        if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError, OSError)):
            return
        super().handle_error(request, client_address)


def serve(port, host="127.0.0.1", base=None, tls=None):
    """Starts the supervisor and its server; returns (server, supervisor). The caller runs `server.serve_forever()`. `tls` is a server-side TLS context (network mode with a certificate of the owner)."""
    server = Server((host, port), Handler)      # bound first: a port that is taken must not leave a supervision loop running
    server.tls_context = tls
    sup = Supervisor(base)
    sup.run()
    SUPERVISOR["obj"] = sup
    return server, sup
