from llm_client import extract_json_object
from paper_loader import format_blocks
from prompts import BASELINE_SYSTEM, claim_text
from retrieval import rank_blocks
from validation import validate_prediction


def run_baseline(instance, paper, client, config):
    if config.get("baseline_full_paper", True):
        blocks = [block for block in paper["blocks"] if block["kind"] != "heading"]
        retrieval = []
    else:
        retrieval = rank_blocks(paper, instance["claim"], config.get("top_k", 8),
                                config.get("numeric_boost", 1.0))
        blocks = [item["block"] for item in retrieval]
    result = client.complete(
        BASELINE_SYSTEM,
        f"{claim_text(instance)}\n\nARTICLE BLOCKS:\n{format_blocks(blocks)}",
        temperature=config.get("temperature", 0.0),
        max_tokens=config.get("max_tokens", 1200),
    )
    prediction = extract_json_object(result["content"])
    validate_prediction(prediction, paper, instance["instance_id"])
    log = {
        "instance_id": instance["instance_id"],
        "method": "baseline",
        "baseline_full_paper": config.get("baseline_full_paper", True),
        "supplied_bids": [block["bid"] for block in blocks],
        "retrieval": retrieval,
        "response": result,
        "prediction": prediction,
    }
    return prediction, log
