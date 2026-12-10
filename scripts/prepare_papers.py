import argparse
import json
import re
import subprocess
from pathlib import Path

from jsonschema import Draft202012Validator


HEADINGS = {
    "Abstract", "References", "Limitations",
    "1 Introduction", "2 Related Work", "3 Benchmark", "3.1 Datasets",
    "3.2 Tasks", "3.3 Models and Inference Setup", "3.4 Metrics", "4 Results",
    "4.1 Prompt Robustness", "4.2 Choice Order Robustness", "4.3 Non-Greedy Inference",
    "4.4 Aggregated Analysis", "5 Conclusion", "6 Limitations", "A Datasets Statistics",
    "B Inference Setup", "C Prompt Robustness Results", "D Choice Order Robustness Results",
    "E Non Greedy Results", "F Aggregated Results", "G Prompts", "G.1 MMLU-Pro Prompts",
    "G.2 AGIEval Prompts", "G.3 MATH Prompts", "H Per Topic Analysis",
    "2 Method", "2.1 Diverse Prompt Template Construction", "2.2 LLM-as-a-Judge Evaluation",
    "2.3 Prompt Sensitivity Measurement", "3 Results and Discussion", "3.1 Experimental Setup",
    "3.2 Heuristic Evaluation Exaggerates Prompt Sensitivity of LLMs",
    "3.3 Consistency of LLM-as-a-Judge Evaluation Across LLM Judges",
    "4 LLM-as-a-Judge Evaluation Aligns with Human Annotations", "5 Related Work",
    "A Diverse Prompts", "B Prompts for LLM-as-a-Judge", "C Heuristic Evaluation Details",
    "D Human Annotation Details", "E Additional Results on Older LLMs", "6 Conclusion",
}

CONTINUATIONS = {
    "3.2 Heuristic Evaluation Exaggerates Prompt": (
        "Sensitivity of LLMs",
        "3.2 Heuristic Evaluation Exaggerates Prompt Sensitivity of LLMs",
    ),
    "3.3 Consistency of LLM-as-a-Judge": (
        "Evaluation Across LLM Judges",
        "3.3 Consistency of LLM-as-a-Judge Evaluation Across LLM Judges",
    ),
    "4 LLM-as-a-Judge Evaluation Aligns": (
        "with Human Annotations",
        "4 LLM-as-a-Judge Evaluation Aligns with Human Annotations",
    ),
}


def table(page, start, end, label, section, occurrence=1):
    return {"page": page, "start": start, "end": end, "label": label,
            "section": section, "kind": "table", "occurrence": occurrence}


def figure(page, start, caption, label, section, keep=False):
    return {"page": page, "start": start, "end": caption, "label": label,
            "section": section, "kind": "caption", "occurrence": 1,
            "keep": keep}


