# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The team mode on the server: one gate in front of every route, and the endpoints of the login.

    GET  /login                   the page to sign in (and, the first time, to create the first administrator from this computer)
    GET  /api/auth/me             who you are: {"enabled", "authenticated", "mode", "user", "role", "accounts", "csrf", "bootstrap"}
    POST /api/auth/login          {"username", "password", "client": "web" | "api"}; "web" sets the cookie, "api" returns a Bearer token for scripts and apps
    POST /api/auth/logout         ends this session
    POST /api/auth/bootstrap      {"username", "password"}: the first administrator; only from this computer, only while there is no user, then closed for good
    POST /api/auth/password       {"current", "new"}: change your own password (your other sessions end)
    GET  /api/auth/users          (admin) the users; POST /api/auth/users (create), /api/auth/users/update, /api/auth/users/delete, /api/auth/users/revoke
    GET  /api/auth/audit          (admin) the last lines of the audit of the accesses

Read-only routes (they never change anything): every GET. Routes that change the state of the monitor (never GitHub, except the explicit actions): every POST, listed by role in
`auth.required_role`. Errors are JSON with a stable code: {"error": "<text in English>", "code": "<code>"}.

The gate (`gate`) answers False after it has answered the request; True means "go on". It does nothing at all (True) in the lite edition and when `auth.enabled` is off; in an account child process it only asks for the key of the supervisor; while no user exists the person at this
computer works as in the individual mode and everybody else is refused (403) everything that is not public. The access token of the network mode is checked BEFORE this gate (localguard); the one-use token of a
POST (session_guard) is still checked by the route itself.
"""
import hashlib
import hmac
import json
import os
import re
import time

from github_actions_monitor import i18n
from github_actions_monitor.security import auth, envguard, localguard

MAX_BODY = 4096
SUPERVISOR_KEY_ENV = "MONITOR_SUPERVISOR_KEY"        # the proof the supervisor gives to the process of each account (the same names as in actions_monitor.py and accounts_supervisor.py)
SUPERVISOR_KEY_HEADER = "X-Monitor-Supervisor"
WEBHOOK_PEER_HEADER = "X-Monitor-Peer"      # who really sent a webhook request, said by the supervisor (it proves itself with its key) to the process of an account
CHILD_ENV = "MONITOR_AUTH_CHILD"      # set by the supervisor for the monitors of each account: they answer to the supervisor on this computer, which is the one that asks for the login
MESSAGES = {"auth_required": "sign in first", "forbidden_role": "your role cannot do this", "account_scope": "this account is not yours", "csrf": "missing or wrong CSRF token",
            "invalid_credentials": "wrong user name or password", "locked": "too many attempts, try later", "rate": "too many requests", "bootstrap_closed": "the first administrator already exists",
            "bootstrap_local_only": "the first administrator can only be created from this computer", "auth_disabled": "the team mode is off", "request": "bad request",
            "user_unknown": "unknown user", "user_exists": "that user already exists", "last_admin": "there must always be an active administrator", "role_invalid": "unknown role",
            "username_invalid": "the user name must be 2-40 characters: a-z, 0-9, dot, dash, underscore", "accounts_invalid": "invalid list of accounts", "active_invalid": "active must be true or false",
            "password_missing": "password missing", "password_short": "password too short", "password_too_long": "password too long", "password_weak": "password too weak",
            "bearer_off": "tokens for scripts are turned off", "not_found": "not found",
            "bootstrap_required": "create the first administrator from this computer first", "supervisor_only": "this process only answers to its supervisor",
            "account_repeated": "the account is given more than once"}
_cache = {"at": 0.0, "exist": False}


def _send(handler, payload, code=200, headers=None, text=None, kind="application/json; charset=utf-8"):
    body = (text if text is not None else json.dumps(payload)).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", kind)
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    for name, value in (headers or {}).items():
        handler.send_header(name, value)
    try:
        handler.end_headers()
        handler.wfile.write(body)
    except (ConnectionError, OSError):
        pass


def fail(handler, code, status, headers=None):
    _send(handler, {"ok": False, "error": MESSAGES.get(code, code), "code": code}, status, headers)
    return False


def _read_json(handler):
    try:
        size = int(handler.headers.get("Content-Length") or 0)
        if "application/json" not in (handler.headers.get("Content-Type") or "").lower() or not 0 < size <= MAX_BODY:
            return None
        body = json.loads(handler.rfile.read(size))
        return body if isinstance(body, dict) else None
    except (ValueError, TypeError, OSError):
        return None


def _cookie_value(headers):
    for part in (headers.get("Cookie") or "").split(";"):
        name, _, value = part.strip().partition("=")
        if name == auth.SESSION_COOKIE:
            return value
    return ""


def presented_token(headers, cfg):
    """(token, kind): the cookie of the browser, or a Bearer token / X-Monitor-Session header of a script (only while auth.allow_bearer is on)."""
    if cfg["allow_bearer"]:
        bearer = headers.get("Authorization") or ""
        if bearer.lower().startswith("bearer ") and bearer[7:].strip().startswith(auth.TOKEN_PREFIX):
            return bearer[7:].strip(), "bearer"
        if (headers.get("X-Monitor-Session") or "").strip():
            return headers.get("X-Monitor-Session").strip(), "bearer"
    return _cookie_value(headers), "cookie"


def session_cookie(token, cfg, clear=False):
    base = f"{auth.SESSION_COOKIE}={'' if clear else token}; Path=/; HttpOnly; SameSite=Strict"
    base += "; Max-Age=0" if clear else f"; Max-Age={cfg['session_hours'] * 3600}"
    return base + ("; Secure" if localguard.STATE["secure"] else "")


def _users_exist(storage):
    now = time.time()
    if now - _cache["at"] > 1.0:
        _cache["exist"], _cache["at"] = auth.users_exist(storage), now
    return _cache["exist"]


def forget_cache():
    _cache["at"] = 0.0


def _address(handler):
    return localguard.client_key(handler.client_address, handler.headers)


USER_HEADER = "X-Monitor-User"       # the supervisor tells the monitor of an account who is acting (the child trusts it only when it is an account child)
ACCOUNT_HEADER = "X-Monitor-Account"      # ... and for which account it resolved the request: the child refuses a user that was resolved for another account
TEAM_HEADER = "X-Monitor-Team"      # "off": the supervisor says the team mode is off (believed only behind child_gate, which checks its key)
CONTEXT_HEADER = "X-Monitor-Context"      # who acts, with which role and for which account, SIGNED by the supervisor with the key it gave to that account process
CONTEXT_WINDOW = 30                        # seconds a signed context is good for: a copy of one is no use a moment later
OWN_ACCOUNT = {"id": ""}      # set by accounts/account_child.py: the account this process is the monitor of


def _b64(raw):
    import base64
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def sign_context(key, context, account, now=None):
    """The value of the header CONTEXT_HEADER for one request: the user, the role and the accounts of a session, for `account`, with the time, signed with `key` (HMAC-SHA256). Never a password or a token."""
    claims = {"u": context["user"], "r": context["role"], "c": context.get("accounts"), "a": account, "t": int(time.time() if now is None else now)}
    from github_actions_monitor.app import toolconfig
    from github_actions_monitor.security import viewer_privacy
    if context.get("hide") is True or (context["role"] == viewer_privacy.ROLE and viewer_privacy.enabled(toolconfig.raw_config())):      # the team says this viewer does not see the private repositories (auth.hide_private_from_viewers): the monitor of the account is told, signed
        claims["h"] = 1
    body = _b64(json.dumps(claims, separators=(",", ":")).encode("utf-8"))
    return body + "." + _b64(hmac.new(key.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest())


def read_context(key, value, account, now=None):
    """The session context a header carries ({"user", "role", "accounts", "csrf"}), or None when the key is missing, the signature is not good, it was made for another account, or it is older than
    CONTEXT_WINDOW seconds (or from the future). Nothing here raises."""
    import base64
    if not key or not isinstance(value, str) or value.count(".") != 1 or len(value) > 2000 or not value.isascii():
        return None
    body, mac = value.split(".")
    expected = _b64(hmac.new(key.encode("utf-8"), body.encode("ascii"), hashlib.sha256).digest())
    if not hmac.compare_digest(mac.encode("ascii"), expected.encode("ascii")):
        return None
    try:
        data = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        moment, who, role = int(data["t"]), data["u"], data["r"]
    except (ValueError, KeyError, TypeError):
        return None
    now = time.time() if now is None else now
    accounts_of = data.get("c")
    if data.get("a") != account or not isinstance(who, str) or role not in auth.RANK or not -5 <= now - moment <= CONTEXT_WINDOW or not (accounts_of is None or isinstance(accounts_of, list)):
        return None
    context = {"user": who, "role": role, "accounts": accounts_of, "csrf": ""}
    if data.get("h") == 1:
        context["hide"] = True
    return context


def revalidate(handler, config, path="/"):
    """True while the session that opened a long connection (a live stream) is still valid and its role still allows the route: the token is looked up again, so a session that was revoked, expired or
    whose user was removed or deactivated ends the stream at the next look. In the individual mode, or when nobody has been created yet, there is nothing to revoke (True)."""
    cfg = auth.settings(config)
    if os.environ.get(CHILD_ENV) or not cfg["enabled"]:
        return True
    storage = auth.get_storage(config)
    if not _users_exist(storage):
        return True
    token, _kind = presented_token(handler.headers, cfg)
    context = auth.find_session(storage, token) if token else None
    if context is None:
        auth.audit(cfg, "stream_closed", address=_address(handler), path=path, result="denied", code="session_gone")
        return False
    needed = auth.required_role("GET", path)
    if needed is not None and not auth.allows(context["role"], needed):
        auth.audit(cfg, "stream_closed", context["user"], context["role"], _address(handler), path, "denied", "forbidden_role")
        return False
    return True


def acting_user(handler):
    """The name of the person behind a request ('' in the individual mode): the session of the gate, or the header the supervisor adds for an account child."""
    context = getattr(handler, "auth_user", None)
    if context:
        return context["user"]
    if os.environ.get(CHILD_ENV):
        return auth.clean_username(handler.headers.get(USER_HEADER))
    return ""


def visible_accounts(handler, ids):
    """The account ids this request may see: all of them without a session (individual mode) or for an admin, else only the ones assigned to the user."""
    context = getattr(handler, "auth_user", None)
    if not context:
        return list(ids)
    return [i for i in ids if auth.can_see_account(context["accounts"], i)]


def requested_account(handler):
    """The account a request is judged for. The supervisor resolves it ONCE (`handler.resolved_account`, the very account it then serves); without a supervisor it is read the same way
    (accounts.asked_account) and, when none is asked, it is the default one. A request that repeats `account` is ambiguous: it is judged for no account (None) and refused."""
    resolved = getattr(handler, "resolved_account", None)
    if resolved:
        return resolved
    from github_actions_monitor.accounts import accounts
    asked, repeated = accounts.asked_account(handler.path, handler.headers)
    return None if repeated else (asked or "default")


def active(config, lite=False):
    """True when requests must carry a session: team mode on, not lite, not an account child, and at least one user exists."""
    if lite or os.environ.get(CHILD_ENV):
        return False
    cfg = auth.settings(config)
    return cfg["enabled"] and _users_exist(auth.get_storage(config))


def at_this_computer(handler):
    """True when the request really comes from a person at this computer (see localguard.is_this_computer), also through the second local port."""
    door = bool(getattr(handler, "local_door", False) is True or getattr(handler, "door", False) is True)
    return localguard.is_this_computer(handler.client_address, handler.headers, door=door)


def child_gate(handler):
    """The monitor of one account answers only to its supervisor: every request must carry the key the supervisor gave this process when it started it. Anybody else who reaches
    the port of the child (another user of the machine) gets a 403 and never reaches the data, whatever the team mode says. No key in the environment = nothing is answered."""
    key = envguard.get(SUPERVISOR_KEY_ENV)
    given = handler.headers.get(SUPERVISOR_KEY_HEADER) or ""
    if key and isinstance(given, str) and hmac.compare_digest(key.encode(), given.encode()):
        user = handler.headers.get(USER_HEADER)
        resolved = handler.headers.get(ACCOUNT_HEADER) or ""
        if user and OWN_ACCOUNT["id"] and resolved != OWN_ACCOUNT["id"]:      # defence in depth: a user the supervisor resolved for another account never reaches the data of this one
            return fail(handler, "account_scope", 403)
        context = read_context(key, handler.headers.get(CONTEXT_HEADER), OWN_ACCOUNT["id"] or resolved)
        if user:      # the supervisor says a person acts: it also says, signed, with which role (the log of actions and /api/v1/me are decided by it). Without a good signed context nobody is believed.
            if context is None or context["user"] != auth.clean_username(user):
                return fail(handler, "forbidden_role", 403)
            handler.auth_user = context
        return True
    return fail(handler, "supervisor_only", 403)


def gate(handler, config, lite=False):
    """True = the request goes on. False = it has been answered (401, 403, 429, a redirect, or an endpoint of /api/auth)."""
    if lite:
        return True
    if os.environ.get(CHILD_ENV):
        return child_gate(handler)
    cfg = auth.settings(config)
    path = handler.path.split("?")[0]
    method = handler.command
    if path == "/login" or path.startswith("/api/auth/"):
        return _endpoint(handler, config, cfg, method, path)
    if not cfg["enabled"]:
        return True
    storage = auth.get_storage(config)
    needed = auth.required_role(method, path)
    if not _users_exist(storage):
        # nobody has been created yet: the person at this computer works as in the individual mode (and creates the first administrator); anybody else is kept out of everything
        # that is not public until that administrator exists, so turning the team mode on in the network mode never leaves the monitor open to the network
        if needed is None or at_this_computer(handler):
            return True
        auth.audit(cfg, "denied", address=_address(handler), path=path, result="denied", code="bootstrap_required")
        return fail(handler, "bootstrap_required", 403)
    if needed is None:
        return True
    is_page = method == "GET" and (path in ("/", "/index.html") or re.fullmatch(r"/screen/[a-z0-9_-]{1,20}/?|/g/[a-z0-9_-]{1,40}/?", path) is not None)
    token, kind = presented_token(handler.headers, cfg)
    context = auth.find_session(storage, token) if token else None
    if context is None:
        auth.audit(cfg, "denied", address=_address(handler), path=path, result="denied", code="auth_required")
        if is_page and "text/html" in (handler.headers.get("Accept") or "text/html"):
            _send(handler, None, 302, {"Location": "/login"}, text="")
            return False
        return fail(handler, "auth_required", 401)
    if not auth.allows(context["role"], needed):
        auth.audit(cfg, "denied", context["user"], context["role"], _address(handler), path, "denied", "forbidden_role")
        return fail(handler, "forbidden_role", 403)
    listing = path == "/api/accounts" or re.fullmatch(r"/api/accounts/[^/]+/(status|credential)", path) is not None      # the only three routes the supervisor filters by user itself; any other path is judged like every route
    wanted = requested_account(handler)
    if wanted is None:
        return fail(handler, "account_repeated", 400)
    if not listing and not path.startswith("/api/auth/") and not auth.can_see_account(context["accounts"], wanted):
        auth.audit(cfg, "denied", context["user"], context["role"], _address(handler), path, "denied", "account_scope")
        return fail(handler, "account_scope", 403)
    if method not in ("GET", "HEAD") and kind == "cookie" and not hmac.compare_digest((handler.headers.get("X-CSRF-Token") or "").encode(), context["csrf"].encode()):
        auth.audit(cfg, "denied", context["user"], context["role"], _address(handler), path, "denied", "csrf")
        return fail(handler, "csrf", 403)
    handler.auth_user = context
    return True


def _me(handler, config, cfg):
    storage = auth.get_storage(config)
    exist = _users_exist(storage) if cfg["enabled"] else False
    base = {"enabled": cfg["enabled"], "mode": "team" if (cfg["enabled"] and exist) else "individual", "authenticated": False, "bootstrap": bool(cfg["enabled"] and not exist)}
    token, _ = presented_token(handler.headers, cfg)
    context = auth.find_session(storage, token) if (token and cfg["enabled"]) else None
    if context:
        base.update({"authenticated": True, "user": context["user"], "role": context["role"], "accounts": context["accounts"], "csrf": context["csrf"]})
    _send(handler, base)


def _endpoint(handler, config, cfg, method, path):
    door = bool(getattr(handler, "local_door", False) is True or getattr(handler, "door", False) is True)      # the second local port is plain HTTP and has its own names
    if not localguard.local_request_ok(handler.headers, handler.server.server_address[1], door=door):
        return fail(handler, "forbidden", 403)      # one check, before any answer: a page on another name learns nothing, not even that a monitor is here
    if path == "/login":
        if method != "GET":
            return fail(handler, "not_found", 404)
        _send(handler, None, 200, {"Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY"}, text=login_page(config), kind="text/html; charset=utf-8")
        return False
    if path == "/api/auth/me" and method == "GET":
        _me(handler, config, cfg)
        return False
    if not cfg["enabled"]:
        return fail(handler, "auth_disabled", 404)
    storage = auth.get_storage(config)
    address = _address(handler)
    if method == "GET":
        if path in ("/api/auth/users", "/api/auth/audit"):
            context = _require(handler, storage, cfg, "admin")
            if context is None:
                return False
            _send(handler, {"users": auth.list_users(storage)} if path.endswith("users") else {"audit": auth.read_audit()})
            return False
        if path in ("/api/auth/me/notify", "/api/auth/notify"):      # the notification preferences: your own, or (admin) everybody's, never a secret
            from github_actions_monitor.integrations import dispatcher
            context = _require(handler, storage, cfg, "admin" if path == "/api/auth/notify" else "viewer")
            if context is None:
                return False
            if path == "/api/auth/notify":
                _send(handler, {"users": {name: dispatcher.get_prefs(storage, name) for name in sorted(storage.list_records("users"))}})
            else:
                _send(handler, {"prefs": dispatcher.get_prefs(storage, context["user"]), "enabled": dispatcher.settings(config)["enabled"],
                                "unseen": sum(len(dispatcher.pending(storage, a, context["user"])) for a in storage.list_accounts())})
            return False
        if path == "/api/auth/me/view":      # the order of the lists of the page that this user chose (ui/ordering.py)
            from github_actions_monitor.ui import ordering
            context = _require(handler, storage, cfg, "viewer")
            if context is None:
                return False
            _send(handler, {"view": ordering.get_view(storage, context["user"])})
            return False
        return fail(handler, "not_found", 404)
    if method != "POST":
        return fail(handler, "not_found", 404)
    if localguard.over_rate("auth", address, 60):
        return fail(handler, "rate", 429)
    body = _read_json(handler)
    if body is None:
        return fail(handler, "request", 400)
    if path == "/api/auth/bootstrap":
        return _bootstrap(handler, storage, cfg, body, address)
    if path == "/api/auth/login":
        return _login(handler, storage, cfg, body, address)
    if path == "/api/auth/logout":
        token, _ = presented_token(handler.headers, cfg)
        context = auth.find_session(storage, token) if token else None
        auth.end_session(storage, token)
        auth.audit(cfg, "logout", (context or {}).get("user", ""), (context or {}).get("role", ""), address, path)
        _send(handler, {"ok": True}, headers={"Set-Cookie": session_cookie("", cfg, clear=True)})
        return False
    context = _require(handler, storage, cfg, "viewer", csrf=True)
    if context is None:
        return False
    if path == "/api/auth/password":
        token, _ = presented_token(handler.headers, cfg)
        code = auth.change_own_password(storage, context["user"], body.get("current"), body.get("new"), cfg, keep_token=token, local=at_this_computer(handler))
        auth.audit(cfg, "password", context["user"], context["role"], address, path, "ok" if not code else "denied", code)
        if code:
            return fail(handler, code, {"invalid_credentials": 403, "locked": 429}.get(code, 400))
        _send(handler, {"ok": True})
        return False
    if path.startswith("/api/auth/me/notify"):
        return _notify(handler, storage, cfg, config, context, body, path, address)
    if path == "/api/auth/me/view":
        from github_actions_monitor.ui import ordering
        view, code = ordering.set_view(storage, context["user"], body)
        if code:
            return fail(handler, code, 404 if code == "user_unknown" else 400)
        _send(handler, {"ok": True, "view": view})
        return False
    if path.startswith("/api/auth/users"):
        if context["role"] != "admin":
            auth.audit(cfg, "denied", context["user"], context["role"], address, path, "denied", "forbidden_role")
            return fail(handler, "forbidden_role", 403)
        return _users(handler, storage, cfg, context, body, path, address)
    return fail(handler, "not_found", 404)


def _require(handler, storage, cfg, role, csrf=False):
    """The context of a valid session with at least `role` (answers 401/403 and returns None otherwise)."""
    token, kind = presented_token(handler.headers, cfg)
    context = auth.find_session(storage, token) if token else None
    if context is None:
        fail(handler, "auth_required", 401)
        return None
    if not auth.allows(context["role"], role):
        auth.audit(cfg, "denied", context["user"], context["role"], _address(handler), handler.path, "denied", "forbidden_role")
        fail(handler, "forbidden_role", 403)
        return None
    if csrf and kind == "cookie" and not hmac.compare_digest((handler.headers.get("X-CSRF-Token") or "").encode(), context["csrf"].encode()):
        fail(handler, "csrf", 403)
        return None
    return context


def _bootstrap(handler, storage, cfg, body, address):
    if _users_exist(storage):
        return fail(handler, "bootstrap_closed", 409)
    if not at_this_computer(handler):
        auth.audit(cfg, "bootstrap", address=address, result="denied", code="bootstrap_local_only")
        return fail(handler, "bootstrap_local_only", 403)
    user, code = auth.bootstrap_admin(storage, body.get("username"), body.get("password"), cfg["min_length"])
    forget_cache()
    auth.audit(cfg, "bootstrap", (user or {}).get("username", ""), "admin" if user else "", address, handler.path, "ok" if user else "denied", code)
    if code:
        return fail(handler, code, 409 if code == "bootstrap_closed" else 400)
    _send(handler, {"ok": True, "user": user})
    return False


def _login(handler, storage, cfg, body, address):
    kind = "bearer" if body.get("client") == "api" else "cookie"
    if kind == "bearer" and not cfg["allow_bearer"]:
        return fail(handler, "bearer_off", 403)
    here = at_this_computer(handler)      # the person at the computer of the monitor is not locked out by anybody's wrong passwords, and theirs lock nobody
    if not here and localguard.is_locked(address):
        return fail(handler, "locked", 429)
    if not _users_exist(storage):
        return fail(handler, "invalid_credentials", 401)
    session, code = auth.login(storage, body.get("username"), body.get("password"), cfg, kind, local=here)
    name = auth.clean_username(body.get("username"))
    if session is None:
        if code == "invalid_credentials" and not here:
            localguard.note_failure(address, max(cfg["max_failed_logins"] * 4, 20))
        auth.audit(cfg, "login", name, "", address, handler.path, "locked" if code == "locked" else "denied", code)
        headers = {"Retry-After": str(auth.locked_for(storage, name))} if code == "locked" else None
        return fail(handler, code, 429 if code == "locked" else 401, headers)
    auth.audit(cfg, "login", session["user"], session["role"], address, handler.path, "ok", kind)
    answer = {"ok": True, "user": session["user"], "role": session["role"], "csrf": session["csrf"], "expires": session["expires"]}
    headers = {}
    if kind == "bearer":
        answer["token"] = session["token"]
    else:
        headers["Set-Cookie"] = session_cookie(session["token"], cfg)
    _send(handler, answer, headers=headers)
    return False


def _notify(handler, storage, cfg, config, context, body, path, address):
    """POST /api/auth/me/notify (save your preferences), /api/auth/me/notify/seen (you have seen your alerts: the digests drop them), /api/auth/me/notify/test (a test message to your channels)."""
    from github_actions_monitor.integrations import channels, dispatcher
    sub = path[len("/api/auth/me/notify"):].strip("/")
    user = context["user"]
    if sub == "":
        prefs, code = dispatcher.set_prefs(storage, user, body)
        auth.audit(cfg, "notify_prefs", user, context["role"], address, path, "denied" if code else "ok", code)
        if code:
            return fail(handler, code, 404 if code == "user_unknown" else 400)
        _send(handler, {"ok": True, "prefs": prefs})
    elif sub == "seen":
        _send(handler, {"ok": True, "dropped": dispatcher.mark_seen(storage, user)})
    elif sub == "test":
        prefs = dispatcher.get_prefs(storage, user)
        if not prefs["channels"]:
            return fail(handler, "no_channel", 400)
        server = channels.server_settings(config)
        notify = config.get("notify") if isinstance(config.get("notify"), dict) else {}
        if not dispatcher._reserve(user, dispatcher.settings(config)["max_per_hour"]):      # a test message counts against the hourly limit of the user, like any other
            dispatcher._count([], 1)
            return fail(handler, "rate", 429)
        results = dispatcher._send(user, prefs, dispatcher.message_of({"repo": "Monitor", "text": i18n.t("evt.test"), "level": "info"}), server, notify.get("allow_private_targets") is True,
                                   (config.get("network") or {}).get("use_proxy") is True if isinstance(config.get("network"), dict) else False)
        _send(handler, {"ok": all(r["ok"] for r in results), "results": results})
    else:
        return fail(handler, "not_found", 404)
    return False


def _users(handler, storage, cfg, context, body, path, address):
    sub = path[len("/api/auth/users"):].strip("/")
    minimum = cfg["min_length"]
    result, code, action = None, "", sub or "create"
    if sub == "":
        result, code = auth.create_user(storage, body.get("username"), body.get("password"), body.get("role", "viewer"), body.get("accounts"), minimum)
    elif sub == "update":
        if body.get("username") == context["user"] and (body.get("active") is False or body.get("role") not in (None, context["role"])):
            code = "last_admin"      # nobody takes their own admin away: another admin does it
        else:
            result, code = auth.update_user(storage, body.get("username"), body.get("role"), body.get("active"), body.get("accounts"), body.get("password"), minimum)
    elif sub == "delete":
        code = "last_admin" if body.get("username") == context["user"] else auth.delete_user(storage, body.get("username"))
    elif sub == "revoke":
        name = auth.clean_username(body.get("username"))
        if not name or storage.get_record("users", name) is None:
            code = "user_unknown"
        else:
            result = {"revoked": auth.revoke_sessions(storage, name)}
    else:
        return fail(handler, "not_found", 404)
    forget_cache()
    auth.audit(cfg, "user_" + action, context["user"], context["role"], address, path, "denied" if code else "ok", code)
    if code:
        return fail(handler, code, 404 if code == "user_unknown" else 409 if code in ("user_exists", "last_admin") else 400)
    _send(handler, {"ok": True, "user": result} if sub in ("", "update") else {"ok": True, **(result or {})})
    return False


def login_page(config=None):
    """The sign-in page: plain HTML and a few lines of script, texts in the language of the page (the eight languages of the product). It wears the theme chosen in Settings (`ui.theme`): light or dark
    when one of them is chosen, one of the sixteen themes of the main page, or the one of the computer (auto)."""
    from github_actions_monitor.app import screens
    chosen = screens.global_theme(config)
    studio = chosen in screens.STUDIO_THEMES
    root_attr = ' data-theme="%s"%s' % (chosen, ' data-studio="1"' if studio else "") if chosen != "auto" else ""
    theme_css = screens.theme_css() + "\n:root[data-studio]{--fg:var(--text);--card:var(--panel)}" if studio else ""
    t = i18n.t
    texts = {k: t("auth." + k) for k in ("title", "user", "password", "sign_in", "bootstrap_note", "create_admin", "wrong", "locked", "failed", "rate", "pw_show", "pw_hide")}
    from html import escape
    e = {k: escape(v, quote=True) for k, v in texts.items()}
    texts_json = json.dumps(texts).replace("</", "<\\/")
    return f"""<!doctype html>
