import pytest

from intent_alignment.models import AlignmentReport, Evidence
from intent_alignment.report import render_report


@pytest.fixture
def report():
    return AlignmentReport(
        overall_alignment=50.0,
        confidence=40.0,
        status="Moderate_Drift",
        breakdown={},
        summary="Plan updated",
        evidence=[],
        risk="Scope change",
        recommendation="Review plan",
        timeline=[],
    )


def test_empty_evidence_and_no_timeline(report):
    output = render_report(report)

    assert "Status\nModerate Drift\n" in output
    assert "Evidence\n  No evidence collected.\n\nRisk" in output
    assert "Timeline" not in output.splitlines()


def test_timeline_preserves_order_and_formats_scores(report):
    report.timeline = [
        {"stage": "Plan", "score": 82.7},
        {"stage": "Build", "score": 46.0},
        {},
    ]

    lines = render_report(report).splitlines()
    start = lines.index("Timeline")
    assert lines[start + 1 : start + 4] == ["  Plan: 83%", "  Build: 46%", "  Unknown: 0%"]


@pytest.mark.parametrize(
    ("value", "marker"),
    [(0.7, "✓"), (0.699, "⚠"), (0.4, "⚠"), (0.399, "✗")],
)
def test_evidence_marker_boundaries(report, value, marker):
    report.evidence = [Evidence(source="plan", value=value, confidence=1.0, details="Step added")]

    lines = render_report(report).splitlines()
    assert f"  {marker} [plan] Step added" in lines
    assert "  No evidence collected." not in lines
