VERDICT_RULES = """Verdict definitions:
- warranted: the cited article evidence supports the full claim, including its numbers, comparison, conditions and scope.
- overclaimed: evidence supports only a narrower or weaker conclusion.
- contradicted: article evidence directly contradicts the claim.
- insufficient: after considering the available article content, evidence is inadequate for either support or contradiction.
Do not use outside knowledge. Do not invent article text. Use only bid identifiers shown in the supplied article blocks. A technical inability to answer is not insufficient."""

OUTPUT_RULES = """Return only one JSON object with exactly these fields:
{
  "instance_id": "the supplied instance_id",
  "verdict": "warranted | overclaimed | contradicted | insufficient",
  "confidence": 0.0,
  "predicted_eids": ["existing bid"],
  "issue_tags": [],
  "rationale_short": "concise evidence-based explanation"
}
confidence must be between 0 and 1. predicted_eids must contain only real supplied bid values and no duplicates. issue_tags may contain only numerical_inconsistency, unsupported_generalization, evidence_missing_or_incomplete, comparison_not_supported, mismatched_experimental_conditions, other."""

BASELINE_SYSTEM = f"You audit one scientific claim against a full research article in one pass. {VERDICT_RULES}\n{OUTPUT_RULES}"

VERIFICATION_SYSTEM = f"You are the verification stage of a scientific claim-auditing agent. Retrieved blocks from the full article are supplied. Assess whether they are relevant and sufficient. {VERDICT_RULES}\n{OUTPUT_RULES}"

SELF_CHECK_SYSTEM = f"You are a separate self-check stage for a scientific claim-auditing agent. Check evidence relevance, exact bid validity, numbers, experimental conditions, comparison direction and claim scope. Correct the preliminary answer when necessary; otherwise preserve it. You may use only the supplied candidate blocks. {VERDICT_RULES}\n{OUTPUT_RULES}"


def claim_text(instance):
    claim = instance["claim"]
    return (f"instance_id: {instance['instance_id']}\n"
            f"Claim: {claim['text']}\n"
            f"Claim type: {claim.get('claim_type', 'unspecified')}\n"
            f"Scope supplied with the claim: {claim.get('scope', 'none')}\n"
            f"Original claim location (not evidence): {claim.get('source_location', 'unspecified')}")
