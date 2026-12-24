# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The monitor of ONE account, started by the supervisor (accounts_supervisor.py) as its own process: `python bin/account_child.py ACCOUNT_ID --port N`.

It is the same monitor as always, run with the files of one folder `accounts/<id>/`: before the monitor starts, the place of each state file is pointed at that folder, and the default
of the stores that were built with a fixed path (the cache of conditional reads, the history of analytics, the event feed, the cache of the AI) is pointed there too. Nothing else
changes, so every rule of the monitor (read only, the one-use token, the network mode) is the one it already had, per account.

The child listens on 127.0.0.1 only and never opens a browser: the supervisor is the one the person talks to. The lite edition never runs this.
"""
import json
import os
import sys
import threading
import time
from pathlib import Path

from github_actions_monitor.util.paths import ROOT as HERE   # the product folder: the data of the person who runs the monitor stays there  # noqa: F401

from github_actions_monitor.accounts import accounts  # noqa: E402
from github_actions_monitor.accounts.accounts_supervisor import SUPERVISOR_PID_ENV  # noqa: E402
from github_actions_monitor.storage import runtime  # noqa: E402


def redirect(account_id, base=None):
    """Points every state file of the monitor at accounts/<id>/. Returns the folder. Must run BEFORE the monitor builds its stores."""
    from github_actions_monitor.app import actions_monitor as am
    from github_actions_monitor.integrations import ai_actions
    from github_actions_monitor.data_pipeline import analytics
    from github_actions_monitor.data_pipeline import etagcache
    from github_actions_monitor.data_pipeline import events
    from github_actions_monitor.integrations import ghactions
    from github_actions_monitor.sentinels import sentinel_ai
    from github_actions_monitor.app import settings_api
    from github_actions_monitor.app import toolconfig
    from github_actions_monitor.app import updatecheck
    from github_actions_monitor.security import audit_log
    for module in (ai_actions, ghactions, updatecheck, audit_log):      # these load on demand inside the monitor: they must exist now, or their logs would stay next to the code, shared by every account
        sys.modules.setdefault(module.__name__, module)
    folder = accounts.account_dir(account_id, base)
    from github_actions_monitor.integrations import ai_alerts      # the feed for the AIs, its brief and the ledger of the notices are this account's own: ai/accounts/<id>/
    ai_alerts.ACCOUNT["id"] = account_id
    from github_actions_monitor.integrations import dispatcher      # and the notifications of each user, their digests, are kept per account
    dispatcher.ACCOUNT["id"] = account_id
    from github_actions_monitor.security import auth_http      # the gate of this process refuses a user the supervisor resolved for another account
    auth_http.OWN_ACCOUNT["id"] = account_id
    from github_actions_monitor.sentinels import sentinel_local  # the sentinel is part of the complete edition: its files are per account too  # noqa: F401
    from github_actions_monitor.sentinels import sentinel_collab  # and so are the files of the second one  # noqa: F401
    from github_actions_monitor.sentinels import sentinel_security  # and the files of the third one  # noqa: F401
    from github_actions_monitor.sentinels import sentinel_supply  # and of the fourth  # noqa: F401
    from github_actions_monitor.sentinels import sentinel_delivery  # and of the fifth  # noqa: F401
    from github_actions_monitor.sentinels import alert_center  # and the silences of the alerts  # noqa: F401
    for module, attribute, relative in accounts.STATE_FILES:
        loaded = sys.modules.get(module)
        if loaded is not None and hasattr(loaded, attribute):
            target = folder / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            setattr(loaded, attribute, target)
    from github_actions_monitor.integrations import ghactions
    ghactions.LOCK_FILE = folder / ghactions.LOCK_NAME      # one writer for each account, not one for all of them
    from github_actions_monitor.integrations import compliance_audit_export
    compliance_audit_export.STATE_FILE["path"] = folder / compliance_audit_export.STATE_NAME
    config = folder / accounts.CONFIG_NAME
    from github_actions_monitor.security import compliance_guard
    compliance_guard.arm_from_file(config)      # the restrictions written in the configuration of the account hold from the start, not from the end of the first cycle
    am.CONFIG_FILE = settings_api.CONFIG_FILE = toolconfig.CONFIG_FILE = config
    settings_api.BACKUP_DIR = folder / "config_backups"
    # the stores built with a fixed default path: the default is read when the function is defined, so the defaults are replaced
    for owner, name, attribute in ((etagcache.EtagCache, "__init__", "CACHE_FILE"), (analytics.Store, "__init__", "HISTORY_FILE"), (events.Feed, "__init__", None), (sentinel_ai.Store, "__init__", "CACHE_FILE"),
                                   (ai_actions.Actions, "__init__", "LOG_FILE")):
        function = getattr(owner, name)
        defaults = list(function.__defaults__ or ())
        if owner is events.Feed:
            defaults[0], defaults[1] = events.EVENTS_FILE, events.STATE_FILE
        else:
            defaults[0] = getattr(sys.modules[owner.__module__], attribute)
        function.__defaults__ = tuple(defaults)
    ai_actions.ACTIONS.log_file = Path(ai_actions.LOG_FILE)     # this one was built when the module loaded, with the old path already in it
    try:      # the state this account keeps in a database, when its configuration asks for one (the file backend binds nothing)
        own = json.loads(config.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        own = {}
    runtime.bind(own if isinstance(own, dict) else {}, account_id, base)
    return folder


def _wait_for(pid):
    """Returns when the process `pid` has ended; None at once (without returning True) when it cannot be watched."""
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        handle = kernel.OpenProcess(0x00100000, False, pid)      # SYNCHRONIZE
        return bool(handle) and kernel.WaitForSingleObject(handle, 0xFFFFFFFF) == 0
    if os.getppid() != pid:
        return False
    while os.getppid() == pid:
        time.sleep(2)
    return True


def follow_supervisor():
    """A supervisor killed by force cannot stop its accounts: each one watches it and ends by itself (no port is left busy by a monitor nobody talks to)."""
    pid = os.environ.get(SUPERVISOR_PID_ENV, "")
    if not pid.isdigit():
        return

    def watch():
        if _wait_for(int(pid)):
            os._exit(0)

    threading.Thread(target=watch, name="supervisor-watch", daemon=True).start()


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("account")
    parser.add_argument("--port", type=int, required=True)
    args = parser.parse_args(argv)
    if not accounts.valid_id(args.account) or not accounts.config_path(args.account).is_file():
        print("unknown account")
        return 2
    folder = redirect(args.account)
    from github_actions_monitor.app import actions_monitor as am
    sys.argv = ["actions_monitor.py", "--port", str(args.port), "--no-browser"]
    am.CHILD["account"] = args.account
    am.CHILD["folder"] = str(folder)
    follow_supervisor()
    return am.main()


if __name__ == "__main__":
    sys.exit(main())