PAPERS = [
    {
        "paper_id": "SCORE_2025",
        "title": "SCORE: Systematic COnsistency and Robustness Evaluation for Large Language Models",
        "pdf": "SCORE_2025_NAACL.pdf",
        "url": "https://aclanthology.org/2025.naacl-industry.39/",
        "doi": "10.18653/v1/2025.naacl-industry.39",
        "authors": ["Grigor Nalbandyan", "Rima Shahbazyan", "Evelina Bakhturina"],
        "year": 2025,
        "printed_pages": 470,
        "extra_blocks": [
            {"page": 4, "kind": "caption", "section": "4.1 Prompt Robustness", "label": "Figure 3",
             "text": "Figure 3: Accuracy ranges for Prompt Robustness task on AGIEval, MMLU-Pro and MATH datasets. Evaluation is done using ten distinct prompts (see Appendix G)."},
        ],
        "events": [
            figure(1, "Who was on the $500 bill?", "an MMLU-Pro question when only prompt is changed.", "Figure 1", "1 Introduction", True),
            figure(3, "A) Beater B) Seeker C) Keeper D) Chaser", "prompt and question fixed.", "Figure 2", "3.2 Tasks", True),
            figure(5, "Llama-3.1 405B Mistral Large 123B Llama-3.1 70B Llama-3 70B Qwen2 72B Yi-1.5 34B Mistral Nemo 12B Llama-3.1 8B Qwen2 7B", "order of choices is changed while prompt is fixed.", "Figure 4", "4.2 Choice Order Robustness"),
            figure(6, "Llama-3.1 405B Mistral Large 123B Llama-3.1 70B Llama-3 70B Qwen2 72B Yi-1.5 34B Mistral Nemo 12B Llama-3.1 8B Minitron 8B Qwen2 7B", "tasks and datasets.", "Figure 5", "4.4 Aggregated Analysis"),
            table(8, "Topic Number of Samples", "License), categorized by problem difficulty levels.", "Table 1", "A Datasets Statistics"),
            table(8, "Topic Number of Samples", "(Apache License Version 2.0), categorized by subject.", "Table 2", "A Datasets Statistics", 2),
            table(8, "Topic Number of Samples", "License).", "Table 3", "A Datasets Statistics", 3),
            table(9, "Model\nAccuracy, %", "using 10 prompts, while keeping the context fixed.", "Table 4", "C Prompt Robustness Results"),
            table(10, "Model\nAccuracy, %", "changed while prompt is fixed.", "Table 5", "D Choice Order Robustness Results"),
            table(10, "Model\nAccuracy, %", "five random seeds with temperature set to 0.7.", "Table 6", "E Non Greedy Results", 2),
            table(11, "Model\nAccuracy, %", "inference.", "Table 7", "F Aggregated Results"),
        ],
    },
    {
        "paper_id": "FLAW_OR_ARTIFACT_2025",
        "title": "Flaw or Artifact? Rethinking Prompt Sensitivity in Evaluating LLMs",
        "pdf": "Flaw_or_Artifact_2025_EMNLP.pdf",
        "url": "https://aclanthology.org/2025.emnlp-main.1006/",
        "doi": "10.18653/v1/2025.emnlp-main.1006",
        "authors": ["Andong Hua", "Kenan Tang", "Chenhe Gu", "Jindong Gu", "Eric Wong", "Yao Qin"],
        "year": 2025,
        "printed_pages": 19889,
        "events": [
            figure(2, "Question:\nIn what war did Rogers learn his battle knowledge?", "semantic equivalence consistently.1", "Figure 1", "1 Introduction", True),
            figure(4, "1.00", "primarily due to the long-context requirement of this dataset.", "Figure 2", "3.2 Heuristic Evaluation Exaggerates Prompt Sensitivity of LLMs"),
            table(3, "Dataset ρ̄Heuristic ρ̄LLM", "text limits; “–” indicates heuristic not applicable.", "Table 1", "2.3 Prompt Sensitivity Measurement"),
            table(5, "Model GPT Judge Gemini Judge", "judges.", "Table 2", "3.3 Consistency of LLM-as-a-Judge Evaluation Across LLM Judges"),
            table(5, "Dataset Agreement Perfect Agreement", "tions with perfect agreement.", "Table 3", "4 LLM-as-a-Judge Evaluation Aligns with Human Annotations"),
            table(11, "Dataset Human-Human Human-LLM", "man–LLM).", "Table 4", "D Human Annotation Details"),
            table(11, "Llama-2 Mistral", "phrased prompts for older LLMs.", "Table 5", "E Additional Results on Older LLMs"),
        ],
    },
]


def clean_lines(text):
    return [line.strip() for line in text.splitlines() if line.strip()]


def normalize_prose(text):
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"\s*\n\s*", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def prose_chunks(text, limit=1400):
    text = normalize_prose(text)
    if not text:
        return []
    sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z(•])|\s*•\s*", text)
    chunks = []
    current = ""
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if current and len(current) + len(sentence) + 1 > limit:
            chunks.append(current)
            current = sentence
        else:
            current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return chunks


