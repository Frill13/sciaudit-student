import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paper_loader import load_inputs, load_paper
from validation import validate_prediction, validate_schema


FILES = [
    "paper_sources.jsonl", "inputs.jsonl", "manual.jsonl", "llm_raw.jsonl",
    "llm_corrected.jsonl", "agent_raw.jsonl", "agent_corrected.jsonl",
    "reviews.jsonl", "final_annotations.jsonl",
]


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "submission")
    args = parser.parse_args()
    data_dir = args.data_dir if args.data_dir.is_absolute() else ROOT / args.data_dir
    errors = []
    warnings = []
    for name in FILES:
        if not (data_dir / name).exists():
            errors.append(f"Missing {name}")
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        raise SystemExit(1)
    try:
        inputs = load_inputs(data_dir / "inputs.jsonl")
        if not inputs:
            raise ValueError("inputs.jsonl is empty")
        input_map = {record["instance_id"]: record for record in inputs}
        papers = {}
        for instance in inputs:
            validate_schema(instance, "input", ROOT / "schemas")
            paper_id = instance["paper_id"]
            if paper_id not in papers:
                paper_path = ROOT / instance["article_path"]
                paper = load_paper(paper_path)
                validate_schema(paper, "paper", ROOT / "schemas")
                papers[paper_id] = paper
        if len(papers) < 2:
            warnings.append("Fewer than two papers; a separate holdout paper is required by the project plan")
        for name in FILES[2:]:
            records = read_jsonl(data_dir / name)
            kind = "review" if name == "reviews.jsonl" else ("prediction" if name in {"llm_raw.jsonl", "agent_raw.jsonl"} else "annotation")
            if not records and name == "reviews.jsonl":
                warnings.append("reviews.jsonl is empty: no independent human review is claimed")
                continue
            if not records:
                errors.append(f"{name} is empty")
                continue
            ids = [record["instance_id"] for record in records]
            if len(ids) != len(set(ids)):
                errors.append(f"{name}: duplicate instance_id")
            if set(ids) != set(input_map):
                errors.append(f"{name}: instance IDs differ from inputs.jsonl")
            for record in records:
                try:
                    validate_schema(record, kind, ROOT / "schemas")
                    instance_id = record["instance_id"]
                    if instance_id not in input_map:
                        continue
                    paper = papers[input_map[instance_id]["paper_id"]]
                    if kind == "prediction":
                        validate_prediction(record, paper, instance_id, ROOT / "schemas")
                    else:
                        field = "supporting_eids" if kind == "annotation" else "suggested_eids"
                        unknown = set(record.get(field, [])) - {b["bid"] for b in paper["blocks"]}
                        if unknown:
                            errors.append(f"{name}/{instance_id}: unknown bid(s) {sorted(unknown)}")
                except (ValueError, KeyError) as exc:
                    errors.append(f"{name}: {exc}")
        if read_jsonl(data_dir / "reviews.jsonl"):
            warnings.append("Review entries must represent a genuinely independent reviewer; model QA is not a substitute")
    except (ValueError, KeyError, json.JSONDecodeError) as exc:
        errors.append(str(exc))
    for warning in warnings:
        print(f"WARNING: {warning}")
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        raise SystemExit(1)
    print(f"OK: submission structure checked for {len(inputs)} claims in {len(papers)} papers")


if __name__ == "__main__":
    main()
