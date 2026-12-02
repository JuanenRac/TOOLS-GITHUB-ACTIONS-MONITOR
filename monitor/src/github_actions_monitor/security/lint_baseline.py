#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""A baseline: what was there on the day the linter was adopted, so that only what is new is shown afterwards. A finding is known by its repository, file and stable fingerprint (never by its line).
A baseline that cannot be read or has any mistake hides NOTHING."""
import json

MAX_BYTES = 4_000_000


def key(finding):
    return (finding.get("repo", ""), finding["file"], finding["fingerprint"])


def dump(findings):
    entries = sorted({(*key(f), f["rule"]) for f in findings})
    return json.dumps({"version": 1, "entries": [{"repo": r, "file": p, "fingerprint": h, "rule": rule} for r, p, h, rule in entries]}, indent=1) + "\n"


def load(path):
    """The set of known keys; raises ValueError for a file that is not a baseline."""
    try:
        with open(path, "rb") as handle:
            raw = handle.read(MAX_BYTES + 1)
        data = json.loads(raw.decode("utf-8-sig")) if len(raw) <= MAX_BYTES else None
        if not isinstance(data, dict) or data.get("version") != 1:
            raise ValueError("not a baseline of version 1")
        return {(str(e["repo"]), str(e["file"]), str(e["fingerprint"])) for e in data["entries"]}
    except (OSError, KeyError, TypeError, RecursionError) as error:
        raise ValueError(type(error).__name__) from error


def new_only(findings, known, never=()):
    return [f for f in findings if f["rule"] in never or key(f) not in known]
