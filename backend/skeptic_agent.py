"""
skeptic_agent.py
The agent controller. Builds the prompt, calls a local Ollama model for a
structured skeptical review, and falls back to a deterministic rule-based
analyzer if Ollama isn't reachable or no model is configured (so
graders/reviewers can run the project with zero setup cost).
"""

from __future__ import annotations
import os
import json
import re
from typing import Dict, List

import requests

from pdf_utils import find_relevant_chunks, RETRIEVAL_KEYWORDS
from guardrails import score_risk, apply_fallback_if_needed

# Ollama config — override via .env if your model or host differs.
# Pull the model first: `ollama pull llama3.1`
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1")
MODEL = OLLAMA_MODEL  # kept as MODEL for backward compatibility with the rest of the app

SYSTEM_PROMPT = """You are a skeptical peer reviewer helping a student understand a
research paper critically instead of just summarizing it.

Given excerpts from a paper, respond with ONLY a JSON object (no markdown
fences, no preamble) with exactly these fields:

{
  "summary": "a clear, elaborated plain-English summary of the paper in
              5-8 sentences: what problem it addresses, what the authors
              did, what they found, and why it matters. Written so someone
              who has not read the paper can follow it.",
  "main_claim": "the single central claim the paper makes, in plain English",
  "method": "a thorough plain-English description of how they tested the
             claim: the data/dataset, the model or procedure, the setup,
             and the comparisons made. 3-5 sentences, not just one line.",
  "evidence": ["short bullet", "short bullet", "..."],
  "limitations": ["short bullet", "short bullet", "..."],
  "questions": ["a pointed question a skeptical reviewer would ask", "..."]
}

Rules:
- Base every field ONLY on the provided excerpts. Do not invent results,
  numbers, or citations that are not present in the text.
- If the excerpts do not support a field, say so plainly instead of
  guessing (e.g. "Not stated in the provided excerpts").
- "questions" should challenge assumptions, sample size, generalizability,
  confounds, or missing baselines — not ask for basic clarification.
- "summary" and "method" should be genuinely elaborated, multi-sentence
  explanations — not a one-line restatement. "evidence"/"limitations"
  bullets can stay under ~25 words each.
- Respond with ONLY the JSON object. No commentary before or after it.
"""


def _build_user_prompt(paper_title: str, chunks: List[str]) -> str:
    joined = "\n\n---\n\n".join(chunks)
    return (
        f"Paper title / filename: {paper_title}\n\n"
        f"Excerpts retrieved from the paper:\n\n{joined}\n\n"
        "Produce the JSON skeptical review now."
    )


def _extract_json(raw: str) -> Dict:
    """
    Local models are less reliable than hosted ones about sticking to
    'JSON only' — strip code fences and grab the outermost {...} block
    before parsing, rather than assuming the response is clean JSON.
    """
    raw = raw.strip()
    raw = re.sub(r"^```json|^```|```$", "", raw, flags=re.MULTILINE).strip()

    first_brace = raw.find("{")
    last_brace = raw.rfind("}")
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        raw = raw[first_brace : last_brace + 1]

    return json.loads(raw)


def _call_llm(paper_title: str, chunks: List[str]) -> Dict:
    """
    Calls a local Ollama model (default: llama3.1) via Ollama's REST API.
    Raises on any failure so the caller can fall back to the rule-based
    analyzer — e.g. if Ollama isn't running or the model isn't pulled yet.
    """
    response = requests.post(
        f"{OLLAMA_HOST}/api/chat",
        json={
            "model": OLLAMA_MODEL,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(paper_title, chunks)},
            ],
            "stream": False,
            "format": "json",
            "options": {"temperature": 0.2},
        },
        timeout=120,
    )
    response.raise_for_status()

    data = response.json()
    raw = data.get("message", {}).get("content", "")
    if not raw:
        raise RuntimeError("Ollama returned an empty response")

    return _extract_json(raw)


