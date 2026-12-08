#!/usr/bin/env python3
"""Inspect only E1B development prompts and create a private reviewer table.

This is an inventory and gate, not an automatic adjudicator or redactor. It
never reads a holdout prompt, and never writes student text to the repository.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from e1b_consensus_audit import digest, load_development
from e1b_local import ASSESSMENT_MENTION, PERFORMANCE_MENTION, INPUT_FIELDS, SOURCE_HASH
CONTEXT_FIELDS = INPUT_FIELDS[1:]
REVIEW_FIELDS = (
    "pilot_id", "record_sha256", "current_utterance_sha256", "assessment_fields",
    "future_context", "duplicate_record_hash", "duplicate_utterance_hash",
    "context_review_status", "cleaning_decision", "reviewer_reason",
    "reviewer_id", "reviewed_at", "cleaned_record_sha256",
)


def private_path(path: Path) -> bool:
    return "annotation_work" in {part.lower() for part in path.resolve().parts}


def content_hash(record: dict) -> str:
    """Hash prompt content without the unique ID, so repeated content is visible."""
    return digest(json.dumps({k: v for k, v in record.items() if k != "pilot_id"},
                             ensure_ascii=False, sort_keys=True).encode())


def inspect(pilot: Path):
    manifest, ids, records = load_development(pilot)
    if manifest.get("status") != "PREPARED_UNLABELED":
        raise ValueError("Development batch status is not prepared/unlabeled")
    if manifest.get("source_keys_sha256") not in (None, SOURCE_HASH):
        raise ValueError("Source-key hash differs from frozen 280-turn sample")
    record_hashes = Counter()
    utterance_hashes = Counter()
    for record in records.values():
        record_hashes[content_hash(record)] += 1
        utterance_hashes[digest(record["current_utterance"].encode())] += 1
    rows = []
    for pid in ids:
        record = records[pid]
        missing = set(INPUT_FIELDS) - set(record)
        if missing:
            raise ValueError(f"Missing prompt fields: {sorted(missing)}")
        rh = content_hash(record)
        uh = digest(record["current_utterance"].encode())
        assessment_fields = [field for field in CONTEXT_FIELDS
                             if ASSESSMENT_MENTION.search(record[field]) or PERFORMANCE_MENTION.search(record[field])]
        future = "UNKNOWN_METADATA_NOT_IN_PROMPT"
        history = json.loads(record["prior_dialogue_json"])
        if not isinstance(history, list):
            raise ValueError("Prior dialogue is not a list")
        if "trajectory_position" in record:
            current = int(record["trajectory_position"])
            future = "YES" if any(int(h["trajectory_position"]) >= current for h in history) else "NO"
        rows.append({
            "pilot_id": pid, "record_sha256": rh, "current_utterance_sha256": uh,
            "assessment_fields": "|".join(assessment_fields), "future_context": future,
            "duplicate_record_hash": str(record_hashes[rh] > 1),
            "duplicate_utterance_hash": str(utterance_hashes[uh] > 1),
            "context_review_status": "NEEDS_REVIEW", "cleaning_decision": "",
            "reviewer_reason": "", "reviewer_id": "", "reviewed_at": "",
            "cleaned_record_sha256": "",
        })
    return rows


def run(pilot: Path, out: Path):
    if not private_path(out):
        raise ValueError("Reviewer table must stay under ignored annotation_work/")
    rows = inspect(pilot)
    if out.exists():
        raise FileExistsError(f"Refusing to overwrite reviewer table: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=REVIEW_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return {
        "development_records": len(rows),
        "assessment_reference_records": sum(bool(r["assessment_fields"]) for r in rows),
        "future_context_yes": sum(r["future_context"] == "YES" for r in rows),
        "future_context_unverifiable_from_prompts": sum(r["future_context"] == "UNKNOWN_METADATA_NOT_IN_PROMPT" for r in rows),
        "duplicate_record_hash_records": sum(r["duplicate_record_hash"] == "True" for r in rows),
        "duplicate_utterance_hash_records": sum(r["duplicate_utterance_hash"] == "True" for r in rows),
        "reviewer_table": str(out),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.pilot, args.out), indent=2))


if __name__ == "__main__":
    main()
