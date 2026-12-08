"""Synthetic checks for the development-only reviewer inventory."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from e1b_consensus_audit import digest  # noqa: E402
from e1b_development_gate import inspect, run  # noqa: E402


class DevelopmentGateTests(unittest.TestCase):
    def make_pilot(self, root, *, duplicate=False, future=False):
        dev = root / "development"
        dev.mkdir()
        batches = []
        for i in range(40):
            bid = f"development-{i + 1:03d}"
            records = []
            for j in range(5):
                n = i * 5 + j + 1
                history = [{"trajectory_position": 2 if future and n == 1 else 0,
                            "text": "synthetic prior"}]
                records.append({"pilot_id": f"E1-{n:03d}",
                                "current_utterance": "same" if duplicate and n < 3 else f"synthetic {n}",
                                "last_ai_response": "You missed the pre-test." if n == 1 else "",
                                "prior_dialogue_json": json.dumps(history),
                                "task_context_text": "Synthetic task",
                                "trajectory_position": 1})
            content = ("PROMPT\nINPUT_JSON\n" + json.dumps({"batch_id": bid, "records": records})).encode()
            name = bid + ".prompt.txt"
            (dev / name).write_bytes(content)
            batches.append({"batch_id": bid, "file": name,
                            "pilot_ids": [r["pilot_id"] for r in records],
                            "prompt_file_sha256": digest(content)})
        (dev / "batch_manifest.json").write_text(json.dumps({"status": "PREPARED_UNLABELED",
            "phase": "development", "batches": batches}), encoding="utf-8")

    def test_inventory_detects_contamination_duplicates_and_future(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_pilot(root, duplicate=True, future=True)
            rows = inspect(root)
            self.assertEqual(len(rows), 200)
            self.assertEqual(rows[0]["assessment_fields"], "last_ai_response")
            self.assertEqual(rows[0]["future_context"], "YES")
            self.assertEqual(rows[0]["duplicate_utterance_hash"], "True")
            self.assertEqual(rows[1]["duplicate_utterance_hash"], "True")

    def test_private_output_only_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.make_pilot(root)
            with self.assertRaisesRegex(ValueError, "annotation_work"):
                run(root, root / "public.csv")
            out = root / "annotation_work" / "review.csv"
            result = run(root, out)
            self.assertEqual(result["assessment_reference_records"], 1)
            with out.open(encoding="utf-8", newline="") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 200)
            with self.assertRaises(FileExistsError):
                run(root, out)


if __name__ == "__main__":
    unittest.main()
