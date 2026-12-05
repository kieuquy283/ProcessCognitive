#!/usr/bin/env python3
"""Reproduce E1B development checks and write a PRIVATE consensus review sheet.

The output contains pilot IDs, judge labels and short evidence notes. Keep it in
ignored annotation_work/. This script never loads the locked holdout split.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from e1b_local import DISPOSITIONS, LABELS, kappa, read_json


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_rows(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_development(pilot: Path):
    manifest_path = pilot / "development" / "batch_manifest.json"
    manifest = read_json(manifest_path)
    if manifest.get("phase") != "development" or len(manifest.get("batches", [])) != 40:
        raise ValueError("Expected 40 development batches; holdout is forbidden")
    records = {}
    ordered = []
    for batch in manifest["batches"]:
        file = pilot / "development" / batch["file"]
        raw = file.read_bytes()
        if digest(raw) != batch["prompt_file_sha256"]:
            raise ValueError(f"Prompt hash mismatch: {file.name}")
        try:
            payload = json.loads(raw.decode("utf-8").split("\nINPUT_JSON\n", 1)[1])
        except (IndexError, ValueError) as exc:
            raise ValueError(f"Invalid prompt payload: {file.name}") from exc
        ids = [record["pilot_id"] for record in payload["records"]]
        if payload["batch_id"] != batch["batch_id"] or ids != batch["pilot_ids"]:
            raise ValueError(f"Batch ID mismatch: {file.name}")
        for record in payload["records"]:
            key = record["pilot_id"]
            if key in records:
                raise ValueError(f"Duplicate prompt ID: {key}")
            records[key] = record
            ordered.append(key)
    if len(ordered) != 200:
        raise ValueError("Expected exactly 200 development prompts")
    return manifest, ordered, records


def signals(record: dict, label: str, a: dict, b: dict) -> list[str]:
    """Conservative screening flags, not automatic adjudications."""
    utterance = " ".join(record["current_utterance"].split())
    lower = utterance.lower()
    flags = []
    words = re.findall(r"\w+", lower)
    question = "?" in utterance
    if label == "REASONING_PRESENTATION":
        if len(words) <= 5 and not re.search(r"\b(because|since|therefore|so|if|means|equals|factor|add|subtract|multiply|divide)\b|[=<>]", lower):
            flags.append("short_answer_or_bare_choice")
        if len(words) <= 5 and re.search(r"[=<>]", lower):
            flags.append("short_equation_needs_step_review")
        if question:
            flags.append("reasoning_with_question")
        if re.search(r"\b(think|guess|pick|choose|answer|choice|would be)\b", lower):
            flags.append("answer_attempt_check_reasoning_threshold")
    if label == "VERIFICATION":
        if not question and not re.search(r"\b(check|verify|correct|right|confirm|sure)\b", lower):
            flags.append("verification_without_explicit_check")
        if re.search(r"\b(why|how|what does|define|explain)\b", lower):
            flags.append("verification_vs_explanation")
    if label == "EXPLANATION_REQUEST":
        if not question and not re.search(r"\b(how|why|explain|define|help|show|walk|teach|meaning|mean|formula|understand|start|approach)\b", lower):
            flags.append("implicit_explanation_request")
        if re.search(r"\b(is|does|would|could|should|right|correct)\b", lower) and question:
            flags.append("explanation_vs_verification")
    if label == "ANSWER_REQUEST":
        if not re.search(r"\b(answer|solution|solve|tell me|give me)\b", lower) or len(words) > 25:
            flags.append("possible_copied_task_or_implicit_answer_request")
    if label == "INTERACTION_MANAGEMENT":
        if re.search(r"\b(answer|because|why|how|what does|correct|wrong|disagree)\b", lower):
            flags.append("interaction_vs_content")
        if len(words) <= 3:
            flags.append("brief_acknowledgment_needs_context")
    if label == "UNCLEAR":
        if question or re.search(r"\b(help|explain|check|next|move|answer|because|why|how)\b", lower):
            flags.append("unclear_with_possible_function")
        if len(words) <= 5:
            flags.append("short_ambiguous_utterance")
    if label == "REVISION" and not re.search(r"\b(actually|instead|wrong|change|changed|rather|correction|then)\b", lower):
        flags.append("revision_needs_prior_comparison")
    if a["secondary_label"] != b["secondary_label"]:
        flags.append("secondary_label_disagreement")
    if "low" in (a["confidence"], b["confidence"]):
        flags.append("low_confidence")
    if re.search(r"\b(?:pre[ -]?test|post[ -]?test)\b", " ".join(str(record.get(k, "")) for k in ("current_utterance", "last_ai_response", "prior_dialogue_json", "task_context_text")), re.I):
        flags.append("assessment_reference_in_prompt")
    return flags


def run(pilot: Path, out: Path):
    if "annotation_work" not in {part.lower() for part in out.resolve().parts}:
        raise ValueError("Private review output must stay under ignored annotation_work/")
    manifest, ids, records = load_development(pilot)
    a, b = (read_json(pilot / f"{judge}-development.json") for judge in ("A", "B"))
    audit = read_json(pilot / "development-audit.json")
    comparison = read_rows(pilot / "development-comparison.csv")
    for obj, judge in ((a, "A"), (b, "B")):
        if obj["judge"] != judge or obj["phase"] != "development" or obj["batch_manifest_sha256"] != digest((pilot / "development" / "batch_manifest.json").read_bytes()):
            raise ValueError(f"Judge {judge} provenance mismatch")
        for key in ("rubric_sha256", "prompt_sha256", "source_keys_sha256"):
            if obj[key] != manifest[key]:
                raise ValueError(f"Judge {judge} {key} mismatch")
    if a["run_id"] == b["run_id"] or len(comparison) != 200:
        raise ValueError("Run independence or comparison coverage mismatch")
    aa, bb = a["labels"], b["labels"]
    if [row["pilot_id"] for row in aa] != ids or [row["pilot_id"] for row in bb] != ids or [row["pilot_id"] for row in comparison] != ids:
        raise ValueError("ID/order mismatch across prompt and results")
    primary_a = [row["primary_label"] for row in aa]
    primary_b = [row["primary_label"] for row in bb]
    agreement, kap = kappa(primary_a, primary_b)
    if abs(agreement - audit["raw_agreement"]) > 1e-12 or abs(kap - audit["cohen_kappa_including_dispositions"]) > 1e-12:
        raise ValueError("Audit metrics mismatch")
    reviewed = []
    counts = Counter()
    for pid, ar, br, cr in zip(ids, aa, bb, comparison):
        match = ar["primary_label"] == br["primary_label"]
        for prefix, row in (("A", ar), ("B", br)):
            for key in ("primary_label", "secondary_label", "confidence"):
                if cr[f"{prefix}_{key}"] != (row[key] or ""):
                    raise ValueError(f"Comparison mismatch {pid} {prefix}_{key}")
        if cr["primary_match"].lower() != str(match).lower():
            raise ValueError(f"Comparison match mismatch {pid}")
        if not match:
            continue
        label = ar["primary_label"]
        flags = signals(records[pid], label, ar, br)
        counts[label] += 1
        reviewed.append({"pilot_id": pid, "consensus_primary": label,
                         "A_secondary": ar["secondary_label"] or "", "B_secondary": br["secondary_label"] or "",
                         "A_confidence": ar["confidence"], "B_confidence": br["confidence"],
                         "screening_flags": "|".join(flags),
                         "review_status": "NEEDS_HUMAN_CONTEXT_REVIEW" if flags else "SCREENED_NO_FLAG",
                         "researcher_decision": "", "researcher_reason": ""})
    if len(reviewed) != 179 or sum(x in LABELS and x == y for x, y in zip(primary_a, primary_b)) != 167:
        raise ValueError("Baseline coverage differs from 179/167")
    if out.exists():
        raise FileExistsError(f"Refusing to overwrite private review: {out}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(reviewed[0]))
        writer.writeheader()
        writer.writerows(reviewed)
    return {"development_prompts_read": len(ids), "consensus_screened": len(reviewed),
            "flagged_for_context_review": sum(bool(r["screening_flags"]) for r in reviewed),
            "consensus_by_label": dict(counts), "baseline_agreement": agreement,
            "baseline_kappa": kap, "private_review": str(out)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", type=Path, required=True, help="Private annotation_work/e1b directory")
    parser.add_argument("--out", type=Path, required=True, help="Private, ignored review CSV")
    args = parser.parse_args()
    print(json.dumps(run(args.pilot, args.out), indent=2))


if __name__ == "__main__":
    main()
