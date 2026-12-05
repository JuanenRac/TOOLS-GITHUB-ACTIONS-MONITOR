# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Who may talk to the page. Small on purpose: the lite edition loads it without loading the sentinel.

  * By default only this computer: the `Host` must be `127.0.0.1:PORT` or `localhost:PORT` and an `Origin`, if there is one, the same (DNS-rebinding and cross-site guard).
  * Network mode (`listen.network`, OFF by default, restart needed): the monitor also listens on the address you chose (`listen.host`: a private address of this computer or `0.0.0.0`).
    Then EVERY request must carry the access token (cookie `monitor_access`, header `X-Monitor-Access` or `Authorization: Bearer`), the `Host` must be one of the names you listed in
    `listen.allowed_hosts` (or an address of this computer), a page request can only open a session with `?access=TOKEN`, and the keys that decide exposure, the token of GitHub, the
    local runs of `act` and the actions on GitHub can only be changed from the same computer. The token comes from the environment variable NAMED in `listen.token_env`; without one a random
    token is made at each start and printed once in the console (never written to a file or a log).
"""
import hmac
import ipaddress
import re
import secrets
import socket
import ssl
import threading
import time

from github_actions_monitor.security import envguard

LOOPBACK_HOSTS = ("127.0.0.1", "localhost")
#: on EVERY answer, of a monitor of one account and of the supervisor alike: the page cannot be put in a frame of another site (clickjacking) and the browser does not guess a type
SECURITY_HEADERS = (("X-Frame-Options", "DENY"), ("Content-Security-Policy", "frame-ancestors 'none'"), ("X-Content-Type-Options", "nosniff"))
def script_policy_on(config):
    """`listen.script_policy`: the main page carries a Content-Security-Policy that lets only its own scripts run (off unless it is a real true)."""
    listen = config.get("listen") if isinstance(config, dict) else None
    return isinstance(listen, dict) and listen.get("script_policy") is True


def script_policy(nonce):
    """The policy of the page when `listen.script_policy` is on: its scripts carry this nonce and nothing else runs (no inline handler, no script of another site, no plug-in, no `<base>`)."""
    return f"frame-ancestors 'none'; script-src 'nonce-{nonce}' 'self'; object-src 'none'; base-uri 'none'"


STATE = {"network": False, "host": "127.0.0.1", "token": "", "allowed": set(), "secure": False, "proxy_host": "", "trusted_proxy": False, "behind_proxy": False, "proxy_nets": (), "allowed_nets": ()}
#: the public name of an HTTPS proxy that forwards `Host` without a port (the proxy on port 443): a plain host name, never an address with a port, a path or a user
PROXY_HOST_RE = re.compile(r"^[a-z0-9]([a-z0-9.-]{0,98}[a-z0-9])?\Z")
COOKIE = "monitor_access"
#: keys that can only be written from the same computer while the network mode is on
LOCAL_ONLY_PREFIXES = ("listen.", "github_token.", "act.", "github_actions.")


SHARED_SPACE = ipaddress.ip_network("100.64.0.0/10")      # the range a private network (VPN) such as Tailscale gives to a computer: not public, not RFC 1918


def host_ok(value):
    """True for the loopback address, a private (RFC 1918), link-local or shared-space (100.64.0.0/10, the addresses of a VPN such as Tailscale) IPv4 address or 0.0.0.0 ("every interface"). A public address is refused, and so is every IPv6 literal: the
    server is bound with IPv4 only, so an IPv6 address would be accepted by the settings and then never listen where the page says."""
    text = str(value or "").strip()
    if text in ("localhost", "0.0.0.0"):
        return True
    try:
        address = ipaddress.IPv4Address(text)
    except ValueError:
        return False
    return address.is_loopback or address.is_private or address.is_link_local or address in SHARED_SPACE


def display_host(bound):
    """The address to write in the URL of the page for a server bound to `bound` (server.server_address[0]): the loopback address when it listens on every interface or on
    this computer's own loopback, else the very address it is bound to (a private address is not reachable as 127.0.0.1)."""
    text = str(bound or "")
    return "127.0.0.1" if text in ("", "0.0.0.0", "localhost") else text


