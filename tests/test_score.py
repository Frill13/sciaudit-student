import unittest

from score import score_predictions


def gold(instance_id, verdict, eids):
    return {"instance_id": instance_id, "method": "final", "verdict": verdict,
            "supporting_eids": eids, "rationale": "checked", "annotator_id": "a",
            "reviewer_id": None, "changes_from_raw": [], "review_status": "resolved",
            "human_minutes": 1.0}


def pred(instance_id, verdict, eids):
    return {"instance_id": instance_id, "verdict": verdict, "confidence": 0.5,
            "predicted_eids": eids, "issue_tags": [], "rationale_short": "prediction"}


class ScoreTests(unittest.TestCase):
    def test_counts_and_metrics(self):
        result = score_predictions(
            [gold("a", "warranted", ["b1", "b2"]), gold("b", "contradicted", ["b3"])],
            [pred("a", "warranted", ["b2", "b4"]), pred("b", "warranted", [])],
        )
        self.assertEqual(result["verdict_accuracy"], {"correct": 1, "total": 2, "value": 0.5})
        self.assertEqual(result["evidence_micro"], {"tp": 1, "fp": 1, "fn": 2, "precision": 0.5, "recall": 1 / 3})
        self.assertIn("warranted", result["verdict_f1_by_class"])
        self.assertIn("contradicted", result["verdict_f1_by_class"])

    def test_empty_evidence_is_not_fake_perfect_precision(self):
        result = score_predictions([gold("a", "insufficient", [])], [pred("a", "insufficient", [])])
        self.assertIsNone(result["evidence_micro"]["precision"])
        self.assertIsNone(result["evidence_macro"]["recall"])

    def test_id_mismatch_rejected(self):
        with self.assertRaises(ValueError):
            score_predictions([gold("a", "warranted", [])], [pred("b", "warranted", [])])


if __name__ == "__main__":
    unittest.main()
