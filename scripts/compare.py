import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from score import read_jsonl, score_predictions


def correction_stats(raw_records, corrected_records):
    raw = {record["instance_id"]: record for record in raw_records}
    corrected = {record["instance_id"]: record for record in corrected_records}
    if set(raw) != set(corrected):
        raise ValueError("Raw and corrected instance IDs differ")
    rows = []
    for instance_id in sorted(raw):
        before = raw[instance_id]
        after = corrected[instance_id]
        verdict_changed = before["verdict"] != after["verdict"]
        evidence_changed = set(before["predicted_eids"]) != set(after["supporting_eids"])
        rationale_changed = before["rationale_short"] != after["rationale"]
        rows.append({"instance_id": instance_id, "verdict_changed": verdict_changed,
                     "evidence_changed": evidence_changed, "rationale_changed": rationale_changed,
                     "any_change": verdict_changed or evidence_changed or rationale_changed,
                     "human_minutes": after["human_minutes"]})
    minutes = [row["human_minutes"] for row in rows]
    return {"verdict_changes": sum(row["verdict_changed"] for row in rows),
            "evidence_changes": sum(row["evidence_changed"] for row in rows),
            "rationale_changes": sum(row["rationale_changed"] for row in rows),
            "any_changes": sum(row["any_change"] for row in rows), "total": len(rows),
            "human_minutes_total": sum(minutes),
            "human_minutes_mean": statistics.mean(minutes) if minutes else None,
            "human_minutes_median": statistics.median(minutes) if minutes else None,
            "per_instance": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", type=Path, default=ROOT / "data/submission/final_annotations.jsonl")
    parser.add_argument("--llm-raw", type=Path, default=ROOT / "data/submission/llm_raw.jsonl")
    parser.add_argument("--llm-corrected", type=Path, default=ROOT / "data/submission/llm_corrected.jsonl")
    parser.add_argument("--agent-raw", type=Path, default=ROOT / "data/submission/agent_raw.jsonl")
    parser.add_argument("--agent-corrected", type=Path, default=ROOT / "data/submission/agent_corrected.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/comparison.json")
    args = parser.parse_args()
    gold = read_jsonl(args.gold)
    llm_raw = read_jsonl(args.llm_raw)
    agent_raw = read_jsonl(args.agent_raw)
    llm_corrected = read_jsonl(args.llm_corrected)
    agent_corrected = read_jsonl(args.agent_corrected)
    result = {
        "llm": {"raw_vs_final": score_predictions(gold, llm_raw),
                "corrections": correction_stats(llm_raw, llm_corrected)},
        "agent": {"raw_vs_final": score_predictions(gold, agent_raw),
                  "corrections": correction_stats(agent_raw, agent_corrected)},
    }
    result["human_minutes_difference_agent_minus_llm"] = (
        result["agent"]["corrections"]["human_minutes_total"] - result["llm"]["corrections"]["human_minutes_total"])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
