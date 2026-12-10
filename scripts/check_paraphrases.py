import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from llm_client import OpenAICompatibleClient, extract_json_object


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="glm-5.3-flash")
    parser.add_argument("--output", type=Path, default=ROOT / "logs" / "paraphrase_checks.jsonl")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(f"Refusing to overwrite {args.output}")
    config = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    client = OpenAICompatibleClient.from_env(config, args.model)
    inputs = {r["instance_id"]: r for r in read_jsonl(ROOT / "data/submission/inputs.jsonl")}
    variants = {r["instance_id"]: r for r in read_jsonl(ROOT / "data/robustness/inputs.jsonl")}
    manifest_path = ROOT / "data/robustness/manifest.jsonl"
    manifest = read_jsonl(manifest_path)
    checks = []
    for entry in manifest:
        if entry["transformation"] != "claim_paraphrase":
            continue
        source = inputs[entry["source_instance_id"]]["claim"]["text"]
        variant = variants[entry["variant_instance_id"]]["claim"]["text"]
        prompt = ("Decide whether two scientific claims are semantically equivalent. Check entities, models, datasets, "
                  "metrics, every number, comparison direction, experimental conditions and scope. Return only JSON: "
                  "{\"equivalent\": true/false, \"differences\": []}. List every semantic difference; an empty list is required when equivalent.\n\n"
                  f"ORIGINAL:\n{source}\n\nPARAPHRASE:\n{variant}")
        response = client.complete("You are a strict scientific paraphrase checker.", prompt,
                                   temperature=config.get("temperature"), max_tokens=400)
        parsed = extract_json_object(response["content"])
        equivalent = parsed.get("equivalent") is True and not parsed.get("differences")
        entry["semantic_equivalence_checked"] = equivalent
        entry["checked_by"] = f"{args.model} model-assisted semantic QA, not human review"
        checks.append({"source_instance_id": entry["source_instance_id"],
                       "variant_instance_id": entry["variant_instance_id"],
                       "equivalent": equivalent, "checker_output": parsed, "response": response})
        print(entry["variant_instance_id"], equivalent)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("".join(json.dumps(check, ensure_ascii=False) + "\n" for check in checks), encoding="utf-8")
    manifest_path.write_text("".join(json.dumps(entry, ensure_ascii=False) + "\n" for entry in manifest), encoding="utf-8")
    if not all(check["equivalent"] for check in checks):
        raise SystemExit("At least one paraphrase failed; inspect logs before running robustness")


if __name__ == "__main__":
    main()
