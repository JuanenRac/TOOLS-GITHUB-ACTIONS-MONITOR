# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The failures on branches nobody watches are listed apart; those of a branch that was deleted since are dropped, because nobody can do anything about them.

A name is "gone" only when GitHub answers 404 both for the branch and for a tag of that name (a run started by a tag carries the tag as its branch). Any other answer keeps the row: not knowing
is not the same as knowing that it is gone. Answers are remembered, so a branch is asked about rarely."""
import time
import urllib.parse

GONE_S = 86400       # a deleted branch is asked about again after a day
THERE_S = 3600       # a branch that exists, after an hour
MAX_LOOKUPS = 20     # branches asked about in one pass; the rest keep their row until a later one
KNOWN = {}           # (owner, repo, branch) -> (until, gone)


def _missing(read, endpoint):
    """True when the read answers 404, False when it answers anything; None when it cannot be told."""
    try:
        read(endpoint)
        return False
    except Exception as error:   # noqa: BLE001 - an unknown answer is reported as such
        return True if "404" in str(error) else None


def still_there(rows, read, owner, now=None):
    """`rows` (each with `repo` and `branch`) without those of a branch that no longer exists. `read(endpoint)` is a GET of the API that raises with the status in its message."""
    now = time.time() if now is None else now
    kept, asked = [], 0
    for row in rows:
        repo, branch = row.get("repo"), row.get("branch")
        key = (owner, repo, branch)
        hit = KNOWN.get(key)
        if repo and branch and (hit is None or now >= hit[0]) and asked < MAX_LOOKUPS:
            asked += 1
            name = urllib.parse.quote(str(branch), safe="/")
            gone = _missing(read, f"repos/{owner}/{repo}/branches/{urllib.parse.quote(str(branch), safe='')}")
            if gone:
                gone = _missing(read, f"repos/{owner}/{repo}/git/ref/tags/{name}")
            if gone is not None:
                hit = KNOWN[key] = (now + (GONE_S if gone else THERE_S), gone)
        if not (hit and hit[1]):
            kept.append(row)
    return kept
