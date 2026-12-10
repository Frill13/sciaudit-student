import json
from pathlib import Path


def load_paper(path):
    path = Path(path)
    paper = json.loads(path.read_text(encoding="utf-8"))
    bids = [block["bid"] for block in paper["blocks"]]
    if len(bids) != len(set(bids)):
        raise ValueError(f"Duplicate bid in {path}")
    return paper


def load_inputs(path):
    records = []
    with Path(path).open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, 1):
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(f"Invalid JSONL at line {line_number}: {exc}") from exc
    ids = [record["instance_id"] for record in records]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate instance_id in inputs")
    return records


def format_blocks(blocks):
    formatted = []
    for block in blocks:
        location = f"{block.get('section', '')}, PDF page {block.get('page', '?')}"
        if block.get("label"):
            location += f", {block['label']}"
        formatted.append(f"[{block['bid']}] ({block['kind']}; {location})\n{block['text']}")
    return "\n\n".join(formatted)


def paper_by_id(papers, paper_id):
    return papers[paper_id]
