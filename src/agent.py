import json

from llm_client import extract_json_object
from paper_loader import format_blocks
from prompts import SELF_CHECK_SYSTEM, VERIFICATION_SYSTEM, claim_text
from retrieval import rank_blocks
from validation import validate_prediction, validate_schema


def run_agent(instance, paper, client, config):
    ranked = rank_blocks(paper, instance["claim"], config.get("top_k", 8),
                         config.get("numeric_boost", 1.0))
    blocks = [item["block"] for item in ranked]
    retrieval_log = [
        {"rank": index, "bid": item["block"]["bid"], "score": item["score"],
         "bm25_score": item["bm25_score"], "numeric_matches": item["numeric_matches"]}
        for index, item in enumerate(ranked, 1)
    ]
    verification = client.complete(
        VERIFICATION_SYSTEM,
        f"{claim_text(instance)}\n\nRETRIEVED ARTICLE BLOCKS:\n{format_blocks(blocks)}",
        temperature=config.get("temperature", 0.0),
        max_tokens=config.get("max_tokens", 1200),
    )
    preliminary = extract_json_object(verification["content"])
    validate_schema(preliminary, "prediction")
    known_bids = {block["bid"] for block in blocks}
    invalid_preliminary_bids = sorted(set(preliminary["predicted_eids"]) - known_bids)
    if config.get("enable_self_check", True):
        check_input = {
            "claim": claim_text(instance),
            "preliminary_prediction": preliminary,
            "invalid_preliminary_bids": invalid_preliminary_bids,
            "candidate_blocks": format_blocks(blocks),
        }
        self_check = client.complete(
            SELF_CHECK_SYSTEM,
            json.dumps(check_input, ensure_ascii=False),
            temperature=config.get("temperature", 0.0),
            max_tokens=config.get("max_tokens", 1200),
        )
        final = extract_json_object(self_check["content"])
    else:
        self_check = None
        final = preliminary
    validate_prediction(final, paper, instance["instance_id"])
    unknown_candidates = sorted(set(final["predicted_eids"]) - known_bids)
    if unknown_candidates:
        raise ValueError(f"Final prediction selected bids outside retrieval candidates: {unknown_candidates}")
    log = {
        "instance_id": instance["instance_id"],
        "method": "agent",
        "self_check_enabled": config.get("enable_self_check", True),
        "retrieval": retrieval_log,
        "verification_response": verification,
        "preliminary_prediction": preliminary,
        "invalid_preliminary_bids": invalid_preliminary_bids,
        "self_check_response": self_check,
        "final_prediction": final,
        "changed_by_self_check": final != preliminary,
    }
    return final, log
