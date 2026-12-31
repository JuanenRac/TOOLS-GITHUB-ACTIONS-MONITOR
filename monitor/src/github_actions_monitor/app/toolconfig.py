# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Settings shared by every tool of the package, read from actions_monitor.json (next to this file) and from the data files it names.

One place for what used to be constants scattered over the modules:

  github_owner     the GitHub account whose repositories are watched. Default: the login of `gh api user` (asked once, only when a tool
                   needs it; never in the hot cycle).
  language         one of i18n.LANGS; default: the language of the system, English when that one is not supported (see i18n.py).
  ecosystems_file  JSON with the ecosystems (repository prefixes, label, signing tool): default ecosystems.json; ecosystems.example.json is neutral.
  targets_file     JSON with the catalogue of build targets: default targets.json; targets.example.json is neutral.
  profiles_file    JSON with the batch profiles: default profiles.json; profiles.example.json is neutral.
                   (A default file that does not exist is replaced by its neutral .example.json.)
                   (MONITOR_ECOSYSTEMS_FILE / MONITOR_TARGETS_FILE in the environment win over the configuration.)

Nothing here talks to the network except the single `gh api user` lookup, and nothing is written. The tests (or a caller) can pin a value with
set_owner() / set_ecosystems().
"""
import json
import os
import subprocess
import threading
import time
from pathlib import Path
from github_actions_monitor.security import private_io

from github_actions_monitor.util import paths
from github_actions_monitor.util.paths import ROOT as HERE   # the product folder: the data of the person who runs the monitor stays there
CONFIG_FILE = paths.config_file()
DEFAULT_ECOSYSTEMS_FILE = "ecosystems.json"
DEFAULT_TARGETS_FILE = "targets.json"
DEFAULT_PROFILES_FILE = "profiles.json"

_lock = threading.Lock()
_owner = {"pinned": None, "lookup": None}
_ecosystems_override = {"value": None}
_raw_cache = {"at": 0.0, "value": {}}
_good = {}             # path of the configuration -> what was last read from it
_unreadable = {"value": False}
_table_cache = {}      # path of the ecosystem file -> (its stamp, its "ecosystems" block)


def raw_config():
    """The content of actions_monitor.json as a dict, cached for a few seconds. While the file does not exist the template counts. A file that exists but cannot be read (half saved, a stray comma) is
    never replaced by the template, which would switch off what you switched on: the last good reading stays; with none, {} and `unreadable()` is true."""
    now = time.time()
    with _lock:
        if now - _raw_cache["at"] < 5 and _raw_cache["at"]:
            return _raw_cache["value"]
    own = CONFIG_FILE.exists()
    path = CONFIG_FILE if own else paths.EXAMPLES / "actions_monitor.example.json"   # before the first start the template is what counts
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("not an object")
        if own:
            from github_actions_monitor.app import configcheck
            value = configcheck.readable(value)[0]      # a block that is not an object counts as not written
            _good[str(path)] = value
        broken = False
    except (OSError, ValueError):
        value = _good.get(str(path), {}) if own else {}
        broken = own and str(path) not in _good
    with _lock:
        _raw_cache.update({"at": now, "value": value})
        _unreadable["value"] = broken
    return value


def unreadable():
    """True when the configuration file exists and this process has never managed to read it: what it says about who may come in is unknown."""
    raw_config()
    return _unreadable["value"]


def forget():
    """Drops the cached configuration and the owner lookup (used by the tests and after a configuration change). A pinned owner (set_owner) stays pinned."""
    with _lock:
        _raw_cache.update({"at": 0.0, "value": {}})
        _owner.update({"lookup": None})
        _ecosystems_override["value"] = None


def set_owner(name):
    """Pins the owner (None releases the pin)."""
    _owner["pinned"] = name or None


def github_owner(config=None):
    """The GitHub account being watched: set_owner() > config `github_owner` > the login of `gh api user` (looked up once) > "" if unknown."""
    if _owner["pinned"]:
        return _owner["pinned"]
    value = (config if config is not None else raw_config()).get("github_owner")
    if isinstance(value, str) and value.strip():
        return value.strip()
    if _owner["lookup"] is None:
        login = ""
        try:
            from github_actions_monitor.security import secretstore
            done = subprocess.run(["gh", "api", "user", "--jq", ".login"], capture_output=True, text=True, encoding="utf-8", timeout=30, **secretstore.gh_kwargs())
            if done.returncode == 0:
                login = done.stdout.strip()
        except (OSError, subprocess.SubprocessError):
            pass
        _owner["lookup"] = login
    return _owner["lookup"]


def language(config=None):
    value = (config if config is not None else raw_config()).get("language")
    return value if isinstance(value, str) else ""


def _read_json(name, default):
    path = Path(name)
    path = _anchor(path)
    path = shipped_example(path)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else default
    except (OSError, ValueError):
        return default


def _data_path(env_name, key, default, config=None):
    """The data file named by the environment (wins; the tests use it), else by `key` in actions_monitor.json, else `default` next to this file.
    When the default does not exist the neutral <name>.example.json of the package is used, so a fresh install works without any file of its own."""
    value = os.environ.get(env_name) or (config if config is not None else raw_config()).get(key)
    explicit = isinstance(value, str) and bool(value.strip())
    path = _anchor(Path(value if explicit else default))
    if not explicit and not path.is_file():
        example = paths.EXAMPLES / (path.stem + ".example" + path.suffix)
        if example.is_file():
            return example
    return shipped_example(path)


def _anchor(path):
    """An absolute path stays; a bare file name the monitor knows (targets.json ...) is in its folder (config/); any other relative path starts at the product folder."""
    path = Path(path)
    if path.is_absolute():
        return path
    if len(path.parts) == 1 and paths.kind_of(path.name):
        return paths.place(path.name)
    return HERE / path


def shipped_example(path):
    """A neutral `<name>.example.json` named without a folder (as the template of the configuration does) lives in assets/examples/ now: when it is not next to the monitor, that copy is the one."""
    path = Path(path)
    if path.name.endswith(".example.json") and not path.is_file() and path.parent in (HERE, paths.folder("config")) and (paths.EXAMPLES / path.name).is_file():
        return paths.EXAMPLES / path.name
    return path


CATALOG_FILES = (("ecosystems_file", DEFAULT_ECOSYSTEMS_FILE), ("targets_file", DEFAULT_TARGETS_FILE), ("profiles_file", DEFAULT_PROFILES_FILE))


def catalog_in_example(config=None):
    """The default catalogue files that do not exist (and are not replaced by a file named in the configuration): those run on their neutral .example.json."""
    cfg = config if config is not None else raw_config()
    return [name for key, name in CATALOG_FILES if not cfg.get(key) and not paths.place(name).is_file() and (paths.EXAMPLES / name.replace(".json", ".example.json")).is_file()]


def init_catalog():
    """Copies each neutral .example.json to the default name when that file is missing. Returns [(name, created)]."""
    out = []
    for _key, name in CATALOG_FILES:
        target, example = paths.place(name), paths.EXAMPLES / name.replace(".json", ".example.json")
        if target.is_file():
            out.append((name, False))
        elif example.is_file():
            private_io.write_private(target, example.read_bytes())
            out.append((name, True))
    return out


def targets_path(config=None):
    return _data_path("MONITOR_TARGETS_FILE", "targets_file", DEFAULT_TARGETS_FILE, config)


def profiles_path(config=None):
    """The batch profiles: MONITOR_PROFILES_FILE > "profiles_file" in actions_monitor.json > profiles.json (or the neutral profiles.example.json)."""
    return _data_path("MONITOR_PROFILES_FILE", "profiles_file", DEFAULT_PROFILES_FILE, config)


def _ecosystem_block(path):
    """The "ecosystems" block of the file, read again only when the file changed: the name of the ecosystem of every repository is asked on every picture of the page."""
    path = shipped_example(_anchor(Path(path)))
    try:
        info = path.stat()
    except OSError:
        return None
    stamp = (info.st_mtime_ns, info.st_size, info.st_ino)
    kept = _table_cache.get(str(path))
    if kept and kept[0] == stamp:
        return kept[1]
    block = _read_json(path, {}).get("ecosystems")
    _table_cache[str(path)] = (stamp, block)
    return block


def set_ecosystems(value):
    """Pins the ecosystem table (a dict like the "ecosystems" block of ecosystems.json); None releases it."""
    _ecosystems_override["value"] = value


def ecosystems(config=None):
    """{name: {"label", "prefixes": [..], "tool", "firmware_tool", "firmware_extra", "external"}} in file order. {} when there is no file.

    `external` marks an ecosystem that is only reported (never dispatched, signed or counted as a release candidate by this tool)."""
    if _ecosystems_override["value"] is not None:
        data = _ecosystems_override["value"]
    else:
        data = _ecosystem_block(_data_path("MONITOR_ECOSYSTEMS_FILE", "ecosystems_file", DEFAULT_ECOSYSTEMS_FILE, config))
    out = {}
    for key, item in (data if isinstance(data, dict) else {}).items():
        if not isinstance(item, dict) or not isinstance(item.get("prefixes"), list):
            continue
        out[str(key)] = {"label": str(item.get("label") or key), "prefixes": [str(p) for p in item["prefixes"] if isinstance(p, str) and p],
                         "tool": item.get("tool") if isinstance(item.get("tool"), str) else "",
                         "firmware_tool": item.get("firmware_tool") if isinstance(item.get("firmware_tool"), str) else "",
                         "firmware_extra": [str(x) for x in item.get("firmware_extra") or [] if isinstance(x, str)],
                         "external": item.get("external") is True}
    return out


def ecosystem_names(config=None):
    return list(ecosystems(config))


def ecosystem_of(repo, config=None):
    """The ecosystem key of a repository name by prefix, or "other"."""
    for key, item in ecosystems(config).items():
        if any(p == "*" or str(repo).startswith(p) for p in item["prefixes"]):   # "*" = every repository
            return key
    return "other"


def is_ours(repo, config=None):
    """True when the repository belongs to an ecosystem of the file (external ones included)."""
    return ecosystem_of(repo, config) != "other"


def is_internal(repo, config=None):
    """True when the repository belongs to an ecosystem this tool dispatches, signs and counts as a release candidate (not an external one)."""
    key = ecosystem_of(repo, config)
    return key != "other" and not is_external(key, config)


def prime_owner(login):
    """Remembers the login that `gh api user` already gave at start, so no second lookup is made."""
    if login and _owner["lookup"] is None:
        _owner["lookup"] = str(login)


def is_external(key, config=None):
    return bool((ecosystems(config).get(key) or {}).get("external"))


def prefixes(config=None, internal_only=False):
    """All repository prefixes of the ecosystems (without the external ones when internal_only)."""
    return tuple(p for item in ecosystems(config).values() if not (internal_only and item["external"]) for p in item["prefixes"])


def label_of(key, config=None):
    return (ecosystems(config).get(key) or {}).get("label") or str(key)
