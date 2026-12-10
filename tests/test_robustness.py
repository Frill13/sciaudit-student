import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import robustness_score


class RobustnessTests(unittest.TestCase):
    def test_rationale_stability_is_separate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = root / "manifest.jsonl"
            original = root / "original.jsonl"
            variants = root / "variants.jsonl"
            gold = root / "gold.jsonl"
            output = root / "output.json"
            manifest.write_text(json.dumps({"source_instance_id": "a", "variant_instance_id": "a_r",
                                            "transformation": "claim_paraphrase",
                                            "semantic_equivalence_checked": True, "checked_by": "fixture"}) + "\n")
            original.write_text(json.dumps({"instance_id": "a", "verdict": "warranted", "confidence": 1.0,
                                            "predicted_eids": ["b1"], "issue_tags": [], "rationale_short": "old"}) + "\n")
            variants.write_text(json.dumps({"instance_id": "a_r", "verdict": "warranted", "confidence": 1.0,
                                            "predicted_eids": ["b1"], "issue_tags": [], "rationale_short": "new"}) + "\n")
            gold.write_text(json.dumps({"instance_id": "a", "verdict": "warranted", "supporting_eids": ["b1"]}) + "\n")
            argv = sys.argv
            try:
                sys.argv = ["robustness_score.py", "--manifest", str(manifest), "--original", str(original),
                            "--variants", str(variants), "--gold", str(gold), "--output", str(output)]
                with redirect_stdout(io.StringIO()):
                    robustness_score.main()
            finally:
                sys.argv = argv
            result = json.loads(output.read_text())["claim_paraphrase"]
            self.assertEqual(result["verdict_unchanged"]["count"], 1)
            self.assertEqual(result["evidence_set_unchanged"]["count"], 1)
            self.assertEqual(result["rationale_unchanged"]["count"], 0)


if __name__ == "__main__":
    unittest.main()
