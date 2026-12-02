# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The exposure check of the network mode: what makes a monitor that is reachable from outside weaker than it has to be, said in a few stable codes.

The monitor can sit behind a router with a port open (always behind a proxy that speaks TLS). That is the way of access with the most risk, so these are the things it looks at, none of them
changes a setting by itself: `network_no_tls` (the network mode without a certificate, a declared proxy or `secure_cookie`: the token and the data travel in clear text), `token_short_ignored`
(the access token of the environment has fewer than 16 characters: the monitor does not use it and makes a new one at each start), `token_weak` (fewer than 32 characters, or very few different
ones: use a long random one), `lockout_loose` (`listen.max_failed_attempts` above 20: a wrong token can be guessed more often than needed), `query_access_on` (the token may travel in an address),
`indexable` (`listen.noindex` is off) and `ip_list_needs_proxy` (`listen.allowed_networks` is set while a proxy is in front but `listen.trusted_proxy` is off: every visitor then looks like the proxy
and is refused). The verdict is "ok" when none of them is found and "risk" otherwise. A second factor does not exist in this monitor: put the monitor behind a private network (VPN) or a tunnel
with its own login if you need one. The token itself is only measured, never kept, printed or logged."""
import os
import threading
import time

TOKEN_MIN = 32            # a token shorter than this is "weak" (the monitor ignores one below 16)
TOKEN_FLOOR = 16
DISTINCT_MIN = 12         # fewer different characters than this is a pattern, not a random token
LOCKOUT_MAX = 20          # `listen.max_failed_attempts` above this is "loose"
CODES = ("network_no_tls", "token_short_ignored", "token_weak", "lockout_loose", "query_access_on", "indexable", "ip_list_needs_proxy")
THROTTLE_SECONDS = 60     # a refusal from the same address and kind is written once a minute
THROTTLE_MAX = 512        # addresses remembered at once (a flood from many addresses cannot grow the table)

_lock = threading.Lock()
_seen = {}


def token_from_environment(listen, environ=None):
    """The access token the monitor would start with (the variable named in `listen.token_env`, else the first line of the file named by the same name plus `_FILE`), only to measure it; '' when
    there is none (the monitor then makes a fresh strong one at each start)."""
    env = os.environ if environ is None else environ
    name = listen.get("token_env") if isinstance(listen.get("token_env"), str) and listen.get("token_env") else "MONITOR_ACCESS_TOKEN"
    value = str(env.get(name) or "").strip()
    if value:
        return value
    path = str(env.get(name + "_FILE") or "").strip()
    if path:
        try:
            with open(path, "r", encoding="utf-8-sig") as handle:
                return handle.readline().strip()
        except OSError:
            return ""
    return ""


def token_problem(token):
    """"" when the token is fine (or there is none), "short" below 16 characters (ignored by the monitor) and "weak" below 32 characters or with very few different characters."""
    if not token:
        return ""
    if len(token) < TOKEN_FLOOR:
        return "short"
    if len(token) < TOKEN_MIN or len(set(token)) < DISTINCT_MIN:
        return "weak"
    return ""


def findings(config, environ=None):
    """The codes found in this configuration, in a fixed order; [] when the network mode is off (the monitor then only answers this computer) or when nothing is wrong."""
    listen = config.get("listen") if isinstance(config, dict) and isinstance(config.get("listen"), dict) else {}
    if listen.get("network") is not True:
        return []
    found = []
    tls = bool(listen.get("tls_cert_file")) or listen.get("secure_cookie") is True or bool(str(listen.get("proxy_public_host") or "").strip())
    if not tls:
        found.append("network_no_tls")
    problem = token_problem(token_from_environment(listen, environ))
    if problem == "short":
        found.append("token_short_ignored")
    elif problem == "weak":
        found.append("token_weak")
    limit = listen.get("max_failed_attempts")
    if isinstance(limit, int) and not isinstance(limit, bool) and limit > LOCKOUT_MAX:
        found.append("lockout_loose")
    if listen.get("query_access") is True:
        found.append("query_access_on")
    if listen.get("noindex") is False:
        found.append("indexable")
    nets = listen.get("allowed_networks")
    if isinstance(nets, list) and nets and tls and listen.get("trusted_proxy") is not True:
        found.append("ip_list_needs_proxy")
    return found


def verdict(config, environ=None):
    """("ok" | "risk", codes)."""
    codes = findings(config, environ)
    return ("risk" if codes else "ok"), codes


def summary(config, environ=None):
    """One short text for the doctor: `verdict: OK` or `verdict: RISK (code, code)`."""
    state, codes = verdict(config, environ)
    return "verdict: OK" if state == "ok" else "verdict: RISK (" + ", ".join(codes) + ")"


def refuse(kind, address, path="", now=None, audit=None):
    """Writes one line in the audit of the accesses for a refused request (`kind`: token, locked or network), at most one a minute for the same address and kind so a flood cannot fill the log.
    The line holds the address, the route without its query, the kind and nothing of the request: never the token. Returns True when a line was written. Never raises."""
    moment = time.time() if now is None else now
    key = (str(address)[:64], str(kind)[:12])
    with _lock:
        last = _seen.get(key)
        if last is not None and moment - last < THROTTLE_SECONDS:
            return False
        if len(_seen) >= THROTTLE_MAX:
            for stale in [k for k, t in _seen.items() if moment - t >= THROTTLE_SECONDS]:
                _seen.pop(stale, None)
            if len(_seen) >= THROTTLE_MAX:
                _seen.pop(min(_seen, key=_seen.get), None)
        _seen[key] = moment
    try:
        if audit is None:
            from github_actions_monitor.security import auth
            audit = auth.audit
        audit({"audit": True}, "access_refused", address=str(address)[:64], path=str(path).split("?")[0][:120], result="denied", code=str(kind)[:12])
        return True
    except Exception:   # noqa: BLE001 - the log of accesses never stops a request
        return False


def reset():
    with _lock:
        _seen.clear()
