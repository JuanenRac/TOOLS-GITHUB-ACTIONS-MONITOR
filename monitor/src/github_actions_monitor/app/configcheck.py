# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A check of the configuration file when the monitor starts: a key that nobody reads (a typo), a value of the wrong type and a number out of its range are named, with the closest known key.

Nothing is changed and nothing is refused unless `config_check.strict` is on (off by default): the monitor starts, uses the default of what it could not read and says what it found, so a mistyped key
is not silently ignored for months. A key counts as KNOWN when the schema of the Settings tab, the defaults of the monitor or the example file that ships with the product know it, or when it lies inside
a free-form value (a map or a list the product reads whole). Keys that start with an underscore are notes and are never judged.

`conflicts(config)` is the second half: settings that are valid one by one but cannot work together (a list of repositories with an ecosystem filter that only applies to "all", a switch that needs
another one that is off, quiet hours that start and end at the same hour...). It says which settings are in conflict and never changes anything; the start prints them, `doctor` lists them and
`config_check.strict` treats them like any other problem.
"""
import difflib
import json
import re

from github_actions_monitor.util import paths

MAX_PROBLEMS = 50
_KNOWN = {}


def _leaves(tree, prefix=""):
    """Every path of a nested dict down to the first value that is not a non-empty dict."""
    for key, value in tree.items():
        path = prefix + str(key)
        if isinstance(value, dict) and value:
            yield path, None
            yield from _leaves(value, path + ".")
        else:
            yield path, value


def known_paths():
    """(all known paths, the paths that are leaves of the schema). Built once: the schema, the defaults of the monitor and the example file."""
    if _KNOWN:
        return _KNOWN["all"], _KNOWN["fields"]
    from github_actions_monitor.app import actions_monitor, settings_api
    names = set(settings_api.FIELDS)
    defaults = dict(_leaves(actions_monitor.DEFAULTS))
    names.update(defaults)
    try:
        example = json.loads((paths.EXAMPLES / "actions_monitor.example.json").read_text(encoding="utf-8"))
        names.update(path for path, _ in _leaves(example))
    except (OSError, ValueError):
        pass
    for path in list(names):       # the parents of every known path are known too
        parts = path.split(".")
        names.update(".".join(parts[:n]) for n in range(1, len(parts)))
    _KNOWN.update(all=names, fields=set(settings_api.FIELDS), defaults=defaults)
    return names, _KNOWN["fields"]


def drop_wrong_blocks(config, template, prefix=""):
    """(a copy of `config` without the blocks that must be objects and are something else, their paths). `template` says which keys hold a block; what is left out takes its default."""
    out, dropped = {}, []
    for key, value in config.items():
        wanted = template.get(key)
        if isinstance(wanted, dict) and wanted:
            if not isinstance(value, dict):
                dropped.append(prefix + str(key))
                continue
            value, inner = drop_wrong_blocks(value, wanted, prefix + str(key) + ".")
            dropped.extend(inner)
        out[key] = value
    return out, dropped


def _merge_templates(first, second):
    out = dict(first)
    for key, value in second.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge_templates(out[key], value)
        elif key not in out:
            out[key] = value
    return out


def readable(config, defaults=None):
    """The configuration as the monitor can use it: (config, paths of the blocks left out). The shape comes from the example file that ships with the product and from `defaults`."""
    try:
        example = json.loads((paths.EXAMPLES / "actions_monitor.example.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        example = {}
    return drop_wrong_blocks(config, _merge_templates(example if isinstance(example, dict) else {}, defaults or {}))


def wrong_blocks(config):
    """[{"path", "problem": "type", "hint": ""}] for the blocks of the file that are not objects."""
    from github_actions_monitor.app import actions_monitor
    return [{"path": p, "problem": "type", "hint": ""} for p in readable(config, actions_monitor.DEFAULTS)[1]]


def check(config):
    """[{"path", "problem": unknown | type | range, "hint"}] for a configuration read from its file. Never raises; at most MAX_PROBLEMS entries."""
    from github_actions_monitor.app import settings_api
    if not isinstance(config, dict):
        return []
    names, fields = known_paths()
    defaults = _KNOWN["defaults"]
    out = []

    def walk(tree, prefix):
        for key, value in tree.items():
            if len(out) >= MAX_PROBLEMS:
                return
            if not isinstance(key, str) or key.startswith("_"):
                continue
            path = prefix + key
            if path in FILE_ONLY:
                if not FILE_ONLY[path](value):
                    out.append({"path": path, "problem": "type", "hint": ""})
                continue
            if path in fields:
                if path in defaults and defaults[path] == value:      # what the monitor itself holds as the default is never a defect
                    continue
                ok, why = settings_api.check_value(path, value)
                if not ok:
                    out.append({"path": path, "problem": "range" if why in ("range", "bounds") else "type", "hint": ""})
                continue
            if path in names:
                if isinstance(value, dict):
                    walk(value, path + ".")
                continue
            if _inside_free_form(path, fields):
                continue
            close = difflib.get_close_matches(path, sorted(names), n=1, cutoff=0.8)
            out.append({"path": path, "problem": "unknown", "hint": close[0] if close else ""})
    blocks = wrong_blocks(config)
    from github_actions_monitor.app import actions_monitor
    walk(readable(config, actions_monitor.DEFAULTS)[0], "")
    return (blocks + out)[:MAX_PROBLEMS]


def _texts(value, limit=200):
    return isinstance(value, list) and len(value) <= limit and all(isinstance(v, str) for v in value)


#: settings that are changed in the file only and never from the page (they run a program, hold a trust anchor, or are a free map or list): each one with the check of its shape
FILE_ONLY = {
    "storage": lambda value: isinstance(value, dict),      # docs/STORAGE.md: {"backend", "path"}, read at start only
    "sentinel.notify_command": _texts,
    "sentinel.signature_pubkeys": lambda v: isinstance(v, dict) and all(isinstance(x, str) and re.fullmatch(r"[0-9a-fA-F]{64}", x) for x in v.values()),
    "sentinel.surface.checks.release_assets.required": lambda v: isinstance(v, dict) and all(_texts(x, 20) for x in v.values()),
    "siem.sinks": lambda v: isinstance(v, list) and all(isinstance(x, dict) for x in v),
    "notify.report_schedule.max_items": lambda v: isinstance(v, int) and not isinstance(v, bool) and 5 <= v <= 200,
}


def _inside_free_form(path, fields):
    """True when a parent of the path is a setting that is read whole (a map, a list, a table): its inner keys are not judged."""
    parts = path.split(".")
    return any(".".join(parts[:n]) in fields for n in range(1, len(parts)))


def _block(config, *path):
    """The nested dict at `path` of the configuration ({} when it is missing or is not a dict)."""
    node = config
    for key in path:
        node = node.get(key) if isinstance(node, dict) else None
    return node if isinstance(node, dict) else {}


def conflicts(config):
    """[{"id", "paths": [the settings that disagree]}] for a configuration read from its file: combinations that are valid one by one and cannot work together. Never raises; the order is fixed."""
    if not isinstance(config, dict):
        return []
    out = []
    repos = config.get("repos")
    listed = [r for r in repos if isinstance(r, str)] if isinstance(repos, list) else []
    exclude = config.get("exclude") if isinstance(config.get("exclude"), list) else []
    if listed and set(listed) & {r for r in exclude if isinstance(r, str)}:
        out.append({"id": "repos_exclude", "paths": ["repos", "exclude"]})
    if listed and isinstance(config.get("ecosystems"), (list, str)) and config.get("ecosystems"):
        out.append({"id": "repos_ecosystems", "paths": ["repos", "ecosystems"]})
    if config.get("airgapped") is True and _block(config, "updates").get("check") is True:
        out.append({"id": "airgapped_updates", "paths": ["airgapped", "updates.check"]})
    sound = _block(config, "sound")
    if sound.get("enabled") is False:
        if sound.get("server_beep") is True:
            out.append({"id": "sound_server_off", "paths": ["sound.enabled", "sound.server_beep"]})
        quiet = [p for p, on in (("screens.sound", _block(config, "screens").get("sound") is True), ("sound.ambient", sound.get("ambient") is True), ("sound.tick", sound.get("tick") is True)) if on]
        if quiet:
            out.append({"id": "sound_background_off", "paths": ["sound.enabled"] + quiet})
    if sound.get("quiet_enabled") is True and sound.get("quiet_from_hour", 22) == sound.get("quiet_to_hour", 7):
        out.append({"id": "quiet_same_hours", "paths": ["sound.quiet_enabled", "sound.quiet_from_hour", "sound.quiet_to_hour"]})
    actions = _block(config, "ai", "actions")
    if actions.get("execute") is True and actions.get("enabled") is not True:
        out.append({"id": "ai_execute_off", "paths": ["ai.actions.enabled", "ai.actions.execute"]})
    kiosk = _block(config, "kiosk")
    if kiosk.get("rotate_views") is True and kiosk.get("enabled") is not True:
        out.append({"id": "kiosk_rotate_off", "paths": ["kiosk.enabled", "kiosk.rotate_views"]})
    return out


CONFLICT_IDS = ("repos_exclude", "repos_ecosystems", "airgapped_updates", "sound_server_off", "sound_background_off", "quiet_same_hours", "ai_execute_off", "kiosk_rotate_off")


def settings(config):
    block = config.get("config_check") if isinstance(config, dict) and isinstance(config.get("config_check"), dict) else {}
    return {"strict": block.get("strict") is True}
