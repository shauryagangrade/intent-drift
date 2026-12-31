"""Evaluate an alignment context from a JSON file or standard input."""

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from .engine import IntentAlignmentEngine
from .models import AlignmentContext
from .report import render_report

STATUSES = ("Fully_Aligned", "Minor_Drift", "Moderate_Drift", "Major_Drift", "Critical_Drift")


def _read_context(source: str) -> AlignmentContext:
    if source == "-":
        data = json.load(sys.stdin)
    else:
        with Path(source).open(encoding="utf-8") as stream:
            data = json.load(stream)

    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    for key in ("original_goal", "current_plan", "execution_context"):
        if not isinstance(data.get(key), dict):
            raise ValueError(f"expected a JSON object for {key}")
    if not isinstance(data["execution_context"].get("git_diff", ""), str):
        raise ValueError("expected a string for execution_context.git_diff")
    return AlignmentContext(**data)


def main(argv: Sequence[str] | None = None) -> int:
    """Print the report and return 1 if it exceeds the requested drift threshold."""
    parser = argparse.ArgumentParser(prog="intent-drift", description=__doc__)
    parser.add_argument("context", nargs="?", default="-", help="JSON file or - for stdin (default)")
    parser.add_argument("--json", action="store_true", help="print the full report as JSON")
    parser.add_argument("--max-status", choices=STATUSES, help="highest acceptable drift status")
    args = parser.parse_args(argv)

    try:
        context = _read_context(args.context)
        report = IntentAlignmentEngine().evaluate(context)
    except json.JSONDecodeError as exc:
        parser.error(f"invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}")
    except (OSError, ValueError, TypeError) as exc:
        parser.error(str(exc))

    print(json.dumps(asdict(report), indent=2) if args.json else render_report(report))
    if args.max_status and STATUSES.index(report.status) > STATUSES.index(args.max_status):
        return 1
    return 0