def _rule_based_fallback(paper_title: str, chunks: List[str]) -> Dict:
    """
    Deterministic, dependency-free analyzer used when Ollama isn't reachable
    (not installed, not running, model not pulled, etc.). It is intentionally
    simple (regex + keyword heuristics) — good enough to keep the end-to-end
    pipeline demoable, and clearly labelled as a fallback so it's never
    confused with the LLM-backed analysis.
    """
    joined = " ".join(chunks)
    sentences = re.split(r"(?<=[.!?])\s+", joined)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 20]

    claim_markers = ["we propose", "we show", "we introduce", "this paper", "our results"]
    evidence_markers = ["experiment", "results show", "we observed", "table", "figure", "accuracy", "p <", "significant"]
    limitation_markers = ["limitation", "however", "future work", "small sample", "does not", "cannot", "threat to validity"]

    def pick(markers, limit):
        found = [s for s in sentences if any(m in s.lower() for m in markers)]
        return found[:limit]

    main_claim_candidates = pick(claim_markers, 1)
    main_claim = main_claim_candidates[0] if main_claim_candidates else (
        sentences[0] if sentences else "Not stated in the provided excerpts."
    )

    evidence = pick(evidence_markers, 4)
    limitations = pick(limitation_markers, 4)

    method_candidates = [s for s in sentences if any(
        m in s.lower() for m in ["method", "we use", "we train", "dataset", "evaluated on"]
    )]
    method_sentences = method_candidates[:3]
    method = (
        " ".join(method_sentences)
        if method_sentences
        else "Not stated in the provided excerpts."
    )

    # Elaborated summary: stitch together the strongest claim/evidence/
    # limitation sentences we found so the reader gets a fuller picture
    # than a single line, without inventing anything not in the text.
    summary_parts = []
    if main_claim_candidates:
        summary_parts.append(main_claim_candidates[0])
    summary_parts.extend(method_sentences[:2])
    summary_parts.extend(evidence[:2])
    summary_parts.extend(limitations[:1])
    summary = (
        " ".join(dict.fromkeys(summary_parts))  # de-dupe while preserving order
        if summary_parts
        else "Not enough extractable text was found to summarize this document."
    )

    questions = [
        "What is the sample size, and is it large enough to support the main claim?",
        "Were there baselines or control conditions, and how were they chosen?",
        "Could the reported result be explained by a confound not discussed?",
        "Has this been replicated by an independent team?",
    ]

    return {
        "summary": summary,
        "main_claim": main_claim,
        "method": method,
        "evidence": evidence,
        "limitations": limitations,
        "questions": questions,
        "analysis_mode": "rule_based_fallback",
    }


def run_skeptic_review(paper_title: str, chunks: List[str]) -> Dict:
    """
    Main entry point for the agent. Orchestrates:
      retrieval (already done upstream) -> LLM/fallback analysis ->
      guardrail patching -> risk scoring -> final structured payload.
    """
    relevant_chunks = find_relevant_chunks(chunks, RETRIEVAL_KEYWORDS, top_k=6)

    try:
        review = _call_llm(paper_title, relevant_chunks)
        review.setdefault("analysis_mode", "llm")
        review["mode_explanation"] = (
            f"Generated by the local Ollama model ({OLLAMA_MODEL}) reading the "
            f"{len(relevant_chunks)} retrieved excerpt(s) directly. Fields reflect "
            "the model's reading of the text, grounded by the guardrail check below."
        )
    except Exception as exc:
        review = _rule_based_fallback(paper_title, relevant_chunks)
        review["fallback_reason"] = str(exc)
        review["mode_explanation"] = (
            f"Ollama ({OLLAMA_MODEL}) wasn't reachable — it may not be running, "
            "or the model hasn't been pulled yet (`ollama pull llama3.1`) — so "
            "this review was produced by a deterministic keyword/regex extractor "
            "instead. It only pulls out sentences that already contain "
            "claim/evidence/limitation language — it cannot paraphrase or reason "
            "the way an LLM-backed review can."
        )

    review = apply_fallback_if_needed(review, relevant_chunks)
    risk = score_risk(review)
    review.update(risk)
    review["chunks_used"] = len(relevant_chunks)
    review["paper_title"] = paper_title
    return review
