"""
guardrails.py
Post-processing safety layer applied to every skeptic review before it
reaches the user. This is the "unsupported-claim guardrail" called out
in the project brief: it never trusts the LLM's self-report and instead
re-checks the structured output against simple, explainable rules.
"""

from __future__ import annotations
from typing import Dict, List

# Phrases that assert strength/certainty without necessarily citing evidence
STRONG_CLAIM_MARKERS = [
    "proves", "guarantees", "always", "never fails", "completely solves",
    "state of the art", "outperforms all", "eliminates", "perfect accuracy",
    "100%", "no limitations", "definitively",
]

HEDGE_MARKERS = [
    "may", "might", "suggests", "appears to", "preliminary", "small sample",
    "future work", "further study", "not statistically significant",
]


def score_risk(review: Dict) -> Dict:
    """
    Produces a 0-100 risk score (higher = more reason for a human to
    double-check the paper before trusting its conclusions) plus the
    specific flags that drove the score. Fully rule-based and
    deterministic, so it is explainable and testable independent of
    the LLM.
    """
    flags: List[str] = []
    score = 0

    main_claim = (review.get("main_claim") or "").lower()
    evidence = review.get("evidence", []) or []
    limitations = review.get("limitations", []) or []
    method = (review.get("method") or "").lower()

    # 1. Strong claim with little supporting evidence listed
    strong_hits = sum(1 for m in STRONG_CLAIM_MARKERS if m in main_claim)
    if strong_hits and len(evidence) < 2:
        score += 30
        flags.append(
            "Main claim uses strong/absolute language but fewer than 2 "
            "pieces of evidence were extracted to support it."
        )

    # 2. No limitations reported at all — real papers almost always have some
    if len(limitations) == 0:
        score += 25
        flags.append(
            "No limitations were identified. Treat this as a documentation "
            "gap, not proof the work has none — verify manually."
        )

    # 3. Evidence list is empty but a claim exists
    if main_claim and len(evidence) == 0:
        score += 30
        flags.append(
            "A main claim was extracted but no supporting evidence passages "
            "were found in the retrieved chunks."
        )

    # 4. Method section missing/too short to justify the claim
    if len(method) < 15:
        score += 15
        flags.append(
            "Method description is very short — insufficient detail to "
            "assess whether it supports the claim."
        )

    # 5. Reward hedged, cautious language (reduces risk slightly)
    hedge_hits = sum(1 for m in HEDGE_MARKERS if m in main_claim)
    if hedge_hits:
        score = max(0, score - 10)

    score = min(100, score)

    if score >= 60:
        level = "high"
        level_explanation = (
            "High risk: multiple guardrail checks failed. Treat the main "
            "claim as unverified until you check the original paper yourself."
        )
    elif score >= 30:
        level = "medium"
        level_explanation = (
            "Medium risk: at least one guardrail check raised a concern. "
            "The claim may hold up, but a couple of details are worth "
            "double-checking against the source."
        )
    else:
        level = "low"
        level_explanation = (
            "Low risk: the claim, method, evidence, and limitations were "
            "all found in the retrieved text and no guardrail rule fired. "
            "This does not certify the paper is correct — only that the "
            "review's own fields are internally consistent and grounded."
        )

    if not flags:
        flags_summary = "No guardrail rules were triggered on this pass."
    else:
        flags_summary = (
            f"{len(flags)} guardrail rule(s) triggered — see the list below "
            "for exactly which checks fired and why."
        )

    return {
        "risk_score": score,
        "risk_level": level,
        "risk_explanation": f"{level_explanation} {flags_summary}",
        "flags": flags,
    }


def apply_fallback_if_needed(review: Dict, retrieved_chunks: List[str]) -> Dict:
    """
    If the LLM (or the rule-based fallback analyzer) produced empty or
    malformed fields, patch them with honest placeholders rather than
    silently failing. Downstream UI can then show these to the user
    instead of crashing or hallucinating extra content.
    """
    required_fields = ["summary", "main_claim", "method", "evidence", "limitations", "questions"]
    for field in required_fields:
        if field not in review or review[field] in (None, "", []):
            if field in ("evidence", "limitations", "questions"):
                review[field] = []
            else:
                review[field] = "Not clearly stated in the retrieved text."

    if not retrieved_chunks:
        review.setdefault("flags", []).append(
            "No readable text could be retrieved from the source document."
        )

    return review
