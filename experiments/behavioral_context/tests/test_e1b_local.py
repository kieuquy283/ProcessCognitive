"""Synthetic protocol tests; no StudentBench text or model calls."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import e1b_local as e


class E1BLocalTests(unittest.TestCase):
    def test_complete_private_handoff_and_rejections(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            manifest = []
            sheet = []
            for i in range(280):
                pid = f"E1-{i+1:03d}"
                split = "development" if i < 200 else "locked_holdout"
                sid = f"session-{i//5}"
                key = f"key-{i:03d}"
                manifest.append(dict(pilot_id=pid, turn_key=key, session_id=sid, split=split))
                sheet.append(dict(pilot_id=pid, turn_key=key, session_id=sid,
                                  trajectory_position="2", current_utterance="Why?",
                                  last_ai_response="", prior_dialogue_json="[]",
                                  task_context_text="Synthetic GRE problem", label="", rationale=""))
            digest = e.sha("\n".join(sorted(r["turn_key"] for r in manifest)).encode())
            original = e.SOURCE_HASH
            e.SOURCE_HASH = digest
            try:
                with (root / "manifest.csv").open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=manifest[0]); w.writeheader(); w.writerows(manifest)
                with (root / "sheet.csv").open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=sheet[0]); w.writeheader(); w.writerows(sheet)
                (root / "summary.json").write_text(json.dumps({"selected_keys_sha256": digest}))
                prep = SimpleNamespace(manifest=root / "manifest.csv", summary=root / "summary.json",
                    sheet=root / "sheet.csv", out=root / "batches", phase="development",
                    freeze_manifest=None, batch_size=5)
                e.prepare(prep)
                batches = e.read_json(root / "batches/batch_manifest.json")
                self.assertEqual(len(batches["batches"]), 40)
                sheet[0]["last_ai_response"] = "You missed this on your pre-test."
                with (root / "sheet.csv").open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=sheet[0]); w.writeheader(); w.writerows(sheet)
                with self.assertRaisesRegex(ValueError, "Assessment/performance reference"):
                    e.prepare(SimpleNamespace(**{**vars(prep), "out": root / "blocked-batches"}))
                self.assertFalse((root / "blocked-batches").exists())
                sheet[0]["last_ai_response"] = "Your previous score was low."
                with (root / "sheet.csv").open("w", newline="") as f:
                    w = csv.DictWriter(f, fieldnames=sheet[0]); w.writeheader(); w.writerows(sheet)
                with self.assertRaisesRegex(ValueError, "performance reference"):
                    e.prepare(SimpleNamespace(**{**vars(prep), "out": root / "blocked-performance"}))
                outputs = []
                for judge, family, model in (("A", "openai", "gpt-6.2-astra"),
                                             ("B", "google", "gemini-4-hydrogen")):
                    response_dir = root / f"responses-{judge}"
                    response_dir.mkdir()
                    for batch in batches["batches"]:
                        labels = [dict(pilot_id=pid, primary_label="EXPLANATION_REQUEST",
                                       secondary_label=None, confidence="high", evidence="Asks why")
                                  for pid in batch["pilot_ids"]]
                        (response_dir / f"{batch['batch_id']}.json").write_text(json.dumps({"batch_id": batch["batch_id"], "labels": labels}))
                    result = root / f"{judge}.json"
                    evidence = root / f"model-{judge}.txt"
                    evidence.write_text(f"Synthetic selected model {model}")
                    e.import_run(SimpleNamespace(batch_manifest=root / "batches/batch_manifest.json",
                        responses=response_dir, judge=judge, family=family, model_id=model,
                        model_evidence=str(evidence), run_id=f"run-{judge}", out=result))
                    outputs.append(result)
                report = root / "audit.json"
                e.audit(SimpleNamespace(a=outputs[0], b=outputs[1], out=report))
                metrics = e.read_json(report)
                self.assertEqual(metrics["n"], 200)
                self.assertEqual(metrics["raw_agreement"], 1)
                self.assertIsNone(metrics["cohen_kappa_including_dispositions"])
                self.assertEqual(metrics["either_abstention_rate"], 0)
                bad = {"batch_id": "development-001", "labels": [{"pilot_id": "wrong"}] * 5}
                with self.assertRaises(ValueError):
                    e.validate_response(bad, batches["batches"][0])
                with self.assertRaises(ValueError):
                    e.prepare(SimpleNamespace(**{**vars(prep), "phase": "locked_holdout"}))
            finally:
                e.SOURCE_HASH = original


if __name__ == "__main__":
    unittest.main()
