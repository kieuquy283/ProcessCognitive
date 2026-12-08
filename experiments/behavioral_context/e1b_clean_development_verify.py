#!/usr/bin/env python3
"""Verify a private, cleaned E1B development export without printing raw text.

This checks technical integrity and explicit assessment references. A semantic
review of every record is still needed before a research protocol is frozen.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

SOURCE_KEYS_SHA256 = "0d0b1fb524b0dd9abebed7abcff87c84788eb04072ef89d7d1f4dd16da5ac7af"
FIELDS = ("pilot_id", "current_utterance", "last_ai_response", "prior_dialogue_json", "task_context_text")
ASSESSMENT = re.compile(
    r"\b(?:pre[ -]?test|post[ -]?test|diagnostic\s+(?:test|exam|score|result)|"
    r"(?:your|my)\s+(?:recent\s+|earlier\s+)?performance|(?:you|your)\s+missed|"
    r"looking\s+at\s+your\s+recent\s+work|baseline\s+(?:score|performance)|"
    r"(?:previous|earlier|past|prior)\s+(?:score|grade|test|exam|assessment|performance))\b",
    re.I,
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def verify(split_path: Path, sheet_path: Path, batch_dir: Path) -> dict:
    split = read_csv(split_path)
    if len(split) != 280 or sha("\n".join(sorted(r["turn_key"] for r in split)).encode()) != SOURCE_KEYS_SHA256:
        raise ValueError("Frozen 280-key source fingerprint mismatch")
    if Counter(r["split"] for r in split) != {"development": 200, "locked_holdout": 80}:
        raise ValueError("Invalid development/holdout counts")
    if len({r["pilot_id"] for r in split}) != 280 or len({r["turn_key"] for r in split}) != 280:
        raise ValueError("Duplicate source ID or key")
    dev = [r for r in split if r["split"] == "development"]
    if {r["session_id"] for r in dev} & {r["session_id"] for r in split if r["split"] == "locked_holdout"}:
        raise ValueError("Development/holdout session overlap")
    rows = read_csv(sheet_path)
    if len(rows) != 200 or [r["pilot_id"] for r in rows] != [r["pilot_id"] for r in dev]:
        raise ValueError("Clean sheet must contain the 200 ordered development IDs")
    if any(r["turn_key"] != s["turn_key"] or r["session_id"] != s["session_id"] for r, s in zip(rows, dev)):
        raise ValueError("Clean sheet source key/session mismatch")
    if len({r["turn_key"] for r in rows}) != 200:
        raise ValueError("Duplicate development source key")
    if any(any(token in key.lower() for token in ("score", "pretest", "posttest", "label", "rationale")) for key in rows[0]):
        raise ValueError("Outcome or label column in clean input")
    utterance_hashes = Counter()
    record_hashes = Counter()
    for row in rows:
        if any(key not in row for key in (*FIELDS, "trajectory_position")):
            raise ValueError("Missing clean input field")
        history = json.loads(row["prior_dialogue_json"])
        if not isinstance(history, list) or any(int(item["trajectory_position"]) >= int(row["trajectory_position"]) for item in history):
            raise ValueError("Future context in clean input")
        last_ai = next((item["content"] for item in reversed(history) if item["role"] == "ai_tutor"), "")
        if row["last_ai_response"] != last_ai:
            raise ValueError("Prior tutor text does not match history")
        if any(ASSESSMENT.search(row[key]) for key in FIELDS[1:]):
            raise ValueError("Explicit assessment/performance reference in clean input")
        utterance_hashes[sha(row["current_utterance"].encode())] += 1
        record_hashes[sha(json.dumps([row[key] for key in FIELDS[1:]], ensure_ascii=False).encode())] += 1
    manifest_path = batch_dir / "batch_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("phase") != "development" or manifest.get("source_keys_sha256") != SOURCE_KEYS_SHA256:
        raise ValueError("Batch manifest phase or source fingerprint mismatch")
    if manifest.get("clean_sheet_sha256") != sha(sheet_path.read_bytes()) or len(manifest.get("batches", [])) != 40:
        raise ValueError("Batch manifest sheet hash or batch count mismatch")
    prompt_ids = []
    for batch in manifest["batches"]:
        path = batch_dir / batch["file"]
        if path.parent.resolve() != batch_dir.resolve() or sha(path.read_bytes()) != batch["sha256"]:
            raise ValueError("Prompt path or file hash mismatch")
        payload = json.loads(path.read_text(encoding="utf-8").split("\nINPUT_JSON\n", 1)[1])
        records = payload["records"]
        if payload["batch_id"] != batch["batch_id"] or len(records) != 5:
            raise ValueError("Invalid prompt batch")
        if [r["pilot_id"] for r in records] != batch["pilot_ids"]:
            raise ValueError("Prompt IDs differ from manifest")
        prompt_ids.extend(batch["pilot_ids"])
        for record in records:
            if set(record) != set(FIELDS) or any(ASSESSMENT.search(record[key]) for key in FIELDS[1:]):
                raise ValueError("Prompt schema or explicit assessment reference")
    if prompt_ids != [r["pilot_id"] for r in rows]:
        raise ValueError("Prompt order differs from clean sheet")
    by_id = {r["pilot_id"]: r for r in rows}
    for batch in manifest["batches"]:
        payload = json.loads((batch_dir / batch["file"]).read_text(encoding="utf-8").split("\nINPUT_JSON\n", 1)[1])
        if any(any(record[key] != by_id[record["pilot_id"]][key] for key in FIELDS) for record in payload["records"]):
            raise ValueError("Prompt text differs from clean sheet")
    return {
        "status": "PASS_TECHNICAL_DEVELOPMENT_GATE",
        "source_keys_sha256": SOURCE_KEYS_SHA256,
        "development_records": 200,
        "holdout_records_not_exported": 80,
        "batches": 40,
        "clean_sheet_sha256": sha(sheet_path.read_bytes()),
        "batch_manifest_sha256": sha(manifest_path.read_bytes()),
        "duplicate_full_records": sum(n for n in record_hashes.values() if n > 1),
        "duplicate_current_utterances": sum(n for n in utterance_hashes.values() if n > 1),
        "explicit_assessment_hits": 0,
        "future_context_hits": 0,
        "semantic_review_complete": False,
        "holdout_prompt_accessed": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", type=Path, required=True)
    parser.add_argument("--clean-sheet", type=Path, required=True)
    parser.add_argument("--batches", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    report = verify(args.split, args.clean_sheet, args.batches)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
