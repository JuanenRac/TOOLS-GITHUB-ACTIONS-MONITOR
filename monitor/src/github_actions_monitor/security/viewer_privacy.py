# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A user who only looks does not see the private repositories (`auth.hide_private_from_viewers`, off by default).

The names of a repository leave the monitor by dozens of routes (data, traffic, sentinels, the live flow, screens, reports, the PDF, the versioned API, the streams). Filtering each
route would leave the one that is forgotten, so the filter sits in ONE place: between the handler and the socket, for every answer of a request made by a `viewer`.

What it does, in this order:
  1. a request that NAMES a hidden repository (in the address after the route, or in its query) is answered 404 before anything is read;
  2. a JSON answer loses every list item and every entry whose repository field (`repo`, `repository`, `name`, `full_name`...) is a hidden one;
  3. whatever text still holds the name of a hidden repository (in a key, in a sentence, in a log line, in a header such as the file name of a download) gets a neutral alias, `private-xxxx`,
     the same for the same repository and not derived from anything but the name;
  4. a frame of a live stream that mentions a hidden repository is dropped whole;
  5. an answer that cannot be filtered (a PDF, a binary of an unknown kind) is refused 403, never sent.

A repository whose visibility was never read counts as private (the same rule as the screens). Standard library only.
"""
import gzip
import hashlib
import hmac
import secrets
import json
import re
from urllib.parse import unquote

KEY = "auth.hide_private_from_viewers"
ROLE = "viewer"
ALIAS = "private-"
#: the fields of a record that say which repository it is about
REPO_FIELDS = ("repo", "repository", "repo_name", "full_name", "fullName", "nameWithOwner", "name", "slug", "project")
#: answers that may go as they are because they hold no name (the logo of the organization, the icons of the app) and fonts/images of the page itself
PASS_THROUGH = ("/api/screens/logo", "/pwa/icon-192.png", "/pwa/icon-512.png")
TEXT_KINDS = ("text/", "application/json", "application/javascript", "application/xml", "application/manifest+json", "image/svg+xml", "application/x-ndjson", "application/ld+json")
BLOCKED_BODY = b'{"ok": false, "error": "private_hidden"}'
NOT_FOUND_BODY = b'{"ok": false, "error": "not_found"}'


def enabled(config):
    """True only for a real `true` (the conservative reading of every switch)."""
    section = config.get("auth") if isinstance(config, dict) and isinstance(config.get("auth"), dict) else {}
    return section.get("hide_private_from_viewers") is True


def applies(handler, config):
    """True when the answers of this request must be filtered: a viewer, and the setting on. A session that the supervisor of the accounts vouched for carries the setting itself."""
    context = getattr(handler, "auth_user", None)
    if not isinstance(context, dict) or context.get("role") != ROLE:
        return False
    return context["hide"] is True if "hide" in context else enabled(config)


ALIAS_KEY_FILE = "viewer_alias.key"
_ALIAS_KEY = {}


def alias_key():
    """The secret of the installation behind the aliases: made once, kept in the data folder. When it cannot be kept, one for this run."""
    from github_actions_monitor.security import private_io
    from github_actions_monitor.util import paths
    where = paths.folder("data") / ALIAS_KEY_FILE
    held = _ALIAS_KEY.get(str(where))
    if held:
        return held
    try:
        text = where.read_text(encoding="ascii").strip()
    except (OSError, ValueError):
        text = ""
    if len(text) != 64:
        text = secrets.token_hex(32)
        try:
            private_io.private_dir(where.parent)
            private_io.write_private(where, text + "\n")
        except OSError:
            pass
    _ALIAS_KEY[str(where)] = text
    return text


def alias(name):
    return ALIAS + hmac.new(alias_key().encode("ascii"), name.lower().encode("utf-8"), hashlib.sha256).hexdigest()[:6]


class Hider:
    """The rules for one set of hidden repository names."""

    def __init__(self, names):
        self.names = sorted({n for n in names if isinstance(n, str) and n}, key=lambda n: (-len(n), n))
        self.lower = {n.lower(): n for n in self.names}
        self.pattern = re.compile(r"(?<![A-Za-z0-9_-])(" + "|".join(re.escape(n) for n in self.names) + r")(?![A-Za-z0-9_-])", re.IGNORECASE) if self.names else None

    def __bool__(self):
        return bool(self.names)

    def is_hidden(self, text):
        """True when the text is, or ends in, the name of a hidden repository (`name` or `owner/name`)."""
        if not isinstance(text, str):
            return False
        tail = text.strip().rsplit("/", 1)[-1].lower()
        return tail in self.lower

    def mentions(self, text):
        return bool(self.pattern and isinstance(text, str) and self.pattern.search(text))

    def scrub_text(self, text):
        if not self.pattern or not isinstance(text, str):
            return text
        return self.pattern.sub(lambda m: alias(m.group(1)), text)

    def about_hidden(self, item):
        """A record that is about a hidden repository: a field of the repository holds its name."""
        return isinstance(item, dict) and any(self.is_hidden(item.get(field)) for field in REPO_FIELDS)

    def clean(self, value):
        """The JSON value without the records about a hidden repository, and with the alias for any name left in text (keys included)."""
        if isinstance(value, dict):
            if self.about_hidden(value):
                return {}      # only the top of an answer gets here: a record about a hidden repository is empty
            out = {}
            for key, item in value.items():
                if isinstance(key, str) and self.is_hidden(key):
                    continue      # a map {"name": ...} or {"owner/name": ...}: the entry of a hidden repository is not there
                if self.about_hidden(item):
                    continue
                out[self.scrub_text(key) if isinstance(key, str) else key] = self.clean(item)
            return out
        if isinstance(value, list):
            return self._clean_list(value)
        return self.scrub_text(value)

    def _clean_list(self, items):
        out = []
        for item in items:
            if (isinstance(item, dict) and self.about_hidden(item)) or (isinstance(item, str) and self.is_hidden(item)):
                continue
            out.append(self.clean(item))
        return out

    def filter_json(self, raw):
        """The bytes of a JSON answer, filtered; text that is not JSON is scrubbed as text."""
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self.filter_text(raw)
        return json.dumps(self.clean(data)).encode("utf-8")

    def filter_text(self, raw):
        return self.scrub_text(raw.decode("utf-8", "replace")).encode("utf-8")

    def frame(self, text):
        """What goes out of a frame of a live stream: the frame itself, or None when it is about a hidden repository (it is not sent at all)."""
        return None if self.mentions(text) else text

    def unname(self, path):
        """The address with every part that names a hidden repository replaced by a name no repository has, so the answer is the very one of a repository that does not exist."""
        route, mark, query = path.partition("?")
        nobody = "unknown-" + secrets.token_hex(8)
        shown = [nobody if n > 2 and self.mentions(unquote(p)) else p for n, p in enumerate(route.split("/"))]
        pairs = []
        for pair in query.split("&"):
            key, equals, _value = pair.partition("=")
            if self.mentions(unquote(pair.replace("+", " "))):
                pair = (nobody if self.mentions(unquote(key.replace("+", " "))) else key) + (equals + nobody if equals else "")
            pairs.append(pair)
        return "/".join(shown) + mark + "&".join(pairs)

    def names_request(self, path):
        """True when the address NAMES a hidden repository after the first two parts of the route (`/api/<thing>/<repo>`) or anywhere in its query (`?repo=<name>`)."""
        route, _, query = path.partition("?")
        parts = [unquote(p) for p in route.split("/") if p]
        tail = "/".join(parts[2:])
        return self.mentions(tail) or self.mentions(unquote(query.replace("+", " ")))


def kind_of(headers):
    for name, value in headers:
        if name.lower() == "content-type":
            return value.split(";")[0].strip().lower()
    return ""


class Gate:
    """Stands in for `wfile` of one request: it holds the head of the answer, decides, and lets out only what was filtered."""

    def __init__(self, raw, hider, path):
        self.raw, self.hider, self.path = raw, hider, path.split("?")[0]
        self.head = b""
        self.status = b""
        self.headers = []
        self.mode = None      # None (head not complete), "text", "stream", "pass", "drop"
        self.body = bytearray()
        self.closed = False

    # -- what the handler calls ------------------------------------------------------------------------------------------------------------------------------------------
    def write(self, data):
        data = bytes(data)
        if self.mode is None:
            self.head += data
            if b"\r\n\r\n" not in self.head:
                return len(data)
            head, _, rest = self.head.partition(b"\r\n\r\n")
            self.parse(head)
            self.head = b""
            self.decide()
            if rest:
                self.take(rest)
            return len(data)
        self.take(data)
        return len(data)

    def flush(self):
        if self.mode in ("stream", "pass"):
            self.raw.flush()

    def writelines(self, lines):
        for line in lines:
            self.write(line)

    def __getattr__(self, name):
        return getattr(self.raw, name)

    # -- the parts ---------------------------------------------------------------------------------------------------------------------------------------------------------
    def parse(self, head):
        lines = head.split(b"\r\n")
        self.status = lines[0]
        for line in lines[1:]:
            name, _, value = line.partition(b":")
            self.headers.append((name.decode("latin-1").strip(), value.decode("latin-1").strip()))

    def code(self):
        try:
            return int(self.status.split()[1])
        except (IndexError, ValueError):
            return 0

    def decide(self):
        kind = kind_of(self.headers)
        if self.code() in (204, 304) or self.code() < 200:
            self.mode = "pass"      # no body: only the head, which is scrubbed when it goes out
        elif kind == "text/event-stream":
            self.mode = "stream"
        elif kind.startswith(TEXT_KINDS):
            self.mode = "text"
        elif self.path in PASS_THROUGH and kind.startswith("image/"):
            self.mode = "pass"
        else:
            self.mode = "drop"      # a binary the filter cannot read (a PDF, a download): refused
        if self.mode in ("stream", "pass"):
            self.emit_head(self.headers, self.status)
        if self.mode == "drop":
            self.emit_head([("Content-Type", "application/json; charset=utf-8"), ("Content-Length", str(len(BLOCKED_BODY))), ("Cache-Control", "no-store"), ("Connection", "close")], b"HTTP/1.1 403 Forbidden")
            self.raw.write(BLOCKED_BODY)

    def emit_head(self, headers, status):
        text = status.decode("latin-1") + "\r\n" + "".join(f"{n}: {self.hider.scrub_text(v)}\r\n" for n, v in headers) + "\r\n"
        self.raw.write(text.encode("latin-1", "replace"))

    def take(self, data):
        if self.mode == "text":
            self.body += data
        elif self.mode == "stream":
            text = data.decode("utf-8", "replace")
            shown = self.hider.frame(text)
            if shown is None:
                return      # a frame about a hidden repository is not sent at all
            self.raw.write(data if shown is text else shown.encode("utf-8"))
        elif self.mode == "pass":
            self.raw.write(data)
        # "drop": what the handler goes on writing is thrown away

    def finish(self):
        """Called when the handler is done: a text answer goes out filtered, with its true length."""
        if self.closed:
            return
        self.closed = True
        if self.mode is None and self.head:
            self.raw.write(self.head)      # an incomplete head is not an answer of this server: let it go
            return
        if self.mode != "text":
            return
        headers = [(n, v) for n, v in self.headers if n.lower() not in ("content-length", "content-encoding", "transfer-encoding")]
        encoding = next((v.lower() for n, v in self.headers if n.lower() == "content-encoding"), "")
        body = bytes(self.body)
        if encoding == "gzip":
            try:
                body = gzip.decompress(body)
            except (OSError, EOFError):
                self.emit_head([("Content-Type", "application/json; charset=utf-8"), ("Content-Length", str(len(BLOCKED_BODY))), ("Connection", "close")], b"HTTP/1.1 403 Forbidden")
                self.raw.write(BLOCKED_BODY)
                return
        kind = kind_of(self.headers)
        body = self.hider.filter_json(body) if kind.endswith("json") else self.hider.filter_text(body)
        if encoding == "gzip":
            body = gzip.compress(body, 6, mtime=0)
            headers.append(("Content-Encoding", "gzip"))
        headers.append(("Content-Length", str(len(body))))
        self.emit_head(headers, self.status)
        self.raw.write(body)
        self.raw.flush()


def not_found(handler):
    """The answer of a request that names a hidden repository: the same as for one that does not exist."""
    handler.send_response(404)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(NOT_FOUND_BODY)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(NOT_FOUND_BODY)
