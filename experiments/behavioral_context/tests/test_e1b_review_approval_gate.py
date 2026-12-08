import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e1b_review_approval_gate import audit


def write_csv(path, records):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def test_review_gate_requires_case_approval_and_redaction_clearance(tmp_path):
    private = tmp_path / "annotation_work" / "e1b"
    private.mkdir(parents=True)
    boundary = private / "boundary.csv"
    redaction = private / "redaction.csv"
    residual = private / "residual.csv"
    cases = [{
        "pilot_id": f"E1-{i:03d}",
        "review_round": "2026-12-08_NEW_SCREEN_SEPARATE_FROM_101_21_PILOT",
        "full_context_adjudication": "false",
        "researcher_decision": "",
        "researcher_approved": "false",
        "priority": "HIGH" if i == 1 else "ROUTINE",
        "original_pilot_A_B_labels": "MISSING",
    } for i in range(1, 201)]
    redactions = [{
        "pilot_id": f"E1-{i:03d}",
        "semantic_clearance": "pending",
        "researcher_approved": "false",
        "proposed_action": "REWORK_OR_ABSTAIN" if i == 1 else "KEEP_CLEAN_PENDING_RESEARCHER_APPROVAL",
    } for i in range(1, 58)]
    write_csv(boundary, cases)
    write_csv(redaction, redactions)
    spans = [{"pilot_id": "E1-001", "review_status": "ASSISTANT_IDENTIFIED_NOT_CLEARED", "researcher_approved": "false"}]
    write_csv(residual, spans)
    blocked = audit(boundary, redaction, residual)
    assert blocked["status"] == "BLOCKED_PENDING_REVIEW"
    assert blocked["boundary_cases_open"] == 200
    assert blocked["redaction_cases_open"] == 57
    assert blocked["residual_performance_spans_open"] == 1
    for row in cases:
        row.update(full_context_adjudication="true", researcher_decision="UNCLEAR", researcher_approved="true")
    for row in redactions:
        row.update(semantic_clearance="approved", researcher_approved="true", proposed_action="KEEP_CLEAN")
    spans[0].update(review_status="CLEARED_AFTER_VERIFIED_REDACTION", researcher_approved="true")
    write_csv(boundary, cases)
    write_csv(redaction, redactions)
    write_csv(residual, spans)
    ready = audit(boundary, redaction, residual)
    assert ready["status"] == "READY_FOR_FREEZE_REVIEW"