def tls_settings(config):
    """{"cert", "key", "secure_cookie"} of the `listen` section: the certificate and the private key (PEM files YOU provide) for HTTPS served directly, and whether the access cookie
    is marked Secure because an HTTPS proxy sits in front. Empty strings = plain HTTP."""
    cfg = config.get("listen") if isinstance(config, dict) and isinstance(config.get("listen"), dict) else {}
    pick = lambda key: cfg.get(key).strip() if isinstance(cfg.get(key), str) and len(cfg.get(key)) <= 500 else ""
    return {"cert": pick("tls_cert_file"), "key": pick("tls_key_file"), "secure_cookie": cfg.get("secure_cookie") is True}


def tls_context(cert, key):
    """A server-side TLS context (TLS 1.2 or newer) from your certificate and key files. Raises OSError / ssl.SSLError when they cannot be used: the caller then does NOT fall back to HTTP."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(certfile=cert, keyfile=key)
    return context


def own_addresses():
    """The names this computer answers to (best effort, no network traffic)."""
    out = set()
    try:
        name = socket.gethostname()
        out.add(name.lower())
        out.update(socket.gethostbyname_ex(name)[2])
    except OSError:
        pass
    return out


def proxy_host_clean(value):
    """The public host name of the HTTPS proxy in lower case, or '' when it is empty or is not a plain host name (a port, a path, a user, a space or an IPv6 literal make it '')."""
    text = value.strip().lower() if isinstance(value, str) else ""
    return text if PROXY_HOST_RE.match(text) else ""


def proxy_networks(values):
    """The networks of `listen.trusted_proxies` (an address or a block such as 172.29.77.0/24) as objects; anything that is not one is left out."""
    nets = []
    for value in values if isinstance(values, (list, tuple)) else ():
        try:
            nets.append(ipaddress.ip_network(str(value).strip().split("%")[0], strict=False))
        except ValueError:
            continue
    return tuple(nets[:32])


def configure(network, host="127.0.0.1", token="", allowed=(), secure=False, proxy_host="", trusted_proxy=False, behind_proxy=False, trusted_proxies=(), allowed_networks=(), visitor_connections=64):
    """Sets the mode of the process. `secure` = the connection is HTTPS (direct TLS or a proxy in front): the cookie then carries Secure. `proxy_host` = the public name of an HTTPS proxy that
    forwards `Host` and `Origin` without a port (a proxy on port 443); it only counts when the session is HTTPS. `behind_proxy` = the owner declared a reverse proxy in front (also
    implied by a public proxy name or by `trusted_proxy`): then a request that arrives over loopback is NOT "this computer", because the proxy sits on loopback and makes every client look
    local; the person at this computer uses the second, loopback-only port (`listen.local_port`). Returns the state (the token is never part of it)."""
    STATE["network"] = bool(network)
    STATE["secure"] = bool(network and secure)
    STATE["visitor_connections"] = visitor_connections if isinstance(visitor_connections, int) and not isinstance(visitor_connections, bool) and 0 <= visitor_connections <= 256 else 64      # listen.visitor_connections: 0 = no limit
    STATE["proxy_host"] = proxy_host_clean(proxy_host) if network and secure else ""
    STATE["trusted_proxy"] = bool(network and trusted_proxy)      # listen.trusted_proxy: off unless the owner says the proxy in front is theirs (see client_key)
    STATE["behind_proxy"] = bool(network and (behind_proxy or trusted_proxy or proxy_host_clean(proxy_host)))
    STATE["proxy_nets"] = proxy_networks(trusted_proxies) if network and trusted_proxy else ()      # listen.trusted_proxies: the proxy may also be in another container or machine, at these addresses
    STATE["allowed_nets"] = proxy_networks(allowed_networks) if network else ()      # listen.allowed_networks: empty = any address; else only these (this computer's own door is never asked)
    STATE["host"] = host if network else "127.0.0.1"
    STATE["token"] = token if network else ""
    STATE["allowed"] = {str(a).lower() for a in allowed} | (own_addresses() if network and host == "0.0.0.0" else set())
    if network and host not in ("0.0.0.0", "127.0.0.1", "localhost"):
        STATE["allowed"].add(host.lower())
    return public_state()


def listening():
    """Where this monitor can be reached from, in one word for the page, the summary of the accounts and the command line: `mode` is "this_computer" (only 127.0.0.1: the default), "network" (it
    also listens on `host` and every request needs the access token) or "proxy" (the network mode with a reverse proxy declared in front: `listen.proxy_public_host`, `listen.secure_cookie` or
    `listen.trusted_proxy`). `host` is the address it listens on and `secure` whether the session is HTTPS (direct TLS or a proxy that terminates it)."""
    mode = "this_computer"
    if STATE["network"]:
        mode = "proxy" if STATE.get("behind_proxy") else "network"
    return {"mode": mode, "host": STATE["host"], "secure": STATE["secure"], "token_required": STATE["network"]}


def public_state():
    return {"network": STATE["network"], "host": STATE["host"], "token_required": STATE["network"], "secure": STATE["secure"], "mode": listening()["mode"]}


def cookie_header(token, secure=None):
    """The Set-Cookie value that remembers the access token: HttpOnly, SameSite=Strict and, when the connection is HTTPS, Secure (`secure` overrides that: the local port is plain HTTP)."""
    value = str(token).replace("\r", "").replace("\n", "")
    if value != str(token) or ";" in value or any(ord(c) < 32 or ord(c) == 127 for c in value):      # such a value would add attributes, headers or a body of its own to the answer
        raise ValueError("cookie_value")
    return f"{COOKIE}={value}; Path=/; HttpOnly; SameSite=Strict" + ("; Secure" if (STATE["secure"] if secure is None else secure) else "")


_lock = threading.Lock()
_failures = {}        # address -> times of its recent wrong tokens
_locked = {}          # address -> time until which it is refused
_hits = {}            # (bucket, address) -> times of the recent requests
LOCKOUT_SECONDS = 300
FAIL_WINDOW = 60
MAX_LOCKED = 2000      # the list of refused addresses never grows without a limit, whatever the number of addresses that fail once


def max_failed(config):
    """Wrong access tokens from one address, within a minute, before that address is refused for five minutes (`listen.max_failed_attempts`, default 10)."""
    cfg = config.get("listen") if isinstance(config, dict) and isinstance(config.get("listen"), dict) else {}
    value = cfg.get("max_failed_attempts")
    return value if isinstance(value, int) and not isinstance(value, bool) and 3 <= value <= 100 else 10


def is_locked(address, now=None):
    now = time.time() if now is None else now
    with _lock:
        until = _locked.get(address, 0)
        if until and until <= now:
            _locked.pop(address, None)
            return False
        return bool(until)


def note_failure(address, limit, now=None):
    """Counts a wrong token from `address`; returns True when that address is now locked out. The token itself is never stored or logged."""
    now = time.time() if now is None else now
    with _lock:
        recent = [t for t in _failures.get(address, []) if t > now - FAIL_WINDOW] + [now]
        _failures[address] = recent
        if len(_failures) > 2000:
            for key in [k for k, v in _failures.items() if not v or v[-1] < now - FAIL_WINDOW][:1000]:
                _failures.pop(key, None)
        if len(recent) >= limit:
            for key in [k for k, until in _locked.items() if until <= now]:      # every lock that ended goes, not only the one of the address that asks
                _locked.pop(key, None)
            while len(_locked) >= MAX_LOCKED:      # still full: the lock that would end first goes
                _locked.pop(min(_locked, key=_locked.get), None)
            _locked[address] = now + LOCKOUT_SECONDS
            _failures.pop(address, None)
            return True
        return False


def over_rate(bucket, address, per_minute, now=None):
    """True when `address` already made `per_minute` requests of this kind in the last minute; otherwise counts this one."""
    now = time.time() if now is None else now
    key = (bucket, address)
    with _lock:
        recent = [t for t in _hits.get(key, []) if t > now - 60]
        if len(recent) >= per_minute:
            _hits[key] = recent
            return True
        _hits[key] = recent + [now]
        if len(_hits) > 4000:
            for k in [k for k, v in _hits.items() if not v or v[-1] < now - 60][:2000]:
                _hits.pop(k, None)
        return False


def reset_limits():
    with _lock:
        _failures.clear(), _locked.clear(), _hits.clear()


def make_token():
    return secrets.token_urlsafe(24)


def local_request_ok(headers, port, door=False):
    """DNS-rebinding / cross-site guard: Host must be this server and Origin (if any) too. The Origin must carry the scheme of the session (https when the connection is HTTPS, direct TLS
    or a proxy with `secure_cookie`; http otherwise) and exactly one of our own host:port pairs; the other scheme, another host or port and a malformed value are refused. The one
    exception is `listen.proxy_public_host`: an HTTPS proxy on the default port forwards `Host` and `Origin` without a port, so that one name, and only under an HTTPS session, is also
    accepted as it is (the host and the origin must both be exactly that name, never any other host without a port). `door` = the second port that only listens on loopback
    (`listen.local_port`, plain HTTP): only the loopback names of that port count."""
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    if not door:
        allowed_hosts |= {f"{h}:{port}" for h in STATE["allowed"]}
        if STATE["secure"] and STATE.get("proxy_host"):
            allowed_hosts.add(STATE["proxy_host"])
    if (headers.get("Host") or "").lower() not in {h.lower() for h in allowed_hosts}:
        return False
    origin = headers.get("Origin")
    if origin is None:
        return True
    scheme = "https" if STATE["secure"] and not door else "http"
    return origin.lower() in {f"{scheme}://{h.lower()}" for h in allowed_hosts}


#: the ONLY settings a client of the network can change (the look and the pace of the page). Everything else - every channel of notifications, every path, every name of an environment
#: variable, the files the signing and dispatch flow trusts, the rules of the sentinel - is decided from the computer of the monitor. A setting that is added later is local-only until it
#: is listed here on purpose.
REMOTE_WRITABLE = frozenset({"language", "display.timezone", "display.blink_red_tiles", "refresh_seconds", "hot_hours", "cold_refresh_seconds", "runs_per_repo", "cold_runs_per_repo", "stuck_minutes",
                             "show_unclassified", "report_history_days", "quota.warn_percent", "quota.alert_percent", "alerts.mute_hours"})


def local_only_key(key):
    """True when this setting cannot be changed by a client of the network: in network mode only REMOTE_WRITABLE (a short allow list) may be written from another computer; the keys
    of the fixed prefixes and every key the schema marks as `secure` are local-only in any case."""
    name = str(key)
    if name.startswith(LOCAL_ONLY_PREFIXES):
        return True
    try:
        from github_actions_monitor.app import settings_api
        meta = settings_api.META.get(name)
    except ImportError:
        meta = None
    if meta and meta.get("secure"):
        return True
    return name not in REMOTE_WRITABLE


def presented(headers):
    """The access token the request carries (cookie, header or bearer), or ''."""
    cookie = headers.get("Cookie") or ""
    for part in cookie.split(";"):
        name, _, value = part.strip().partition("=")
        if name == COOKIE:
            return value
    bearer = headers.get("Authorization") or ""
    if bearer.lower().startswith("bearer ") and not bearer[7:].strip().startswith("msn_"):      # "msn_..." is the session of a user (security/auth.py), not the access token
        return bearer[7:].strip()
    return (headers.get("X-Monitor-Access") or "").strip()


DEVICE_CHECK = {"fn": None}      # set by the server: tells whether a token is the one of a paired device (security/devices.py); None while the pairing is off


def access_ok(headers, query_token=""):
    """True when no access token is needed (loopback mode) or the request proves it knows it: the access token of the monitor or the token of a paired device (constant-time comparison)."""
    if not STATE["network"]:
        return True
    wanted = STATE["token"].encode()
    for candidate in (presented(headers), query_token):
        if candidate and hmac.compare_digest(str(candidate).encode(), wanted):
            return True
        if candidate and DEVICE_CHECK["fn"] is not None and str(candidate).startswith("dev_") and DEVICE_CHECK["fn"](str(candidate)):
            return True
    return False


DEVICE_ACTIONS = {"fn": lambda: False}      # set by the server: True when `pairing.allow_actions` is on (a paired device may then act as the access token does)
SAFE_METHODS = ("GET", "HEAD", "OPTIONS")
OPEN_TO_DEVICES = ("/api/access", "/api/pair/redeem")      # the way in itself; the routes of /api/auth/ have their own roles


def read_only_device(method, path, headers, query_token=""):
    """True when the request is let in only by the token of a paired device (not the access token) and asks to change something while `pairing.allow_actions` is off: a paired phone reads by default."""
    if not STATE["network"] or method in SAFE_METHODS or path in OPEN_TO_DEVICES or path.startswith("/api/auth/") or DEVICE_ACTIONS["fn"]():
        return False
    wanted = STATE["token"].encode()
    candidates = [c for c in (presented(headers), query_token) if c]
    if any(hmac.compare_digest(str(c).encode(), wanted) for c in candidates):
        return False
    return any(str(c).startswith("dev_") and DEVICE_CHECK["fn"] is not None and DEVICE_CHECK["fn"](str(c)) for c in candidates)


def from_this_computer(client_address):
    """True when the TCP peer is this computer (the only origin allowed to change the keys of LOCAL_ONLY_PREFIXES in network mode)."""
    try:
        return ipaddress.ip_address(str(client_address[0]).split("%")[0]).is_loopback
    except (ValueError, IndexError, TypeError):
        return False


def trusted_peer(client_address):
    """True when the TCP peer is the proxy the owner declared: this computer (loopback) or an address inside `listen.trusted_proxies`. It only decides whose `X-Forwarded-For` is believed to COUNT
    failed attempts; it never makes a request "this computer"."""
    if from_this_computer(client_address):
        return True
    try:
        peer = ipaddress.ip_address(str(client_address[0]).split("%")[0])
    except (ValueError, IndexError, TypeError):
        return False
    return any(peer in net for net in STATE.get("proxy_nets") or () if net.version == peer.version)


def client_key(client_address, headers=None):
    """The address a failed attempt and a lock are counted against. By default the TCP peer. With `listen.trusted_proxy` ON, a request whose peer is THIS computer (the reverse proxy the owner put in
    front) is counted against the LAST address of `X-Forwarded-For` (the one the proxy itself appended: an earlier one can be written by the client), so that one person's wrong tokens do not lock
    everybody out of the same proxy. It only changes the counting: a request that carries a forwarding header is still never "this computer" (is_this_computer), whatever it says."""
    peer = str(client_address[0])
    if not (STATE.get("trusted_proxy") and headers is not None and trusted_peer(client_address)):
        return peer
    forwarded = headers.get("X-Forwarded-For") or ""
    last = forwarded.split(",")[-1].strip()
    try:
        return "fwd:" + str(ipaddress.ip_address(last.split("%")[0]))
    except ValueError:
        return peer      # a header that is not an address is ignored: the peer is counted


#: the failures of a trusted proxy that the proxy itself cannot tell apart are counted here as well, with a looser limit (see note_proxy_failure)
PROXY_KEY = "proxy:all"
PROXY_FACTOR = 3


def shares_proxy_key(client_address, headers):
    """True when this request reaches the monitor through the trusted proxy WITHOUT a usable address of its visitor (no valid `X-Forwarded-For`): the only requests that the common key of the
    proxy counts and locks. A request that carries the address of its visitor is counted against that address alone, so three visitors with wrong tokens cannot lock out everybody else."""
    return bool(STATE.get("trusted_proxy") and headers is not None and trusted_peer(client_address) and not client_key(client_address, headers).startswith("fwd:"))


def network_allowed(client_address, headers=None):
    """False when `listen.allowed_networks` lists addresses and the visitor is in none of them. The visitor is the last address a trusted proxy appended (`listen.trusted_proxy`), else the TCP peer;
    a request whose address cannot be read is refused. With the list empty every address is allowed (the token and the lock-out still apply). The person at this computer is never asked."""
    nets = STATE.get("allowed_nets") or ()
    if not nets:
        return True
    key = client_key(client_address, headers)
    try:
        visitor = ipaddress.ip_address((key[4:] if key.startswith("fwd:") else key).split("%")[0])
    except ValueError:
        return False
    return any(visitor in net for net in nets if net.version == visitor.version)


def is_locked_out(client_address, headers=None, token_ok=False):
    """True when the address of this request (client_key) is locked. With `listen.trusted_proxy`, also when the requests of the proxy that carry no address of their visitor have failed too often
    (a proxy that does not ADD `X-Forwarded-For` lets the client choose its own address, and rotating it must not turn the lock into nothing); that common lock ends after the lock time and
    never stops a request that presents the right access token (`token_ok`): an address that failed is locked even with the right token, an address that did not is not punished for others."""
    shared = shares_proxy_key(client_address, headers)      # the address of the proxy itself stands for every visitor that carries none: it is a common lock too
    if shared and token_ok:
        return False
    if is_locked(client_key(client_address, headers)):
        return True
    return bool(shared and is_locked(PROXY_KEY))


def note_proxy_failure(client_address, headers, limit):
    """Counts a wrong token against the requests of the trusted proxy that carry no address of their visitor, together (PROXY_FACTOR times the limit of one address)."""
    if shares_proxy_key(client_address, headers):
        note_failure(PROXY_KEY, limit * PROXY_FACTOR)


FORWARD_HEADERS = ("Forwarded", "X-Forwarded-For", "X-Forwarded-Host", "X-Forwarded-Proto", "X-Forwarded-Port", "X-Real-IP", "Via")


def is_this_computer(client_address, headers=None, door=False):
    """True when the request really comes from a person on this computer: the TCP peer is loopback AND the request does not come through a reverse proxy on the same machine (a proxy
    makes every client look like 127.0.0.1). A request that carries a forwarding header, or whose Host is the public name of the proxy (`listen.proxy_public_host`), is never "this computer".
    With a proxy DECLARED (`proxy_public_host`, `secure_cookie` or `trusted_proxy`) nothing that arrives over loopback counts, whatever its headers say (a proxy that forgets to add them would
    make every client of the internet look local): the person at this computer comes in by the second port that only listens on loopback (`listen.local_port`), which is `door`."""
    if not from_this_computer(client_address):
        return False
    if STATE.get("behind_proxy") and not door:
        return False
    if headers is None:
        return True
    if any(headers.get(name) for name in FORWARD_HEADERS):
        return False
    proxy = STATE.get("proxy_host")
    return not (proxy and (headers.get("Host") or "").lower() == str(proxy).lower())


def query_access_allowed(config):
    """True while the deprecated `?access=` address may open the session (`listen.query_access`, default off since 2.0.9: the token does not travel in an address unless you turn it on). The token in an address ends up in the
    history, the logs and the Referer: turn it off and the session is opened by `POST /api/access` (the token in the body) or by the header."""
    cfg = config.get("listen") if isinstance(config, dict) and isinstance(config.get("listen"), dict) else {}
    return cfg.get("query_access") is True


def query_token_counts(command, path, config):
    """The `?access=` token is honoured only on a GET (never on another verb, where it would sit in the address of a request that changes something) and only while
    `listen.query_access` is on. It opens the session once: the answer sets the cookie and goes to the clean address."""
    return command == "GET" and query_access_allowed(config)


def settings_from(config):
    """{"network": bool, "host": str, "token_env": str, "allowed_hosts": [...], "proxy_public_host": str, "trusted_proxy": bool, "local_port": int} from the configuration, with the conservative default."""
    cfg = config.get("listen") if isinstance(config, dict) and isinstance(config.get("listen"), dict) else {}
    host = cfg.get("host") if isinstance(cfg.get("host"), str) and host_ok(cfg.get("host")) else "127.0.0.1"
    door = cfg.get("local_port")
    door = door if isinstance(door, int) and not isinstance(door, bool) and 1024 <= door <= 65535 else 0
    network = cfg.get("network") is True
    env = cfg.get("token_env") if isinstance(cfg.get("token_env"), str) and not envguard.forbidden_name(cfg.get("token_env"), own=("MONITOR_ACCESS_TOKEN",)) else "MONITOR_ACCESS_TOKEN"      # PATH, GH_TOKEN or another secret of the monitor are never the home of the access token
    allowed = [h for h in (cfg.get("allowed_hosts") or []) if isinstance(h, str) and 0 < len(h) <= 100]
    return {"network": network, "host": host if network else "127.0.0.1", "token_env": env or "MONITOR_ACCESS_TOKEN", "allowed_hosts": allowed,
            "proxy_public_host": proxy_host_clean(cfg.get("proxy_public_host")), "trusted_proxy": cfg.get("trusted_proxy") is True, "local_port": door,
            "allowed_networks": [h for h in (cfg.get("allowed_networks") or []) if isinstance(h, str) and 0 < len(h) <= 60] if isinstance(cfg.get("allowed_networks"), list) else [],
            "trusted_proxies": [h for h in (cfg.get("trusted_proxies") or []) if isinstance(h, str) and 0 < len(h) <= 60] if isinstance(cfg.get("trusted_proxies"), list) else []}
