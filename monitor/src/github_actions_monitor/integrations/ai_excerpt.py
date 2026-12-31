# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""What of the log of a failed run is worth sending to a model, and the fingerprint of a failure.

The end of a log is not where the cause always is: a test can print its failing lines and then go on for hundreds of lines of figures, cleanup and summaries. So the text is made of two parts inside one
limit: first the lines that say what went wrong (each one once, with the line before it, and the differences a tool shows: `Diff in`, `Expected:`), then the end of the log. When those lines do not all fit,
the ones that name a cause are kept before the differences, and these before lines that only look like errors. The fingerprint is made from the failing step and those lines without what changes between
two runs (times, commits, long numbers, folders, the name of the repository): the same failure run again, or the same failure in another repository, has the same fingerprint. Nothing here calls
GitHub or a model."""
import hashlib
import re

from github_actions_monitor.integrations import ai_alerts

ERROR_RE = re.compile(r"(?i)(\b(error|errors|fail|failed|failure|fatal|exception|traceback|assert\w*|panicked|denied|unable|cannot|can't|mismatch|undefined|missing)\b|\w*error:|\w+Error\b|=FAIL\b|\bDIFFERENT\b|not found|does not exist|no such|##\[error\])")
GENERIC_RE = re.compile(r"(?i)^\W*(##\[error\])?\s*(process completed with exit code \d+|error|failed|failure|exit code \d+|.{0,6}error: process completed.*)\W*$")
DETAIL_RE = re.compile(r"(?i)^\s*Diff in |^\W*(expected|received|actual|got|but was|which is|left|right)\b[^:]{0,60}:")      # what differs: sent, but not part of the fingerprint
STRONG_RE = re.compile(r"(?i)(##\[error\](?!Process completed)|\btraceback\b|\bpanicked\b|\bassert\w*|\w*error(\[\w+\])?:|\w+Error\b|\bfatal\b|^\s*FAIL(ED)?\b|=FAIL\b|\bDIFFERENT\b)")
PASSING_RE = re.compile(r"(?i)(\.\.\. ok$|\bPASS(ED)?$|^\W*PASS(ED)?\b|\b0 (errors|failures|failed)\b)")      # a test that passed with "error" in its name
STEP_RE = re.compile(r"^## .+ / .+\Z")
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


def _rank(line):
    """How likely a line is to be the cause: 0 names it, 2 only looks like an error, 3 is a test that passed."""
    if PASSING_RE.search(line):
        return 3
    return 0 if STRONG_RE.search(line) else 2


def _groups(lines):
    """The lines that say what went wrong, in order and each one once (a line that repeats says how many times), with the line before it, or with the lines of the difference it opens; each with the
    step it belongs to and its rank."""
    seen, groups, head, used = {}, [], "", -1
    for i, line in enumerate(lines):
        if line.startswith("## "):
            head = line
            continue
        if i <= used:
            continue
        if DETAIL_RE.search(line):
            most = 12 if line.lstrip().lower().startswith("diff in ") else 4
            end = i + 1
            while end < len(lines) and end - i <= most and lines[end].startswith((" ", "+", "-")) and not DETAIL_RE.search(lines[end]):
                end += 1
            used = end - 1
            text, key, before = lines[i:end], tuple(lines[i:end]), []
            rank = min(1, _rank(line))
        elif ERROR_RE.search(line):
            text, key = [line], _key(line)
            before = [lines[i - 1]] if i and i - 1 > used and not lines[i - 1].startswith("## ") and not ERROR_RE.search(lines[i - 1]) else []
            rank = _rank(line)
        else:
            continue
        if key in seen:
            seen[key]["count"] += 1
            continue
        seen[key] = {"head": head, "before": before, "text": text, "rank": rank, "count": 1}
        groups.append(seen[key])
    return groups


def _render(groups, chosen):
    out, head, last = [], None, -1
    for i in sorted(chosen):
        group = groups[i]
        if i != last + 1:
            out.append("...")
        last = i
        if group["head"] and group["head"] != head:
            head = group["head"]
            out.append(head)
        first, *rest = group["text"]
        out += group["before"] + [first + (f"  (x{group['count']})" if group["count"] > 1 else "")] + rest
    if groups and last != len(groups) - 1:
        out.append("...")
    return out


def _by_rank(groups, limit):
    """The groups inside `limit` characters, the likely causes first; inside one rank the first ones (most of the room) and the last ones."""
    everything = _render(groups, range(len(groups)))
    if sum(len(x) + 1 for x in everything) <= limit:
        return everything
    sizes = [sum(len(x) + 1 for x in g["before"] + g["text"] + ([g["head"]] if g["head"] else [])) + 8 for g in groups]
    chosen, used = set(), 0
    for rank in sorted({g["rank"] for g in groups}):
        same = [i for i, g in enumerate(groups) if g["rank"] == rank]
        for order, room in ((same, used + int((limit - used) * 0.7)), (same[::-1], limit)):
            for i in order:
                if i in chosen:
                    continue
                size = sizes[i] - (len(groups[i]["head"]) + 1 if groups[i]["head"] and any(groups[j]["head"] == groups[i]["head"] for j in chosen) else 0)
                if used + size > room:
                    break
                chosen.add(i)
                used += size
    return _render(groups, chosen)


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


def _compose(lines, limit):
    """The lines of a log inside `limit` characters: what went wrong, then the end."""
    if sum(len(x) + 1 for x in lines) <= limit:
        return lines
    block = _by_rank(_groups(lines), int(limit * ERROR_SHARE))
    out = ([MARK_ERRORS] + block) if block else []
    room = limit - sum(len(x) + 1 for x in out) - len(MARK_END) - 1
    return out + [MARK_END] + _fit(lines, max(room, 0), 0.0)


def excerpt(log, limit):
    """The text of a failed log for a model, inside `limit` characters."""
    return "\n".join(_compose(cleaned_lines(log), limit))


def shrink(text, limit):
    """A text that has to be cut again (a model that takes less, a lesson added at its end) inside `limit` characters, without losing what went wrong: the header and those lines stay, the end of the
    log gives way. A text that is not a log keeps its end."""
    if len(text) <= limit:
        return text
    size = lambda part: sum(len(x) + 1 for x in part)   # noqa: E731
    lines = text.split("\n")
    if MARK_END in lines:
        cut = lines.index(MARK_END)
        top, end = lines[:cut], lines[cut + 1:]
        room = int(limit * 0.7)
        if MARK_ERRORS in top and size(top) > room:
            at = top.index(MARK_ERRORS) + 1
            rows = [{"head": "", "before": [], "text": [x], "rank": 1 if DETAIL_RE.search(x) else _rank(x) if ERROR_RE.search(x) else 2, "count": 1} for x in top[at:] if x != "..."]
            top = top[:at] + _by_rank(rows, max(room - size(top[:at]), 0))
        out = top + [MARK_END] + _fit(end, max(limit - size(top) - len(MARK_END) - 1, 0), 0.0)
    else:
        first = next((i for i, x in enumerate(lines) if STEP_RE.match(x)), None)
        if first is None:
            return "..." + text[-limit:]
        out = lines[:first] + _compose(lines[first:], max(limit - size(lines[:first]), 0))
    result = "\n".join(out)
    return result if len(result) <= limit else "..." + text[-limit:]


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
