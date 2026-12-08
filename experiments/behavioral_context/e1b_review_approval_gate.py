#!/usr/bin/env python3
"""Aggregate-only approval gate before an E1B codebook/prompt freeze.

The reviewer CSVs contain private text and must stay under annotation_work/.
This tool does not freeze inputs, export holdout, or call a judge.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def is_private(path: Path) -> bool:
    return "annotation_work" in {part.lower() for part in path.resolve().parts}


def audit(boundary_path: Path, redaction_path: Path, residual_path: Path) -> dict:
    if not all(is_private(path) for path in (boundary_path, redaction_path, residual_path)):
        raise ValueError("Case-level review files must remain under annotation_work/")
    boundary = rows(boundary_path)
    redaction = rows(redaction_path)
    residual = rows(residual_path)
    if len(boundary) != 200 or len({r.get("pilot_id") for r in boundary}) != 200:
        raise ValueError("Expected exactly 200 unique development review IDs")
    if len(redaction) != 57 or len({r.get("pilot_id") for r in redaction}) != 57:
        raise ValueError("Expected exactly 57 unique redaction review IDs")
    if not {r["pilot_id"] for r in redaction} <= {r["pilot_id"] for r in boundary}:
        raise ValueError("Redaction review includes a non-development ID")
    if not residual or not {r["pilot_id"] for r in residual} <= {r["pilot_id"] for r in boundary}:
        raise ValueError("Residual performance review is missing or has a non-development ID")
    if any(r.get("review_round") != "2026-12-08_NEW_SCREEN_SEPARATE_FROM_101_21_PILOT" for r in boundary):
        raise ValueError("Review round or historical pilot separation is missing")
    boundary_open = [r for r in boundary if not (
        r.get("full_context_adjudication") == "true"
        and r.get("researcher_decision", "").strip()
        and r.get("researcher_approved") == "true"
    )]
    redaction_open = [r for r in redaction if not (
        r.get("semantic_clearance") == "approved"
        and r.get("researcher_approved") == "true"
        and r.get("proposed_action") != "REWORK_OR_ABSTAIN"
    )]
    residual_open = [r for r in residual if not (
        r.get("review_status") == "CLEARED_AFTER_VERIFIED_REDACTION"
        and r.get("researcher_approved") == "true"
    )]
    return {
        "status": "READY_FOR_FREEZE_REVIEW" if not boundary_open and not redaction_open and not residual_open else "BLOCKED_PENDING_REVIEW",
        "development_ids": 200,
        "redaction_ids": 57,
        "boundary_cases_open": len(boundary_open),
        "redaction_cases_open": len(redaction_open),
        "residual_performance_spans_open": len(residual_open),
        "redaction_rework_or_abstain": sum(r.get("proposed_action") == "REWORK_OR_ABSTAIN" for r in redaction),
        "boundary_high_priority": sum(r.get("priority") == "HIGH" for r in boundary),
        "original_pilot_A_B_labels_recovered": all(r.get("original_pilot_A_B_labels") != "MISSING" for r in boundary),
        "holdout_opened": False,
        "note": "Technical readiness only; actual codebook/prompt freeze requires recorded researcher approval and verified model settings.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--boundary-review", required=True, type=Path)
    parser.add_argument("--redaction-review", required=True, type=Path)
    parser.add_argument("--residual-review", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if not is_private(args.out):
        raise ValueError("Aggregate gate report must remain under annotation_work/")
    result = audit(args.boundary_review, args.redaction_review, args.residual_review)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    if result["status"] != "READY_FOR_FREEZE_REVIEW":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
