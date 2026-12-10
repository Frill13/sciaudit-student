import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from validation import validate_schema


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def mean(values):
    values = [value for value in values if value is not None]
    return sum(values) / len(values) if values else None


def score_predictions(gold_records, pred_records):
    gold = {record["instance_id"]: record for record in gold_records}
    pred = {record["instance_id"]: record for record in pred_records}
    if len(gold) != len(gold_records) or len(pred) != len(pred_records):
        raise ValueError("Duplicate instance_id")
    if set(gold) != set(pred):
        raise ValueError("Gold and prediction instance IDs differ")
    per_instance = []
    verdict_confusion = Counter()
    true_positive = false_positive = false_negative = 0
    for instance_id in sorted(gold):
        expected = gold[instance_id]
        actual = pred[instance_id]
        expected_eids = set(expected["supporting_eids"])
        actual_eids = set(actual["predicted_eids"])
        tp = len(expected_eids & actual_eids)
        fp = len(actual_eids - expected_eids)
        fn = len(expected_eids - actual_eids)
        true_positive += tp
        false_positive += fp
        false_negative += fn
        verdict_confusion[(expected["verdict"], actual["verdict"])] += 1
        per_instance.append({
            "instance_id": instance_id,
            "gold_verdict": expected["verdict"],
            "predicted_verdict": actual["verdict"],
            "verdict_correct": expected["verdict"] == actual["verdict"],
            "evidence_precision": tp / (tp + fp) if tp + fp else None,
            "evidence_recall": tp / (tp + fn) if tp + fn else None,
            "tp": tp, "fp": fp, "fn": fn,
        })
    labels = sorted({record["verdict"] for record in gold_records} | {record["verdict"] for record in pred_records})
    f1_by_class = {}
    for label in labels:
        tp = verdict_confusion[(label, label)]
        fp = sum(count for (expected, actual), count in verdict_confusion.items() if actual == label and expected != label)
        fn = sum(count for (expected, actual), count in verdict_confusion.items() if expected == label and actual != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1_by_class[label] = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    correct = sum(row["verdict_correct"] for row in per_instance)
    return {
        "count": len(per_instance),
        "verdict_accuracy": {"correct": correct, "total": len(per_instance),
                             "value": correct / len(per_instance) if per_instance else None},
        "evidence_micro": {
            "tp": true_positive, "fp": false_positive, "fn": false_negative,
            "precision": true_positive / (true_positive + false_positive) if true_positive + false_positive else None,
            "recall": true_positive / (true_positive + false_negative) if true_positive + false_negative else None,
        },
        "evidence_macro": {
            "precision": mean([row["evidence_precision"] for row in per_instance]),
            "recall": mean([row["evidence_recall"] for row in per_instance]),
        },
        "verdict_f1_by_class": f1_by_class,
        "verdict_macro_f1": mean(list(f1_by_class.values())),
        "confusion": [{"gold": expected, "predicted": actual, "count": count}
                      for (expected, actual), count in sorted(verdict_confusion.items())],
        "per_instance": per_instance,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gold", type=Path, required=True)
    parser.add_argument("--pred", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    gold = read_jsonl(args.gold)
    pred = read_jsonl(args.pred)
    for record in gold:
        validate_schema(record, "annotation", ROOT / "schemas")
    for record in pred:
        validate_schema(record, "prediction", ROOT / "schemas")
    result = score_predictions(gold, pred)
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
