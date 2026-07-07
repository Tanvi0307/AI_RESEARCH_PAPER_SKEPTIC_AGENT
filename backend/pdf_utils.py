"""
pdf_utils.py
Extracts and chunks text from uploaded PDFs or raw pasted text.
Kept deliberately simple (no external vector DB) so the project
runs with zero paid infrastructure beyond the LLM call itself.
"""

from __future__ import annotations
import re
import io
from typing import List
from pypdf import PdfReader


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract raw text from a PDF's bytes."""
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n".join(pages)


def clean_text(text: str) -> str:
    """Collapse whitespace, drop obvious header/footer junk lines."""
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"(?i)page \d+ of \d+", "", text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = 1200, overlap: int = 150) -> List[str]:
    """
    Simple sliding-window chunker (character based, not token based —
    good enough for a basic/intermediate student project).
    """
    text = clean_text(text)
    if not text:
        return []

    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        chunks.append(text[start:end])
        if end == n:
            break
        start = end - overlap
    return chunks


def find_relevant_chunks(chunks: List[str], keywords: List[str], top_k: int = 6) -> List[str]:
    """
    Extremely lightweight retrieval: score each chunk by keyword hits.
    This stands in for a vector store per the project's 'optional vector
    store' guidance — swap in FAISS/Chroma here if you want to extend it.
    """
    scored = []
    for chunk in chunks:
        lower = chunk.lower()
        score = sum(lower.count(k.lower()) for k in keywords)
        scored.append((score, chunk))

    scored.sort(key=lambda x: x[0], reverse=True)
    top = [c for score, c in scored[:top_k] if score > 0]

    # Fallback: if nothing scored, just take the first few chunks
    # (abstract/intro usually lives early in the paper).
    if not top:
        top = chunks[:top_k]
    return top


RETRIEVAL_KEYWORDS = [
    "we show", "we propose", "results", "evidence", "experiment",
    "limitation", "significant", "p <", "dataset", "baseline",
    "conclude", "state of the art", "outperform", "method",
]
