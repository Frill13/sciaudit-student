import re

from rank_bm25 import BM25Okapi


def tokenize(text):
    return re.findall(r"[a-z0-9]+(?:[._][a-z0-9]+)?", text.lower())


def rank_blocks(paper, claim, top_k=8, numeric_boost=1.0):
    candidates = [block for block in paper["blocks"] if block["kind"] != "heading"]
    corpus = [tokenize(f"{block.get('section', '')} {block.get('label', '')} {block['text']}") for block in candidates]
    if not corpus:
        raise ValueError(f"Paper {paper['paper_id']} has no retrievable blocks")
    scores = BM25Okapi(corpus).get_scores(tokenize(claim["text"]))
    claim_numbers = set(re.findall(r"\d+(?:\.\d+)?", claim["text"]))
    ranked = []
    for block, score in zip(candidates, scores):
        matches = sum(number in block["text"] for number in claim_numbers)
        adjusted = float(score) + numeric_boost * matches
        ranked.append({"score": adjusted, "bm25_score": float(score),
                       "numeric_matches": matches, "block": block})
    ranked.sort(key=lambda item: (-item["score"], item["block"]["bid"]))
    return ranked[:min(top_k, len(ranked))]
