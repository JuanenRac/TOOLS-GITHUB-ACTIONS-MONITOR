#!/usr/bin/env python3
# =============================================================================
# GitHub Actions Monitor - tools/count_tests.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D)
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The number of tests of this repository as the test RUNNER counts it (`pytest --collect-only`), and the check of every document that quotes it.

    python tools/count_tests.py measure [--out FILE]      collect the tests and write a report (schema 1 of tools/test_count_reader.py); the CI does it in the workflow count-tests.yml
    python tools/count_tests.py record                    measure and write the record docs/test_counts.json, which tools/make_glance.py reads (then run tools/make_glance.py)
    python tools/count_tests.py check REPORT              compare a report with the record, the Tests badge and the Tests row of the eight READMEs; exit 1 when an exact count differs
    python tools/count_tests.py                           the same as `check` on a fresh measure

Why: counting `test*` methods in the source (what the glance did before) says a number that is not the one the runner prints (inherited methods, generated cases). The runner's own count is
labelled "exact"; when it cannot be collected the glance falls back to the source scan and says "approx". Collecting does not run a test: on a plain PC it is light, the CI is the arbiter.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_count_reader as reader  # noqa: E402

NAME = "TOOLS-GITHUB-ACTIONS-MONITOR"
RECORD = ROOT / "docs" / "test_counts.json"
SPEC = {"kinds": ["python"], "pytest_dir": "monitor/tests"}
READMES = reader.README_NAMES


def measure() -> dict:
    row = reader.measure_repo(ROOT, SPEC, allow_native=False)
    return {"schema": 1, "measured_in": "actions" if reader.IN_ACTIONS else "local", "repos": {NAME: row}}


def load_record() -> dict | None:
    try:
        data = json.loads(RECORD.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    row = (data.get("repos") or {}).get(NAME) if isinstance(data, dict) else None
    return row if isinstance(row, dict) and isinstance(row.get("count"), int) and row.get("method") in ("exact", "approx") else None


def write_record(report: dict) -> None:
    row = report["repos"][NAME]
    if row["method"] != "exact" or not isinstance(row["count"], int):
        raise SystemExit("TEST_COUNT_RECORD=FAIL the runner could not collect the tests (is pytest installed?); the record keeps its old value")
    kept = {"count": row["count"], "method": "exact", "kinds": row["kinds"]}
    RECORD.write_text(json.dumps({"schema": 1, "measured_in": report["measured_in"], "repos": {NAME: kept}}, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def documents() -> list[tuple[str, int]]:
    seen = []
    for readme in READMES:
        body = (ROOT / readme).read_text(encoding="utf-8")
        seen += [(readme + " badge", int(n)) for n in reader.BADGE.findall(body)] + [(readme + " row", int(n)) for n in reader.ROW.findall(body)]
    return seen


def check(report: dict) -> int:
    row = (report.get("repos") or {}).get(NAME)
    if not row or row.get("count") is None:
        print("TEST_COUNT_CHECK=FAIL the report has no count for this repository")
        return 1
    real = row["count"]
    seen = documents()
    record = load_record()
    bad = [f"{where}={n}" for where, n in seen if n != real]
    if record is None or record["count"] != real:
        bad.append(f"docs/test_counts.json={record['count'] if record else 'missing'}")
    per_readme: dict[str, int] = {}
    for where, _n in seen:
        per_readme[where.split(" ")[0]] = per_readme.get(where.split(" ")[0], 0) + 1
    for readme in READMES:
        if per_readme.get(readme) != 2:      # one badge and one row, never two badges
            bad.append(f"{readme} has {per_readme.get(readme, 0)} counts (one badge and one row expected)")
    blocking = row.get("method") == "exact" and bool(bad)
    print(f"{'FAIL' if blocking else 'warn' if bad else 'OK  '} runner count={real} ({row.get('method')}), documents={len(seen)} {'; '.join(bad)}")
    if blocking:
        print(f"Fix: python tools/count_tests.py record && python tools/make_glance.py   (the runner counts {real} tests)")
    print(f"TEST_COUNT_CHECK={'FAIL' if blocking else 'PASS'}")
    return 1 if blocking else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="count_tests.py", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="mode")
    one = sub.add_parser("measure")
    one.add_argument("--out")
    sub.add_parser("record")
    two = sub.add_parser("check")
    two.add_argument("report", nargs="?")
    args = parser.parse_args(argv)
    if args.mode == "measure":
        report = measure()
        print(f"{NAME} {report['repos'][NAME]['count']} {report['repos'][NAME]['method']}")
        if args.out:
            Path(args.out).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        return 0
    if args.mode == "record":
        write_record(measure())
        print("TEST_COUNT_RECORD=WRITTEN", load_record())
        return 0
    report = reader.load_report(args.report) if args.mode == "check" and args.report else measure()
    return check(report)


if __name__ == "__main__":
    sys.exit(main())
