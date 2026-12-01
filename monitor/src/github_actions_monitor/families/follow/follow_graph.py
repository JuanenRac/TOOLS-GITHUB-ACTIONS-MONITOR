# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Which job of a workflow waits for which: the `jobs:` block of the workflow file, read with the standard library (only the job ids, their `name`, their `needs`). GitHub does not give this in the
API of a run. The text is data from a repository: nothing in it is run, and what cannot be understood is left out."""
import re

MAX_JOBS = 200
ID_RE = re.compile(r"""^(["']?)([A-Za-z_][A-Za-z0-9_-]{0,99})\1\s*:\s*(?:#.*)?\Z""")
KEY_RE = re.compile(r"^([A-Za-z_-]+)\s*:(?:\s+(.*))?\Z")
EXPRESSION_RE = re.compile(r"\$\{\{.*?\}\}")


def _plain(value):
    """A scalar of one line without its quotes or its comment."""
    value = value.strip()
    if value[:1] in ("'", '"'):
        end = value.find(value[0], 1)
        return value[1:end] if end > 0 else value[1:]
    return value.split(" #", 1)[0].strip()


def _items(text):
    return [item for item in (_plain(part) for part in text.split(",")) if item]


def job_graph(text):
    """{job id: {"name": str, "needs": [job id]}} in the order of the file; {} when there is no readable `jobs:` block."""
    jobs, current, job_indent, child_indent, listing, flow, inside = {}, None, None, None, False, None, False
    for line in str(text or "").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        if not inside:
            inside = indent == 0 and re.match(r"""^["']?jobs["']?\s*:\s*(?:#.*)?\Z""", line) is not None
            continue
        if flow is not None:      # needs: [a,
            flow += " " + stripped.split(" #", 1)[0]
            if "]" in flow:
                current["needs"] = _items(flow.split("]", 1)[0])
                flow = None
            continue
        if indent == 0:
            break
        job_indent = indent if job_indent is None else job_indent
        if indent == job_indent:
            found = ID_RE.match(stripped)
            current, child_indent, listing = None, None, False
            if found and len(jobs) < MAX_JOBS:
                current = jobs[found.group(2)] = {"name": found.group(2), "needs": []}
            continue
        if current is None:
            continue
        child_indent = indent if child_indent is None else child_indent
        if listing and stripped.startswith("- ") and indent >= child_indent:
            current["needs"].append(_plain(stripped[2:]))
            continue
        if indent != child_indent:
            continue
        listing = False
        found = KEY_RE.match(stripped)
        if not found:
            continue
        key, value = found.group(1), (found.group(2) or "").strip()
        if value.startswith("#"):
            value = ""
        if key == "name" and value and value[:1] not in ("|", ">"):
            current["name"] = _plain(value)
        elif key == "needs":
            if value.startswith("["):
                if "]" in value:
                    current["needs"] = _items(value[1:].split("]", 1)[0])
                else:
                    flow = value[1:].split(" #", 1)[0]
            elif value:
                current["needs"] = [_plain(value)]
            else:
                listing = True
    for job in jobs.values():
        job["needs"] = [need for need in job["needs"] if need in jobs]
    return jobs


def match(name, graph):
    """The id of the job of the file that a job of a run comes from, or None. The API gives the `name` of the job (or its id), followed by " (values)" in a matrix and by " / job" when the job calls a
    reusable workflow; a name made with an expression matches by its fixed parts."""
    name = str(name or "")
    head = name.split(" / ", 1)[0]
    for candidate in (name, head):
        for job_id, job in graph.items():
            if candidate == job["name"] or (job["name"] == job_id and candidate == job_id):
                return job_id
    for job_id, job in graph.items():
        if head.startswith(job["name"] + " ("):
            return job_id
    for job_id, job in graph.items():
        parts = EXPRESSION_RE.split(job["name"])
        if len(parts) > 1 and any(part.strip() for part in parts) and re.fullmatch(".*".join(re.escape(part) for part in parts), head):
            return job_id
    return None


def depth(graph, job_id, seen=()):
    """How many jobs deep a job is: 0 when it waits for none. A circle (which GitHub refuses anyway) counts as the end."""
    if job_id in seen or job_id not in graph or len(seen) > 30:
        return 0
    return max((depth(graph, need, seen + (job_id,)) + 1 for need in graph[job_id]["needs"]), default=0)
