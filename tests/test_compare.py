import unittest

from compare import correction_stats


class CompareTests(unittest.TestCase):
    def test_rationale_only_change_counts(self):
        raw = [{"instance_id": "a", "verdict": "warranted", "predicted_eids": ["b1"], "rationale_short": "old"}]
        corrected = [{"instance_id": "a", "verdict": "warranted", "supporting_eids": ["b1"],
                      "rationale": "new", "human_minutes": 2.0}]
        result = correction_stats(raw, corrected)
        self.assertEqual(result["rationale_changes"], 1)
        self.assertEqual(result["any_changes"], 1)
        self.assertEqual(result["verdict_changes"], 0)
        self.assertEqual(result["evidence_changes"], 0)


if __name__ == "__main__":
    unittest.main()