<html lang="{escape(i18n.language())}"{root_attr}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e['title']}</title>
<style>
:root{{--bg:#0f1720;--fg:#e6edf3;--card:#17212b;--line:#2c3b4a;--acc:#3fb950;--bad:#f85149}}
@media (prefers-color-scheme:light){{:root:not([data-theme]){{--bg:#f4f6f8;--fg:#1b2733;--card:#fff;--line:#c9d3dc;--acc:#1a7f37;--bad:#cf222e}}}}
:root[data-theme=light]{{--bg:#f4f6f8;--fg:#1b2733;--card:#fff;--line:#c9d3dc;--acc:#1a7f37;--bad:#cf222e}}
:root[data-theme=dark]{{--bg:#0f1720;--fg:#e6edf3;--card:#17212b;--line:#2c3b4a;--acc:#3fb950;--bad:#f85149}}
{theme_css}
body{{margin:0;min-height:100vh;display:grid;place-items:center;background:var(--bg);color:var(--fg);font:16px system-ui,sans-serif}}
form{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:24px;width:min(340px,86vw);display:grid;gap:12px}}
h1{{font-size:18px;margin:0}}label{{display:grid;gap:4px;font-size:14px}}
.pw{{display:flex;gap:6px}}.pw input{{flex:1;min-width:0}}#eye{{padding:9px;min-width:42px;background:transparent;border:1px solid var(--line);color:inherit}}
input{{padding:9px;border:1px solid var(--line);border-radius:6px;background:transparent;color:inherit;font:inherit}}
button{{padding:10px;border:0;border-radius:6px;background:var(--acc);color:var(--on,#fff);font:inherit;cursor:pointer}}
#msg{{min-height:1.2em;font-size:14px;color:var(--bad)}}#note{{font-size:13px;opacity:.8}}
</style></head><body>
<form id="f" autocomplete="on"><h1>{e['title']}</h1><div id="note" hidden>{e['bootstrap_note']}</div>
<label>{e['user']}<input id="u" name="username" autocomplete="username" required maxlength="40"></label>
<label>{e['password']}<span class="pw"><input id="p" name="password" type="password" autocomplete="current-password" required maxlength="200"><button id="eye" type="button" aria-pressed="false" aria-label="{e['pw_show']}" title="{e['pw_show']}">&#128065;</button></span></label>
<div id="msg" role="alert"></div><button id="b" type="submit">{e['sign_in']}</button></form>
<script>
const T={texts_json};
const f=document.getElementById('f'),m=document.getElementById('msg');let boot=false;
const eye=document.getElementById('eye');eye.onclick=()=>{{const p=document.getElementById('p'),on=p.type==='password';p.type=on?'text':'password';const l=on?T.pw_hide:T.pw_show;eye.setAttribute('aria-label',l);eye.title=l;eye.setAttribute('aria-pressed',on?'true':'false');eye.innerHTML=on?'&#128584;':'&#128065;'}};
fetch('/api/auth/me',{{credentials:'same-origin'}}).then(r=>r.json()).then(s=>{{if(s.authenticated){{location.href='/';return}}
 boot=!!s.bootstrap;if(boot){{document.getElementById('note').hidden=false;document.getElementById('b').textContent=T.create_admin;document.getElementById('p').autocomplete='new-password'}}}}).catch(()=>{{}});
f.addEventListener('submit',async ev=>{{ev.preventDefault();m.textContent='';
 const body=JSON.stringify({{username:f.u.value,password:f.p.value,client:'web'}});
 const send=(url)=>fetch(url,{{method:'POST',credentials:'same-origin',headers:{{'Content-Type':'application/json'}},body}});
 try{{let r=await send(boot?'/api/auth/bootstrap':'/api/auth/login');
  if(boot&&r.ok)r=await send('/api/auth/login');
  if(r.ok){{location.href='/';return}}
  const j=await r.json().catch(()=>({{}}));m.textContent=r.status===429?(j.code==='rate'?T.rate:T.locked):(j.code==='invalid_credentials'?T.wrong:T.failed+(j.code?' ('+j.code+')':''))}}
 catch(x){{m.textContent=T.failed}}}});
</script></body></html>"""
