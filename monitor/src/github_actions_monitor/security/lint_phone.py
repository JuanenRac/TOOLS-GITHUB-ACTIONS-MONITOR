#!/usr/bin/env python3
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""The rule `phone_home_action` of the workflow linter: an action that sends data about the run to a service of its maker. Optional (off until `lint.rules.phone_home_action.enabled`), no network, no YAML parser.

It is not a verdict: many of these actions are what the person wants (a coverage report goes to the coverage service). It makes visible WHERE the data of a run goes, so that it is a choice. The table below is
the list built into the monitor; each row names the host, what is sent, the licence of the action as GitHub reports it and the page where the project says it. The person adds actions of their own
(`lint.phone_home_actions`) and leaves out the ones they accept (`lint.phone_home_allowed`). An action that is not in the table is never said to be clean: the table is a list of known cases, not a scan."""
import re

from github_actions_monitor.security.lint_attack import USES_RE, step_of

RULES = ("phone_home_action",)

# action -> (host, what is sent, licence, source, only when the step has this text)
TABLE = {
    "step-security/harden-runner": ("stepsecurity.io", "what the run does on the network and in its files, for the Insights page of the service", "Apache-2.0", "https://github.com/step-security/harden-runner", ""),
    "codecov/codecov-action": ("codecov.io", "the coverage reports and the data of the commit", "MIT", "https://github.com/codecov/codecov-action", ""),
    "coverallsapp/github-action": ("coveralls.io", "the coverage data of the test suite", "MIT", "https://github.com/coverallsapp/github-action", ""),
    "getsentry/action-release": ("sentry.io", "the release and, if asked, the source maps", "Apache-2.0", "https://github.com/getsentry/action-release", ""),
    "ossf/scorecard-action": ("securityscorecards.dev", "the results of the analysis, to publish them", "Apache-2.0", "https://github.com/ossf/scorecard-action", "publish_results: true"),
}


def known(allowed=(), own=()):
    """{action: host} that the rule looks for: the table without the actions accepted by the person, plus the ones of their own list."""
    out = {name: row[0] for name, row in TABLE.items() if name not in {a.lower() for a in allowed}}
    out.update({name.lower(): "listed" for name in own if name.lower() not in {a.lower() for a in allowed}})
    return out


def scan(lines, add, on, lists=None):
    """`add(rule, line, detail, kind=, span=)` for each use of an action that calls home."""
    if "phone_home_action" not in on:
        return
    lists = lists or {}
    wanted = known(lists.get("phone_home_allowed", ()), lists.get("phone_home_actions", ()))
    for index, raw in enumerate(lines):
        uses = USES_RE.match(raw)
        if not uses:
            continue
        spec = uses.group(1)
        name = "/".join(spec.partition("@")[0].lower().split("/")[:2])
        host = wanted.get(name)
        if not host:
            continue
        row = TABLE.get(name)
        if row and row[4] and not re.search(re.escape(row[4]), "\n".join(step_of(lines, index)), re.IGNORECASE):
            continue
        add("phone_home_action", index + 1, f"{spec[:200]} {host}", kind="known" if row else "listed", span=uses.span(1))
