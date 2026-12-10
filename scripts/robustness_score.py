import argparse
import json
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/robustness/manifest.jsonl")
    parser.add_argument("--original", type=Path, default=ROOT / "data/submission/agent_raw.jsonl")
    parser.add_argument("--variants", type=Path, default=ROOT / "data/robustness/predictions.jsonl")
    parser.add_argument("--gold", type=Path, default=ROOT / "data/submission/final_annotations.jsonl")
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/robustness.json")
    args = parser.parse_args()
    manifest = read_jsonl(args.manifest)
    original = {r["instance_id"]: r for r in read_jsonl(args.original)}
    variants = {r["instance_id"]: r for r in read_jsonl(args.variants)}
    gold = {r["instance_id"]: r for r in read_jsonl(args.gold)}
    grouped = defaultdict(list)
    for entry in manifest:
        if not entry["semantic_equivalence_checked"]:
            raise ValueError(f"Unchecked transformation: {entry['variant_instance_id']}")
        before = original[entry["source_instance_id"]]
        after = variants[entry["variant_instance_id"]]
        reference = gold[entry["source_instance_id"]]
        grouped[entry["transformation"]].append({
            "source_instance_id": entry["source_instance_id"],
            "variant_instance_id": entry["variant_instance_id"],
            "verdict_same": before["verdict"] == after["verdict"],
            "evidence_same": set(before["predicted_eids"]) == set(after["predicted_eids"]),
            "rationale_same": before["rationale_short"] == after["rationale_short"],
            "original_correct": before["verdict"] == reference["verdict"],
            "variant_correct": after["verdict"] == reference["verdict"],
        })
    result = {}
    for transformation, rows in grouped.items():
        count = len(rows)
        result[transformation] = {
            "count": count,
            "verdict_unchanged": {"count": sum(r["verdict_same"] for r in rows), "total": count},
            "evidence_set_unchanged": {"count": sum(r["evidence_same"] for r in rows), "total": count},
            "rationale_unchanged": {"count": sum(r["rationale_same"] for r in rows), "total": count},
            "original_accuracy": {"correct": sum(r["original_correct"] for r in rows), "total": count},
            "variant_accuracy": {"correct": sum(r["variant_correct"] for r in rows), "total": count},
            "per_instance": rows,
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
