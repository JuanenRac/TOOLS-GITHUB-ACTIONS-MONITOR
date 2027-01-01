#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Programs that are started next to files somebody else wrote (a repository that is being linted):

  - a program is looked for in the absolute folders of PATH only: never in the current folder (Windows looks there first) nor inside the repository that is being read;
  - an external checker gets an environment without credentials;
  - git runs without anything the local configuration of a folder can use to start a program (monitor of files, hooks, content filters, merge drivers, external diff)."""
import os
import subprocess
import sys
from pathlib import Path

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
CONVERTS = ("diff", "log", "archive", "status")
NO_CURRENT_FOLDER = "NoDefaultCurrentDirectoryInExePath"      # Windows: do not look for a program in the current folder
CHILD_VARIABLES = ("PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA", "PROGRAMDATA", "PROGRAMFILES", "LANG", "LC_ALL", "LC_CTYPE")


def _inside(path, folder):
    try:
        root = os.path.normcase(os.path.realpath(folder))
        return os.path.commonpath([root, os.path.normcase(os.path.realpath(path))]) == root
    except (OSError, ValueError):
        return False


def allowed(program, forbidden=()):
    """True when `program` names a folder and it is not inside one of the `forbidden` folders."""
    folder = os.path.dirname(str(program or ""))
    return bool(folder) and not folder.startswith(".") and not any(_inside(program, base) for base in forbidden)


def find(name, forbidden=(), path=None):
    """The full path of the program `name` in an absolute folder of PATH that is not inside a `forbidden` folder, or None. On Windows only `.exe` and `.com`: a `.bat` or `.cmd` would start a shell."""
    names = (name + ".exe", name + ".com") if sys.platform == "win32" else (name,)
    for folder in (os.environ.get("PATH", "") if path is None else path).split(os.pathsep):
        folder = folder.strip('"')
        if not folder or not Path(folder).is_absolute():
            continue
        for candidate in names:
            full = os.path.join(folder, candidate)
            if os.path.isfile(full) and os.access(full, os.X_OK) and allowed(full, forbidden):
                return full
    return None


def child_environment():
    """The few variables a checker needs; no token and no other credential of the session."""
    env = {key: value for key, value in os.environ.items() if key.upper() in CHILD_VARIABLES}
    for key in env:
        if key.upper() == "PATH":
            env[key] = os.pathsep.join(f for f in env[key].split(os.pathsep) if f and Path(f.strip('"')).is_absolute())
    env[NO_CURRENT_FOLDER] = "1"
    return env


def _run_git(program, root, args, env, timeout, **extra):
    return subprocess.run([program, "-C", str(root), "--no-optional-locks", *args], capture_output=True, timeout=timeout, creationflags=NO_WINDOW, env=env, **extra)


def git(root, *args, timeout=60, **extra):
    """`subprocess.run` of a read-only git command in `root`, with the programs of the local configuration switched off. Raises OSError when there is no git."""
    program = find("git", [root])
    if program is None:
        raise FileNotFoundError("git")
    fixed = [("core.fsmonitor", "false"), ("core.hooksPath", os.devnull), ("core.untrackedCache", "false"), ("core.pager", "cat"),
             ("log.showSignature", "false"), ("gpg.program", "false"), ("gpg.openpgp.program", "false"), ("gpg.ssh.program", "false"), ("gpg.x509.program", "false"),
             ("core.sshCommand", "false"), ("protocol.allow", "never")]
    env = dict(os.environ)
    env[NO_CURRENT_FOLDER] = "1"
    env["GIT_NO_LAZY_FETCH"] = "1"      # a partial clone must not go and fetch (its remote chooses the program)
    for key in ("GIT_EXTERNAL_DIFF", "GIT_CONFIG_PARAMETERS", "GIT_SSH", "GIT_SSH_COMMAND"):
        env.pop(key, None)
    # reading the configuration starts nothing; what the folder itself defines as a program is then emptied
    words = []
    if args and args[0] in CONVERTS:      # only these read file contents through the filters; the others stay one process
        listed = _run_git(program, root, ["config", "--null", "--show-scope", "--includes", "--name-only", "--get-regexp", r"^(filter|merge|diff)\."], env, timeout)
        words = listed.stdout.decode("utf-8", "replace").split("\0")
    for scope, key in zip(words[0::2], words[1::2]):
        if scope in ("local", "worktree") and key.rsplit(".", 1)[-1] in ("clean", "smudge", "process", "driver", "textconv", "command", "required"):
            fixed.append((key, "false" if key.endswith(".required") else ""))
    start = int(env.get("GIT_CONFIG_COUNT") or 0) if str(env.get("GIT_CONFIG_COUNT") or "0").isdigit() else 0
    for number, (key, value) in enumerate(fixed, start):
        env["GIT_CONFIG_KEY_%d" % number], env["GIT_CONFIG_VALUE_%d" % number] = key, value      # variables, not `-c`: a name with "=" cannot slip through
    env["GIT_CONFIG_COUNT"] = str(start + len(fixed))
    return _run_git(program, root, list(args), env, timeout, **extra)
