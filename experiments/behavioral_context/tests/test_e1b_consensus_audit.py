"""Synthetic checks for development-only E1B consensus screening."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from e1b_consensus_audit import digest, load_development, signals  # noqa: E402


class ConsensusAuditTests(unittest.TestCase):
    def test_conflicting_bare_answer_and_explicit_check(self):
        judge = {"secondary_label": None, "confidence": "high"}
        bare = {"current_utterance": "7"}
        self.assertIn("short_answer_or_bare_choice", signals(bare, "REASONING_PRESENTATION", judge, judge))
        self.assertIn("short_ambiguous_utterance", signals(bare, "UNCLEAR", judge, judge))
        check = {"current_utterance": "Is 7 right?"}
        self.assertNotIn("verification_without_explicit_check", signals(check, "VERIFICATION", judge, judge))

    def test_only_development_batches_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dev = root / "development"
            dev.mkdir()
            manifest = {"phase": "locked_holdout", "batches": []}
            (dev / "batch_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "holdout is forbidden"):
                load_development(root)

    def test_prompt_hash_and_batch_id_are_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dev = root / "development"
            dev.mkdir()
            batches = []
            for i in range(40):
                bid = f"development-{i + 1:03d}"
                ids = [f"E1-{i * 5 + j + 1:03d}" for j in range(5)]
                data = {"batch_id": bid, "records": [{"pilot_id": x, "current_utterance": "synthetic"} for x in ids]}
                name = bid + ".prompt.txt"
                raw = ("PROMPT\nINPUT_JSON\n" + json.dumps(data)).encode()
                (dev / name).write_bytes(raw)
                batches.append({"batch_id": bid, "file": name, "pilot_ids": ids, "prompt_file_sha256": digest(raw)})
            (dev / "batch_manifest.json").write_text(json.dumps({"phase": "development", "batches": batches}), encoding="utf-8")
            _, ids, records = load_development(root)
            self.assertEqual(len(ids), 200)
            self.assertEqual(len(records), 200)
            batches[0]["prompt_file_sha256"] = "0" * 64
            (dev / "batch_manifest.json").write_text(json.dumps({"phase": "development", "batches": batches}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Prompt hash mismatch"):
                load_development(root)


if __name__ == "__main__":
    unittest.main()
