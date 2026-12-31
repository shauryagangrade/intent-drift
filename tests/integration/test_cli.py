"""Exercise the same module entry point that shell users run."""

import json
import subprocess
import sys
from dataclasses import asdict

import pytest

from intent_alignment import AlignmentContext, IntentAlignmentEngine
from intent_alignment.report import render_report

CONTEXT = AlignmentContext(
    original_goal={"text": "Reduce memory usage", "constraints": ["Stay below 100 MB"]},
    current_plan={"summary": "Add a shopping cart", "steps": ["Rework checkout"]},
    execution_context={"edited_files": ["cart.py"], "git_diff": "+def checkout(): pass"},
)


def run_cli(*args, stdin=""):
    return subprocess.run(
        [sys.executable, "-X", "utf8", "-m", "intent_alignment", *args],
        input=stdin,
        capture_output=True,
        encoding="utf-8",
        timeout=15,
    )


def test_text_report_from_file(tmp_path):
    path = tmp_path / "example context.json"
    path.write_text(json.dumps(asdict(CONTEXT)), encoding="utf-8")
    result = run_cli(str(path))
    assert result.returncode == 0, result.stderr
    assert result.stdout == render_report(IntentAlignmentEngine().evaluate(CONTEXT)) + "\n"


def test_stdin_json_and_inclusive_status_gate():
    payload = json.dumps(asdict(CONTEXT))
    report = IntentAlignmentEngine().evaluate(CONTEXT)
    assert report.status != "Fully_Aligned"

    allowed = run_cli("-", "--json", "--max-status", report.status, stdin=payload)
    assert allowed.returncode == 0, allowed.stderr
    assert json.loads(allowed.stdout) == asdict(report)

    blocked = run_cli("--json", "--max-status", "Fully_Aligned", stdin=payload)
    assert blocked.returncode == 1
    assert blocked.stderr == ""
    assert json.loads(blocked.stdout) == asdict(report)


@pytest.mark.parametrize(
    ("payload", "message"),
    [("{", "JSON"), ("[]", "object"), ('{"original_goal": []}', "original_goal")],
)
def test_invalid_input_has_no_report_or_traceback(payload, message):
    result = run_cli("--json", stdin=payload)
    assert result.returncode == 2
    assert result.stdout == ""
    assert message in result.stderr
    assert "Traceback" not in result.stderr


def test_nonexistent_path(tmp_path):
    result = run_cli(str(tmp_path / "missing.json"))
    assert result.returncode == 2
    assert "missing.json" in result.stderr
    assert "Traceback" not in result.stderr


def test_invalid_diff_reports_the_field():
    payload = asdict(CONTEXT)
    payload["execution_context"]["git_diff"] = []
    result = run_cli(stdin=json.dumps(payload))
    assert result.returncode == 2
    assert result.stdout == ""
    assert "git_diff" in result.stderr
    assert "Traceback" not in result.stderr
