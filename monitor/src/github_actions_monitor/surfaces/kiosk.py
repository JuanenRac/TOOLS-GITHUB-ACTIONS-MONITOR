# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The kiosk profile: the page of the monitor for a TV or a wall, with larger type and, when you ask for it, a high contrast and a rotation through a few tabs. It reuses what the page already
knows (`?screen=`, `?tabs=`, `?rotate=`, `?chrome=0`) and adds two parameters: `kiosk=1` (turn the profile on) and `scale=` (the type size in percent). Everything is opt-in:
`kiosk.enabled` is off by default, and with it off the page ignores `kiosk=1`, so a link copied from somewhere else changes nothing.

The profile reads nothing from GitHub and writes nothing: it only decides how the page looks. The presets are fixed lists of tabs (see PRESETS); the tab ids are the ones of the page.
"""
import json
import re
from urllib.parse import parse_qs, urlencode

from github_actions_monitor.security import viewer_privacy

PRESETS = {"ops": ("now", "al", "charts"), "team": ("al", "team"), "release": ("now", "repos", "rep"), "quiet": ("al",)}
SCALE_RANGE = (100, 400)
ROTATE_RANGE = (5, 600)
SAFE_RANGE = (0, 10)      # percent of each edge that a television may cut (overscan) and the page keeps clear
DEFAULTS = {"enabled": False, "font_scale_percent": 150, "high_contrast": False, "rotate_views": False, "rotate_seconds": 30, "safe_margin_percent": 0, "scale_with_window": False}


def _int(value, low, high, fallback):
    return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else fallback


def settings(raw):
    """The `kiosk` block of the configuration with every value inside its range; a missing or wrong value is the default."""
    block = (raw or {}).get("kiosk") if isinstance(raw, dict) else None
    block = block if isinstance(block, dict) else {}
    return {"enabled": block.get("enabled") is True, "font_scale_percent": _int(block.get("font_scale_percent"), *SCALE_RANGE, DEFAULTS["font_scale_percent"]),
            "high_contrast": block.get("high_contrast") is True, "rotate_views": block.get("rotate_views") is True,
            "rotate_seconds": _int(block.get("rotate_seconds"), *ROTATE_RANGE, DEFAULTS["rotate_seconds"]),
            "safe_margin_percent": _int(block.get("safe_margin_percent"), *SAFE_RANGE, DEFAULTS["safe_margin_percent"]), "scale_with_window": block.get("scale_with_window") is True}


def public(raw):
    """What the page is given: the same values, and the pace at which it asks /api/version to reload itself when the monitor was updated (`screens.version_check_seconds`, shared with the wall screens; 0 = never)."""
    from github_actions_monitor.app import screens
    return {**settings(raw), "version_check_seconds": screens.settings(raw)["version_check_seconds"]}


def clamp_scale(value, fallback=100):
    """The type size of the address (`scale=`) in percent, kept inside the range the setting allows."""
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return fallback
    return max(SCALE_RANGE[0], min(SCALE_RANGE[1], number))


def url(base, preset, raw, account=""):
    """The address of a preset: `<base>/?screen=1&tabs=...&chrome=0&kiosk=1&scale=...` plus `rotate=` when the rotation is on and `contrast=1` when the high contrast is on.
    Raises KeyError for a preset that does not exist."""
    config = settings(raw)
    tabs = PRESETS[preset]
    query = {"screen": 1, "tabs": ",".join(tabs), "chrome": 0, "kiosk": 1, "scale": config["font_scale_percent"]}
    if config["rotate_views"] and len(tabs) > 1:
        query["rotate"] = config["rotate_seconds"]
    if config["high_contrast"]:
        query["contrast"] = 1
    if account:
        query["account"] = account
    return base.rstrip("/") + "/?" + urlencode(query, safe=",")


# what a row of a repository says besides its name: the titles of a commit or a pull request, the branch, the workflow and the addresses; a hidden repository gives none of it to a kiosk
HIDDEN_TEXT_KEYS = ("title", "display_title", "message", "commit_message", "commit", "branch", "head_branch", "pr_title", "workflow", "workflow_name", "url", "html_url", "run_url", "actor", "name", "step", "runner")


def asked(raw, query):
    """True when the address of /api/data asks for the data of a kiosk (`kiosk=1`) and the profile is on: a link copied from somewhere else changes nothing."""
    ask = parse_qs(query or "")
    return settings(raw)["enabled"] and (ask.get("kiosk") or [""])[0] == "1"


def _blank(node, names):
    if isinstance(node, dict):
        repo = node.get("repo")
        if isinstance(repo, str) and names.hidden(repo):
            for key in HIDDEN_TEXT_KEYS:
                if key in node and isinstance(node[key], str):
                    node[key] = ""
            if isinstance(node.get("jobs"), list):
                node["jobs"] = []
        for value in node.values():
            _blank(value, names)
    elif isinstance(node, list):
        for value in node:
            _blank(value, names)


def redact(picture, names):
    """The answer of /api/data for a kiosk, as JSON text, with the repositories named the way the wall screens name them (`screens.show_repo_names`): every hidden repository is private-N (or repo-N),
    whole or by its short name, wherever it stands in the data, and its rows lose the text that tells what it holds (HIDDEN_TEXT_KEYS). `names` is a screens.Names; nothing is changed when no repository is hidden."""
    text = json.dumps(picture)
    hidden = [r for r in names.repos if names.hidden(r)]
    if not hidden:
        return text
    doc = json.loads(text)
    _blank(doc, names)
    swaps = {}
    for repo in hidden:
        swaps[repo] = names.name(repo)
        short = repo.rsplit("/", 1)[-1]
        if len(short) >= 3:
            swaps.setdefault(short, names.name(repo))
    # only letters that a repository name can hold make it part of a longer word: a Chinese letter or a typographic quote next to it does not
    pattern = re.compile(r"(?<![A-Za-z0-9_.-])(" + "|".join(re.escape(old) for old in sorted(swaps, key=len, reverse=True)) + r")(?![A-Za-z0-9_-]|\.[A-Za-z0-9])")
    return json.dumps(_each_text(doc, lambda value: pattern.sub(lambda found: swaps[found.group(1)], value)))


def _each_text(value, change):
    """`value` with `change` applied to every text and key of it."""
    if isinstance(value, dict):
        return {change(k) if isinstance(k, str) else k: _each_text(v, change) for k, v in value.items()}
    if isinstance(value, list):
        return [_each_text(v, change) for v in value]
    return change(value) if isinstance(value, str) else value


class Hider(viewer_privacy.Hider):
    """What a kiosk page is given from EVERY route, not only from /api/data: the page of a kiosk asks for the boxes of its tabs (sentinels, fleet, posture, traffic, the live view, the streams) with
    `kiosk=1` too, and each answer goes through this filter, the same one that stands between the handler and the socket for a viewer. It does not remove anything: a hidden repository keeps its place
    and gets the name the wall screens give it (private-N, or repo-N), every other text that holds its name is renamed, the texts that tell what it holds are left out (HIDDEN_TEXT_KEYS), and a frame
    of a stream is renamed, not dropped. `names` is a screens.Names; with no hidden repository the filter is not used."""

    def __init__(self, names):
        self.screen = names
        aliases = {}
        for repo in names.repos:
            if names.hidden(repo):
                aliases[repo] = names.name(repo)
                short = repo.rsplit("/", 1)[-1]
                if len(short) >= 3:
                    aliases.setdefault(short, names.name(repo))
        super().__init__(list(aliases))
        self.alias_of = {name.lower(): alias for name, alias in aliases.items()}

    def scrub_text(self, text):
        if not self.pattern or not isinstance(text, str):
            return text
        return self.pattern.sub(lambda found: self.alias_of.get(found.group(1).lower(), found.group(1)), text)

    def filter_json(self, raw):
        try:
            doc = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self.filter_text(raw)
        _blank(doc, self.screen)
        return json.dumps(_each_text(doc, self.scrub_text)).encode("utf-8")

    def names_request(self, path):
        return False      # a kiosk asks for what it shows: nothing is refused, only renamed

    def frame(self, text):
        if not isinstance(text, str):
            return self.scrub_text(text)
        out = []
        for line in text.split("\n"):
            if line.startswith("data: "):
                try:
                    line = "data: " + json.dumps(_each_text(json.loads(line[6:]), self.scrub_text))
                except ValueError:
                    line = self.scrub_text(line)
            else:
                line = self.scrub_text(line)
            out.append(line)
        return "\n".join(out)


#: the routes that are left alone: the text the monitor writes itself (the help, the skills), where a repository whose short name is a common word must not rename it; the data of the page, which names
#: the repositories itself (redact); and the ones a person edits the configuration with, which must never be given an alias to save back
NOT_FILTERED = tuple("/api/" + name for name in ("help", "skills", "welcome", "data", "settings", "discovery", "auth", "github-token", "credential"))      # written apart so that the list of endpoints of the skills does not take them for routes


def picture_with(data, configured=(), cached=(), private=()):
    """The picture the filter reads its repositories from, closed on the side of privacy: the last picture of the monitor PLUS the repositories of the configuration, those of the run cache and the ones known to be
    private. Before the first cycle has finished (a monitor that has just started, a wall that asks at once) the last picture is empty, and a filter built from an empty picture would hide nothing: a repository
    that is not known to be public is hidden, as on the wall screens."""
    data = dict(data) if isinstance(data, dict) else {}
    repos = {r for r in (data.get("repos") or []) if isinstance(r, str) and r}
    for group in (configured, cached, private):
        repos.update(r for r in (group or ()) if isinstance(r, str) and r)
    meta = dict(data.get("repo_meta") or {})
    for name in private or ():
        if isinstance(name, str) and name:
            meta[name] = {**(meta.get(name) or {}), "private": True}
    data["repos"] = sorted(repos)
    data["repo_meta"] = meta
    return data


def hider(raw, path, data):
    """The filter for a request that asks as a kiosk (`kiosk=1`, the profile on), or None: the request is not one of the data routes (`/api/...`), the profile is off, the address does not ask, or no
    repository is hidden by `screens.show_repo_names`. `path` is the address with its query; `data` is the last picture of the monitor (its repositories and what is known of their visibility)."""
    route, _, query = path.partition("?")
    if not route.startswith("/api/") or route.startswith(NOT_FILTERED) or not asked(raw, query):
        return None
    from github_actions_monitor.app import screens
    data = data if isinstance(data, dict) else {}
    found = Hider(screens.Names(data.get("repos"), data.get("repo_meta"), screens.settings(raw)["show_repo_names"]))
    return found if found else None
