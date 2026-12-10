import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))

from agent import run_agent
from baseline import run_baseline
from llm_client import OpenAICompatibleClient
from paper_loader import load_inputs, load_paper
from validation import validate_schema


def write_new_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def write_new_jsonl(path, records):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8").strip():
        raise FileExistsError(f"Refusing to overwrite nonempty JSONL: {path}")
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=["baseline", "agent"], required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=ROOT / "config.json")
    parser.add_argument("--model")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--only", help="Comma-separated instance IDs")
    parser.add_argument("--run-name")
    args = parser.parse_args()
    if args.output.exists() and args.output.read_text(encoding="utf-8").strip():
        raise FileExistsError(f"Refusing to overwrite nonempty raw output: {args.output}")
    config = json.loads(args.config.read_text(encoding="utf-8"))
    records = load_inputs(args.input)
    if args.only:
        selected = set(args.only.split(","))
        records = [record for record in records if record["instance_id"] in selected]
    if args.limit is not None:
        records = records[:args.limit]
    if not records:
        raise ValueError("No input records selected")
    run_name = args.run_name or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    log_dir = ROOT / "logs" / run_name / args.method
    client = OpenAICompatibleClient.from_env(config, args.model)
    papers = {}
    predictions = []
    for record in records:
        validate_schema(record, "input", ROOT / "schemas")
        paper_id = record["paper_id"]
        if paper_id not in papers:
            paper = load_paper(ROOT / record["article_path"])
            validate_schema(paper, "paper", ROOT / "schemas")
            papers[paper_id] = paper
        paper = papers[paper_id]
        runner = run_baseline if args.method == "baseline" else run_agent
        prediction, log = runner(record, paper, client, config)
        predictions.append(prediction)
        write_new_json(log_dir / f"{record['instance_id']}.json", log)
        print(f"{record['instance_id']}: {prediction['verdict']} {prediction['predicted_eids']}")
    write_new_jsonl(args.output, predictions)
    usage = Counter()
    for path in log_dir.glob("*.json"):
        log = json.loads(path.read_text(encoding="utf-8"))
        responses = [log["response"]] if args.method == "baseline" else [log["verification_response"], log["self_check_response"]]
        for response in responses:
            if response is not None:
                usage.update({key: value for key, value in response.get("usage", {}).items() if isinstance(value, (int, float))})
    metadata = {
        "run_name": run_name,
        "method": args.method,
        "input": str(args.input),
        "output": str(args.output),
        "config": config,
        "requested_model": client.model,
        "instance_ids": [record["instance_id"] for record in records],
        "usage_total": dict(usage),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    write_new_json(log_dir / "_run.json", metadata)
    print(f"Wrote {len(predictions)} predictions to {args.output}; logs: {log_dir}")


if __name__ == "__main__":
    main()
