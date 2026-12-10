import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SELECTED = ["score_01", "score_02", "score_03", "score_05",
            "flaw_01", "flaw_02", "flaw_03", "flaw_06"]
PARAPHRASES = {
    "score_01": "Within the SCORE evaluation on MMLU-Pro, rewording the prompts produces accuracy differences reaching 10%.",
    "score_02": "Under the prompt-robustness protocol on MATH, mean accuracy is 70.9% for Mistral Large 123B and 40.7% for Mistral Nemo 12B.",
    "score_03": "On MMLU-Pro prompt robustness, Llama-3.1 70B and Llama-3 70B have comparable consistency rates of 72.0% and 70.8%, respectively; Llama-3.1 70B also has 6.6 percentage points higher mean accuracy.",
    "score_05": "For non-greedy MMLU-Pro evaluation of Llama-3.1 405B, consistency reaches 83.3%, whereas 73.4% of predictions remain identical when all seeds are considered.",
    "flaw_01": "For Gemma-2 on ARC-Challenge, heuristic grading produces an accuracy span of 0.25–0.90 and standard deviation 0.28; LLM-judge grading instead produces a span of 0.17 and standard deviation 0.005.",
    "flaw_02": "Restricting ARC-Challenge to the same four open-source models, the mean cross-prompt Spearman correlation is 0.3036 with heuristic grading and 0.9187 with LLM-judge grading.",
    "flaw_03": "The ARC-Challenge rank correlations for GPT and Gemini as judges are 0.9621 and 0.9546, respectively, indicating similar consistency across prompts.",
    "flaw_06": "For older models, replacing heuristics with an LLM judge reduces prompt-score standard deviation for Llama-2 from 0.1413 to 0.0182 and for Mistral from 0.0389 to 0.0098.",
}


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_empty_jsonl(path, records):
    if path.exists() and path.read_text(encoding="utf-8").strip():
        raise FileExistsError(f"Refusing to replace nonempty file: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records), encoding="utf-8")


def format_paper(paper):
    changed = dict(paper)
    changed["blocks"] = []
    for block in paper["blocks"]:
        new_block = dict(block)
        text = re.sub(r"\.\s+", ".\n\n", block["text"])
        text = re.sub(r";\s+", ";\n", text)
        text = re.sub(r"\s+(?=(?:Table|Figure) \d+:)", "\n\n", text)
        new_block["text"] = text
        assert re.sub(r"\s+", " ", text) == re.sub(r"\s+", " ", block["text"])
        changed["blocks"].append(new_block)
    return changed


def main():
    inputs = {record["instance_id"]: record for record in read_jsonl(ROOT / "data/submission/inputs.jsonl")}
    variants = []
    manifest = []
    formatted_papers = set()
    for source_id in SELECTED:
        source = inputs[source_id]
        for suffix, transformation in [("rephrase", "claim_paraphrase"), ("format", "article_format")]:
            variant_id = f"{source_id}_{suffix}"
            variant = json.loads(json.dumps(source))
            variant["instance_id"] = variant_id
            if transformation == "claim_paraphrase":
                variant["claim"]["text"] = PARAPHRASES[source_id]
                checked = False
                checker = "pending_model_qa"
            else:
                formatted_path = f"data/robustness/papers/{source['paper_id']}_formatted.json"
                variant["article_path"] = formatted_path
                checked = True
                checker = "scripts/make_robustness.py whitespace equivalence assertion"
            variants.append(variant)
            manifest.append({"source_instance_id": source_id, "variant_instance_id": variant_id,
                             "transformation": transformation, "semantic_equivalence_checked": checked,
                             "checked_by": checker})
        if source["paper_id"] in formatted_papers:
            continue
        paper_path = ROOT / source["article_path"]
        paper = json.loads(paper_path.read_text(encoding="utf-8"))
        formatted = format_paper(paper)
        output = ROOT / "data/robustness/papers" / f"{source['paper_id']}_formatted.json"
        if output.exists() and json.loads(output.read_text(encoding="utf-8")) != formatted:
            raise FileExistsError(f"Existing formatted paper differs: {output}")
        output.parent.mkdir(parents=True, exist_ok=True)
        if not output.exists():
            output.write_text(json.dumps(formatted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        formatted_papers.add(source["paper_id"])
    write_empty_jsonl(ROOT / "data/robustness/inputs.jsonl", variants)
    write_empty_jsonl(ROOT / "data/robustness/manifest.jsonl", manifest)
    print(f"Wrote {len(variants)} variants and {len(manifest)} manifest entries")


if __name__ == "__main__":
    main()
