import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from paper_loader import load_inputs, load_paper
from validation import SCHEMA_FILES, validate_prediction, validate_schema


def records_from(path):
    if path.suffix == ".json":
        return [json.loads(path.read_text(encoding="utf-8"))]
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--kind", choices=sorted(SCHEMA_FILES), required=True)
    parser.add_argument("--path", type=Path, required=True)
    parser.add_argument("--inputs", type=Path)
    args = parser.parse_args()
    records = records_from(args.path)
    for record in records:
        validate_schema(record, args.kind, ROOT / "schemas")
    ids = [record["instance_id"] for record in records if "instance_id" in record]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate instance_id")
    if args.inputs and args.kind in {"prediction", "annotation", "review"}:
        inputs = {record["instance_id"]: record for record in load_inputs(args.inputs)}
        papers = {}
        for record in records:
            instance_id = record["instance_id"]
            if instance_id not in inputs:
                raise ValueError(f"No input for {instance_id}")
            instance = inputs[instance_id]
            if instance["paper_id"] not in papers:
                papers[instance["paper_id"]] = load_paper(ROOT / instance["article_path"])
            paper = papers[instance["paper_id"]]
            if args.kind == "prediction":
                validate_prediction(record, paper, instance_id, ROOT / "schemas")
            else:
                field = "supporting_eids" if args.kind == "annotation" else "suggested_eids"
                unknown = sorted(set(record.get(field, [])) - {b["bid"] for b in paper["blocks"]})
                if unknown:
                    raise ValueError(f"{instance_id}: unknown {field}: {unknown}")
    elif args.kind == "prediction":
        raise ValueError("Prediction validation requires --inputs so bid references can be checked")
    print(f"OK: {len(records)} {args.kind} record(s) in {args.path}")


if __name__ == "__main__":
    main()
