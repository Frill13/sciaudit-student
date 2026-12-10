import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from score import read_jsonl, score_predictions


def subset(records, ids):
    return [record for record in records if record["instance_id"] in ids]


def compact_score(result):
    return {"count": result["count"], "verdict_accuracy": result["verdict_accuracy"],
            "evidence_micro": result["evidence_micro"], "evidence_macro": result["evidence_macro"],
            "verdict_macro_f1": result["verdict_macro_f1"],
            "verdict_f1_by_class": result["verdict_f1_by_class"]}


def run_stats(run, method):
    directory = ROOT / "logs" / run / method
    responses = []
    for path in directory.glob("*.json"):
        if path.name.startswith("_"):
            continue
        log = json.loads(path.read_text(encoding="utf-8"))
        if method == "baseline":
            responses.append(log["response"])
        else:
            responses.extend([log["verification_response"], log["self_check_response"]])
    responses = [response for response in responses if response is not None]
    usage = Counter()
    for response in responses:
        usage.update({key: value for key, value in response.get("usage", {}).items() if isinstance(value, (int, float))})
    return {"llm_calls": len(responses), "attempts": sum(response["attempts"] for response in responses),
            "latency_seconds": sum(response["latency_seconds"] for response in responses),
            "usage": dict(usage)}


def main():
    inputs = read_jsonl(ROOT / "data/submission/inputs.jsonl")
    final = read_jsonl(ROOT / "data/submission/final_annotations.jsonl")
    development = {record["instance_id"] for record in inputs if record["paper_id"] == "SCORE_2025"}
    holdout = {record["instance_id"] for record in inputs if record["paper_id"] == "FLAW_OR_ARTIFACT_2025"}
    paths = {
        "llm_full_article": "data/submission/llm_raw.jsonl",
        "agent": "data/submission/agent_raw.jsonl",
        "agent_no_self_check": "outputs/agent_no_self_check.jsonl",
        "llm_retrieved_context": "outputs/llm_retrieved_context.jsonl",
    }
    methods = {}
    for method, path in paths.items():
        predictions = read_jsonl(ROOT / path)
        methods[method] = {
            "overall": compact_score(score_predictions(final, predictions)),
            "development": compact_score(score_predictions(subset(final, development), subset(predictions, development))),
            "holdout": compact_score(score_predictions(subset(final, holdout), subset(predictions, holdout))),
        }
    comparison = json.loads((ROOT / "outputs/comparison.json").read_text(encoding="utf-8"))
    corrections = {"llm": comparison["llm"]["corrections"], "agent": comparison["agent"]["corrections"],
                   "human_minutes_difference_agent_minus_llm": comparison["human_minutes_difference_agent_minus_llm"]}
    self_check = {"instances": 0, "verdict_changes": 0, "evidence_changes": 0, "rationale_changes": 0,
                  "invalid_preliminary_bid_instances": 0}
    for run in ["dev-agent", "holdout-agent"]:
        for path in (ROOT / "logs" / run / "agent").glob("*.json"):
            if path.name.startswith("_"):
                continue
            log = json.loads(path.read_text(encoding="utf-8"))
            before = log["preliminary_prediction"]
            after = log["final_prediction"]
            self_check["instances"] += 1
            self_check["verdict_changes"] += before["verdict"] != after["verdict"]
            self_check["evidence_changes"] += set(before["predicted_eids"]) != set(after["predicted_eids"])
            self_check["rationale_changes"] += before["rationale_short"] != after["rationale_short"]
            self_check["invalid_preliminary_bid_instances"] += bool(log["invalid_preliminary_bids"])
    robustness = {}
    for run, path in [("r1", "outputs/robustness.json"), ("r2", "outputs/robustness_r2.json"), ("r3", "outputs/robustness_r3.json")]:
        data = json.loads((ROOT / path).read_text(encoding="utf-8"))
        robustness[run] = {name: {key: value for key, value in result.items() if key != "per_instance"}
                           for name, result in data.items()}
    aggregate_robustness = {}
    for transformation in ["claim_paraphrase", "article_format"]:
        aggregate_robustness[transformation] = {
            "verdict_unchanged": {"count": sum(robustness[run][transformation]["verdict_unchanged"]["count"] for run in robustness), "total": 24},
            "evidence_set_unchanged": {"count": sum(robustness[run][transformation]["evidence_set_unchanged"]["count"] for run in robustness), "total": 24},
            "rationale_unchanged": {"count": sum(robustness[run][transformation]["rationale_unchanged"]["count"] for run in robustness), "total": 24},
            "original_accuracy": {"correct": sum(robustness[run][transformation]["original_accuracy"]["correct"] for run in robustness), "total": 24},
            "variant_accuracy": {"correct": sum(robustness[run][transformation]["variant_accuracy"]["correct"] for run in robustness), "total": 24},
        }
    runs = ["dev-baseline", "holdout-baseline", "dev-agent", "holdout-agent", "ablation-no-self-check",
            "retrieved-context-baseline", "robustness-main", "robustness-r2", "robustness-r3"]
    compute = {run: run_stats(run, "baseline" if "baseline" in run else "agent") for run in runs}
    summary = {"methods": methods, "corrections": corrections, "self_check": self_check,
               "robustness_by_run": robustness, "robustness_aggregate": aggregate_robustness,
               "compute_by_run": compute}
    output = ROOT / "outputs/summary.json"
    output.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