def find_event(text, event):
    start = -1
    cursor = 0
    for _ in range(event["occurrence"]):
        start = text.find(event["start"], cursor)
        if start < 0:
            raise ValueError(f"Cannot find start for {event['label']}: {event['start']!r}")
        cursor = start + len(event["start"])
    end = text.find(event["end"], start)
    if end < 0:
        raise ValueError(f"Cannot find end for {event['label']}: {event['end']!r}")
    end += len(event["end"])
    return start, end


def extract_event_text(raw, event):
    start, end = find_event(raw, event)
    selected = raw[start:end]
    if event["kind"] == "caption" and not event.get("keep"):
        caption = selected.find(f"{event['label']}:")
        if caption < 0:
            raise ValueError(f"Cannot find caption for {event['label']}")
        selected = selected[caption:]
    return selected.strip()


def add_prose(parts, page, section, text):
    for chunk in prose_chunks(text):
        parts.append({"kind": "text", "section": section, "page": page, "text": chunk})


def parse_page(raw, page, events, initial_section):
    parts = []
    cursor = 0
    section = initial_section
    for event in sorted(events, key=lambda item: find_event(raw, item)[0]):
        start, end = find_event(raw, event)
        before = raw[cursor:start]
        section = add_with_headings(parts, page, section, before)
        text = extract_event_text(raw, event)
        parts.append({"kind": event["kind"], "section": event["section"], "page": page,
                      "label": event["label"], "text": normalize_prose(text)})
        section = event["section"]
        cursor = end
    section = add_with_headings(parts, page, section, raw[cursor:])
    return parts, section


def add_with_headings(parts, page, section, text):
    lines = clean_lines(text)
    buffer = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if line in CONTINUATIONS and i + 1 < len(lines):
            continuation, combined = CONTINUATIONS[line]
            if lines[i + 1] == continuation:
                line = combined
                i += 1
        if line in HEADINGS:
            add_prose(parts, page, section, "\n".join(buffer))
            buffer = []
            parts.append({"kind": "heading", "section": line, "page": page, "text": line})
            section = line
        else:
            buffer.append(line)
        i += 1
    add_prose(parts, page, section, "\n".join(buffer))
    return section


def prepare(config, source_dir, output_dir, schema):
    raw_path = output_dir / f".{config['paper_id']}.raw.txt"
    subprocess.run(["pdftotext", "-raw", str(source_dir / config["pdf"]), str(raw_path)], check=True)
    pages = raw_path.read_text(encoding="utf-8").split("\f")
    raw_path.unlink()
    blocks = []
    section = "Frontmatter"
    for page, raw in enumerate(pages, 1):
        if not raw.strip():
            continue
        raw = re.sub(r"\n?(?:470|471|472|473|474|475|476|477|478|479|480|481|482|483|484|19889|19890|19891|19892|19893|19894|19895|19896|19897|19898|19899)\s*$", "", raw)
        page_events = [event for event in config["events"] if event["page"] == page]
        parsed, section = parse_page(raw, page, page_events, section)
        blocks.extend(parsed)
        for extra in config.get("extra_blocks", []):
            if extra["page"] == page:
                blocks.append(extra.copy())
    for index, block in enumerate(blocks, 1):
        block["bid"] = f"b{index:03d}"
    paper = {
        "paper_id": config["paper_id"],
        "title": config["title"],
        "source": {"url": config["url"], "doi": config["doi"],
                   "authors": config["authors"], "year": config["year"]},
        "blocks": blocks,
    }
    Draft202012Validator(schema).validate(paper)
    output = output_dir / f"{config['paper_id']}.json"
    output.write_text(json.dumps(paper, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output, len(blocks)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-dir", type=Path, default=Path("../papers"))
    parser.add_argument("--output-dir", type=Path, default=Path("data/papers"))
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    schema = json.loads(Path("schemas/paper.schema.json").read_text(encoding="utf-8"))
    for config in PAPERS:
        output, count = prepare(config, args.source_dir, args.output_dir, schema)
        print(f"{output}: {count} blocks")


if __name__ == "__main__":
    main()
