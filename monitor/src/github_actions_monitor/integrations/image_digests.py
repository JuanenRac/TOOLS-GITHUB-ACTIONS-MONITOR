# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Is the digest that pins an image the one it should be? Two optional rules of the workflow linter (both off) that have to read the registry of the image:

  image_index_digest  `image:tag@sha256:...` pins ONE platform of the image (a manifest listed by the index of the tag) instead of the index: the same file fails on another architecture
  image_stale_digest  the tag of `image:tag@sha256:...` points to another image now (the pin is behind), or the registry no longer has that digest

Only four public registries are read (Docker Hub, GHCR, Quay and MCR), anonymously, over https, with a small timeout and a body cap. The reads share the cap and the allowance gate of `action_health.Health`
(`lint.maintenance.max_calls_per_tick`; every request counts, a pull credential asked to the registry too) and the answers are kept for `lint.maintenance.refresh_seconds`; without calls left, without a network or
with an answer that cannot be read nothing is judged. Read only; standard library only; the credential of a pull lives in memory for a few minutes and is never written, logged or reported."""
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from github_actions_monitor.integrations import action_health

RULES = ("image_index_digest", "image_stale_digest")
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}\Z")
NAME_RE = re.compile(r"^[a-z0-9]+(?:[._-][a-z0-9]+)*(?:/[a-z0-9]+(?:[._-][a-z0-9]+)*){0,6}\Z")
TAG_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}\Z")
HOSTS = {"docker.io": "registry-1.docker.io", "index.docker.io": "registry-1.docker.io", "registry-1.docker.io": "registry-1.docker.io", "ghcr.io": "ghcr.io", "quay.io": "quay.io",
         "mcr.microsoft.com": "mcr.microsoft.com"}
REALMS = ("auth.docker.io", "ghcr.io", "quay.io")      # where an anonymous pull credential may be asked for
ACCEPT = ", ".join(("application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json", "application/vnd.oci.image.manifest.v1+json",
                    "application/vnd.docker.distribution.manifest.v2+json"))
MAX_BODY = 1 << 20
TIMEOUT = 10
DEADLINE = 20      # seconds for a whole read: a registry that drips bytes does not hold the run
CREDENTIAL_SECONDS = 240
INDEX_TYPES = ("application/vnd.oci.image.index.v1+json", "application/vnd.docker.distribution.manifest.list.v2+json")


def parse(spec):
    """(host, repository, tag, digest) of an image reference with a digest, or None: no digest, a registry that is not read, a name that does not look like one or a value with an expression."""
    spec = str(spec or "").strip().strip("\"'")
    if not spec or "${{" in spec or " " in spec or "@" not in spec:
        return None
    left, _at, digest = spec.rpartition("@")
    if not DIGEST_RE.match(digest) or not left:
        return None
    first, _slash, rest = left.partition("/")
    if rest and ("." in first or ":" in first or first == "localhost"):
        host, path = first.lower(), rest
    else:
        host, path = "docker.io", left
    path, colon, tag = path.rpartition(":") if ":" in path.rsplit("/", 1)[-1] else (path, "", "")
    if host not in HOSTS or not NAME_RE.match(path) or (colon and not TAG_RE.match(tag)):
        return None
    if HOSTS[host] == "registry-1.docker.io" and "/" not in path:
        path = "library/" + path
    return HOSTS[host], path, tag, digest


class _SameHost(urllib.request.HTTPRedirectHandler):
    """A redirect is followed only to the same host over https: the credential and the verdict never leave it."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        there, here = urllib.parse.urlsplit(newurl), urllib.parse.urlsplit(req.full_url)
        if there.scheme != "https" or there.netloc.lower() != here.netloc.lower():
            raise ValueError("redirect refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _opener():
    return urllib.request.build_opener(_SameHost)


def _body(answer, deadline):
    parts, size = [], 0
    read = getattr(answer, "read1", None) or answer.read
    while size < MAX_BODY:
        if time.monotonic() > deadline:
            raise TimeoutError("the answer took too long")
        piece = read(min(65536, MAX_BODY - size))
        if not piece:
            break
        parts.append(piece)
        size += len(piece)
    return b"".join(parts)


def _fetch(url, headers):
    """(status, headers, body) of one https read; raises on a failure of the network. A 4xx answer is returned, not raised."""
    if urllib.parse.urlsplit(url).scheme != "https":
        raise ValueError("only https")
    request = urllib.request.Request(url, headers={"User-Agent": "github-actions-monitor", **headers})
    deadline = time.monotonic() + DEADLINE
    try:
        with _opener().open(request, timeout=TIMEOUT) as answer:      # noqa: S310 - https only, the host comes from a short list
            return answer.status, {k.lower(): v for k, v in answer.headers.items()}, _body(answer, deadline)
    except urllib.error.HTTPError as error:
        return error.code, {k.lower(): v for k, v in error.headers.items()}, b""


class Images:
    def __init__(self, health, fetch=None):
        self.health, self.fetch = health, fetch or _fetch
        self.cache = {}      # (host, repository, reference) -> (time, answer)
        self.passes = {}      # (host, repository) -> (time, the pull credential)

    def _call(self, url, headers):
        """One request that costs one call of the budget; None when there is no budget left or the read failed."""
        health = self.health
        if health.left < 1:
            return None
        health.left -= 1
        try:
            return self.fetch(url, headers)
        except Exception:      # noqa: BLE001 - no network, a timeout, a refusal: the image is not judged
            return None

    def _credential(self, host, repository, challenge):
        found = dict(re.findall(r'(\w+)="([^"]*)"', challenge or ""))
        realm = found.get("realm", "")
        parts = urllib.parse.urlsplit(realm)
        if parts.scheme != "https" or parts.hostname not in REALMS:
            return None
        query = urllib.parse.urlencode({"service": found.get("service", ""), "scope": f"repository:{repository}:pull"})
        answer = self._call(f"{realm}?{query}", {})
        if not answer or answer[0] != 200:
            return None
        try:
            body = json.loads(answer[2].decode("utf-8", "replace"))
        except ValueError:
            return None
        value = body.get("token") or body.get("access_token") if isinstance(body, dict) else None
        return value if isinstance(value, str) and 0 < len(value) < 8192 else None

    def manifest(self, host, repository, reference):
        """(digest of the bytes, the document or {}) of one manifest, "gone" when the registry says it is not there, None when it could not be read."""
        health = self.health
        key = (host, repository, reference)
        with health.lock:
            kept = self.cache.get(key)
            if kept and health.clock() - kept[0] <= (action_health.FAILURE_PAUSE if kept[1] is None else health.refresh_seconds):
                return kept[1]
            url = f"https://{host}/v2/{repository}/manifests/{reference}"
            headers = {"Accept": ACCEPT}
            held = self.passes.get((host, repository))
            if held and health.clock() - held[0] <= CREDENTIAL_SECONDS:
                headers["Authorization"] = "Bearer " + held[1]
            answer = self._call(url, headers)
            if answer and answer[0] == 401 and "authorization" not in headers:
                value = self._credential(host, repository, answer[1].get("www-authenticate"))
                if value:
                    self.passes[(host, repository)] = (health.clock(), value)
                    answer = self._call(url, {**headers, "Authorization": "Bearer " + value})
            result = None
            if answer and answer[0] in (404,):
                result = "gone"
            elif answer and answer[0] == 200 and len(answer[2]) < MAX_BODY:
                try:
                    document = json.loads(answer[2].decode("utf-8"))
                    result = ("sha256:" + hashlib.sha256(answer[2]).hexdigest(), document if isinstance(document, dict) else {})
                except ValueError:
                    result = None
            if result is None:
                health.missed += 1      # no budget, no network or an answer that cannot be read: not judged
            if result is not None or answer is not None:
                self.cache[key] = (health.clock(), result)
            return result

    def judge(self, parsed):
        """(rule, kind) of one image with a digest, or None."""
        host, repository, tag, digest = parsed
        if tag:
            tagged = self.manifest(host, repository, tag)
            if tagged is None or tagged == "gone":
                return None
            now, document = tagged
            if now == digest:
                return None
            children = [m.get("digest") for m in document.get("manifests", []) if isinstance(m, dict)] if document.get("mediaType") in INDEX_TYPES or "manifests" in document else []
            if digest in children:
                return "image_index_digest", "platform"
        pinned = self.manifest(host, repository, digest)
        if pinned == "gone":
            return "image_stale_digest", "gone"
        if tag and pinned is not None:
            return "image_stale_digest", "moved"
        return None

    def findings(self, spec, on):
        """[(rule, detail, kind)] of one image reference for the rules in `on`."""
        if not on:
            return []
        parsed = parse(spec)
        if not parsed:
            return []
        verdict = self.judge(parsed)
        if verdict and verdict[0] in on:
            return [(verdict[0], spec[:200], verdict[1])]
        return []
