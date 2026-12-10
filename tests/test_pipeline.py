import json
import unittest
from pathlib import Path

from agent import run_agent
from baseline import run_baseline
from llm_client import extract_json_object
from paper_loader import load_paper
from retrieval import rank_blocks
from validation import validate_prediction


def prediction(eids=None, verdict="warranted", instance_id="demo_01"):
    return {"instance_id": instance_id, "verdict": verdict, "confidence": 0.8,
            "predicted_eids": eids or [], "issue_tags": [], "rationale_short": "Table 1 supports the claim."}


class FakeClient:
    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.calls = []

    def complete(self, system_prompt, user_prompt, temperature=0.0, max_tokens=1200):
        self.calls.append((system_prompt, user_prompt))
        content = self.outputs.pop(0)
        return {"content": content, "model": "fake", "requested_model": "fake",
                "usage": {"total_tokens": 10}, "attempts": 1, "latency_seconds": 0.01,
                "raw_response": {"choices": [{"message": {"content": content}}]}}


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.paper = load_paper("data/examples/SYNTH_P01.json")
        self.instance = json.loads(Path("data/examples/inputs.jsonl").read_text(encoding="utf-8"))
        self.config = {"baseline_full_paper": True, "top_k": 2, "numeric_boost": 1.0}

    def test_json_extraction(self):
        expected = prediction(["b003"])
        self.assertEqual(extract_json_object(json.dumps(expected)), expected)
        self.assertEqual(extract_json_object("```json\n" + json.dumps(expected) + "\n```"), expected)
        self.assertEqual(extract_json_object("Answer: " + json.dumps(expected)), expected)
        with self.assertRaises(ValueError):
            extract_json_object("not json")

    def test_numeric_retrieval(self):
        ranked = rank_blocks(self.paper, self.instance["claim"], top_k=2, numeric_boost=1.0)
        table = next(item for item in ranked if item["block"]["bid"] == "b003")
        self.assertIn("b003", [item["block"]["bid"] for item in ranked])
        self.assertGreaterEqual(table["numeric_matches"], 1)

    def test_unknown_bid_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unknown evidence"):
            validate_prediction(prediction(["b999"]), self.paper, "demo_01")

    def test_baseline_one_call(self):
        client = FakeClient([json.dumps(prediction(["b003"]))])
        result, log = run_baseline(self.instance, self.paper, client, self.config)
        self.assertEqual(result["predicted_eids"], ["b003"])
        self.assertEqual(len(client.calls), 1)
        self.assertIn("b003", log["supplied_bids"])

    def test_agent_self_check_corrects_bid(self):
        client = FakeClient([json.dumps(prediction(["b999"])), json.dumps(prediction(["b003"]))])
        result, log = run_agent(self.instance, self.paper, client, self.config)
        self.assertEqual(result["predicted_eids"], ["b003"])
        self.assertEqual(log["invalid_preliminary_bids"], ["b999"])
        self.assertTrue(log["changed_by_self_check"])
        self.assertEqual(len(client.calls), 2)

    def test_agent_without_self_check_uses_one_call(self):
        client = FakeClient([json.dumps(prediction(["b003"]))])
        config = dict(self.config, enable_self_check=False)
        result, log = run_agent(self.instance, self.paper, client, config)
        self.assertEqual(result["predicted_eids"], ["b003"])
        self.assertIsNone(log["self_check_response"])
        self.assertFalse(log["self_check_enabled"])
        self.assertEqual(len(client.calls), 1)


if __name__ == "__main__":
    unittest.main()
