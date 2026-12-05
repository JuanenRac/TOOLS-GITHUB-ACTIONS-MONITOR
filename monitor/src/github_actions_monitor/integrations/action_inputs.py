#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The action.yml of third-party actions, for `lint_workflows --check-with` only (never in a pass of the monitor). At most `MAX_CALLS` reads per run. A file read at a full commit SHA cannot
change, so it is kept in the data folder and never read again."""
import base64
import hashlib
import re

from github_actions_monitor.security import lint_online, private_io
from github_actions_monitor.util import paths

MAX_CALLS, MAX_BYTES = 20, 262144
PART_RE = re.compile(r"^[A-Za-z0-9_.-]{1,100}\Z")
SHA_RE = re.compile(r"^[0-9a-f]{40}\Z")


class Reader:
    def __init__(self, read, folder=None):
        self.read, self.calls, self.seen, self.unread = read, 0, {}, 0
        self.folder = folder if folder is not None else paths.folder("data") / "action_yml"

    def text(self, spec):
        """The action.yml of `owner/repo[/path]@ref`, or None when it is not known."""
        if spec in self.seen:
            return self.seen[spec]
        name, _at, ref = spec.partition("@")
        parts = name.split("/")
        self.seen[spec] = None
        if len(parts) < 2 or not ref or not all(PART_RE.match(p) and p != ".." for p in parts) or not re.match(r"^[A-Za-z0-9_./-]{1,100}\Z", ref) or ".." in ref:
            return None
        kept = self.folder / (hashlib.sha256(spec.encode()).hexdigest() + ".yml") if SHA_RE.match(ref) else None
        if kept is not None and kept.is_file():
            self.seen[spec] = kept.read_text(encoding="utf-8", errors="replace")
            return self.seen[spec]
        refused = False      # something other than "no such file" kept the text from being read
        for file in ("action.yml", "action.yaml"):
            if self.calls >= MAX_CALLS:
                self.unread += 1
                return None
            self.calls += 1
            try:
                data = self.read("repos/%s/%s/contents/%s?ref=%s" % (parts[0], parts[1], "/".join(parts[2:] + [file]), ref))
                text = base64.b64decode(data["content"])[:MAX_BYTES].decode("utf-8", "replace")
            except Exception as error:      # noqa: BLE001 - not there, not allowed or no network: the action is simply not known
                refused = refused or not lint_online.is_not_found(error)
                continue
            self.seen[spec] = text
            if kept is not None:
                try:
                    kept.parent.mkdir(parents=True, exist_ok=True)
                    private_io.write_private(kept, text)
                except OSError:
                    pass
            return text
        if refused or not name.endswith((".yml", ".yaml")):
            self.unread += 1
        return None
