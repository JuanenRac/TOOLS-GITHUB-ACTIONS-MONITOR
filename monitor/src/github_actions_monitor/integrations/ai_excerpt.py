# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What of the log of a failed run is worth sending to a model, and the fingerprint of a failure.

The end of a log is not where the cause always is: a test can print its failing lines and then go on for hundreds of lines of figures, cleanup and summaries. So the text is made of two parts inside one
limit: first the lines that say what went wrong (each one once, with the line before it), then the end of the log. The fingerprint is made from the failing step and those lines without what changes between
two runs (times, commits, long numbers, folders, the name of the repository): the same failure run again, or the same failure in another repository, has the same fingerprint. Nothing here calls
GitHub or a model."""
import hashlib
import re

from github_actions_monitor.integrations import ai_alerts

ERROR_RE = re.compile(r"(?i)(\b(error|errors|fail|failed|failure|fatal|exception|traceback|assert\w*|panicked|denied|unable|cannot|can't|mismatch|undefined|missing)\b|\w*error:|\w+Error\b|=FAIL\b|\bDIFFERENT\b|not found|does not exist|no such|##\[error\])")
GENERIC_RE = re.compile(r"(?i)^\W*(##\[error\])?\s*(process completed with exit code \d+|error|failed|failure|exit code \d+|.{0,6}error: process completed.*)\W*$")
MARK_ERRORS = "--- lines that say what went wrong ---"
MARK_END = "--- end of the log of the failed steps ---"
MAX_LINE = 300
ERROR_SHARE = 0.55      # of the limit, at most, for the lines that say what went wrong
_VOLATILE = [(re.compile(r"\d{4}-\d\d-\d\d[T ]?[\d:.]*Z?"), "T"), (re.compile(r"\b[0-9a-fA-F]{7,40}\b(?=[^/\\]|$)"), "H"),
             (re.compile(r"\b\d+(\.\d+)?\s?(ms|us|s|sec|seconds?|min|minutes?)\b"), "D"), (re.compile(r"(?<=line )\d+|(?<=:)\d+\b"), "L"), (re.compile(r"\d{3,}(\.\d+)?"), "N"),
             (re.compile(r"(?:[A-Za-z]:|~)?(?:[\w.-]*[/\\])+(?=[\w.-])"), "")]


# the folders of a hosted runner before the file that matters: without them the path is short (the cleaner would take a very long one for a block of encoded data and hide the file name)
_WORKSPACE = re.compile(r"(?:(?:/home|/Users)/runner/work|[A-Z]:[\\/]a)[\\/](?:(?P<repo>[\w.-]+)[\\/](?P=repo)[\\/])?|/__w/(?:[\w.-]+/){2}")


def cleaned_lines(log):
    """The lines of a failed log as `clean_log` leaves them, each one cut to a sensible length."""
    return [_WORKSPACE.sub("", line)[:MAX_LINE] for line in ai_alerts.clean_log(log).splitlines() if line.strip()]


def _key(line):
    return re.sub(r"\d+", "N", line.strip().lower())


def error_indexes(lines):
    return [i for i, line in enumerate(lines) if not line.startswith("## ") and ERROR_RE.search(line)]


def _errors_block(lines, hits):
    """The lines that say what went wrong, in order and each one once (a line that repeats says how many times), with the line before it and the step it belongs to."""
    heading, at = {}, ""
    for i, line in enumerate(lines):
        if line.startswith("## "):
            at = line
        heading[i] = at
    seen, rows = {}, []
    for i in hits:
        key = _key(lines[i])
        if key in seen:
            seen[key][1] += 1
            continue
        before = [lines[i - 1]] if i and not lines[i - 1].startswith("## ") and not ERROR_RE.search(lines[i - 1]) else []
        seen[key] = [len(rows), 1]
        rows.append((heading[i], before, lines[i], key))
    out, last = [], None
    for head, before, line, key in rows:
        if head and head != last:
            out.append(head)
            last = head
        out.extend(before)
        out.append(line + (f"  (x{seen[key][1]})" if seen[key][1] > 1 else ""))
    return out


def _fit(lines, limit, head_share):
    """`lines` inside `limit` characters: the first ones (`head_share` of the room) and the last ones, with a mark where lines are left out."""
    size = sum(len(x) + 1 for x in lines)
    if size <= limit:
        return lines
    head, used = [], 0
    for line in lines:
        if used + len(line) + 1 > limit * head_share:
            break
        head.append(line)
        used += len(line) + 1
    tail = []
    for line in reversed(lines[len(head):]):
        if used + len(line) + 1 > limit - 4:
            break
        tail.append(line)
        used += len(line) + 1
    return head + ["..."] + tail[::-1]


def excerpt(log, limit):
    """The text of a failed log for a model, inside `limit` characters."""
    lines = cleaned_lines(log)
    if sum(len(x) + 1 for x in lines) <= limit:
        return "\n".join(lines)
    block = _fit(_errors_block(lines, error_indexes(lines)), int(limit * ERROR_SHARE), 0.7)
    out = ([MARK_ERRORS] + block) if block else []
    room = limit - sum(len(x) + 1 for x in out) - len(MARK_END) - 1
    return "\n".join(out + [MARK_END] + _fit(lines, max(room, 0), 0.0))


def error_lines(log, count=40):
    """The lines that say what went wrong (without the line before them), each once, the first ones."""
    out, seen = [], set()
    lines = cleaned_lines(log)
    for i in error_indexes(lines):
        key = _key(lines[i])
        if key not in seen:
            seen.add(key)
            out.append(lines[i])
    return out[:count]


def normalise(line, repo=""):
    text = line.strip()
    if repo:
        text = re.sub(re.escape(repo), "R", text, flags=re.IGNORECASE)
    for pattern, replacement in _VOLATILE:
        text = pattern.sub(replacement, text)
    return re.sub(r"\s+", " ", text).lower()


def fingerprint(step, lines, repo=""):
    """The identity of a failure from its step and the lines that say what went wrong; "" when no line says anything of its own (then nothing is shared between two runs: an exit code is not a cause)."""
    special = sorted({normalise(x, repo) for x in lines if not GENERIC_RE.match(x)})
    if not special:
        return ""
    return hashlib.sha256("\n".join([normalise(step, repo), *special]).encode("utf-8", "replace")).hexdigest()[:20]
