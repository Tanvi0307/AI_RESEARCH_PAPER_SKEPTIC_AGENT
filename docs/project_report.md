# Project Report — AI Research Paper Skeptic Agent

## 1. Problem understanding & stakeholders
- **Problem:** students/readers tend to accept a paper's claims at face value.
- **Users:** students, early researchers, literature-review teams.
- **Success criteria:** given a paper (PDF or text), produce a structured
  skeptical review (claim, method, evidence, limitations, questions) with an
  explainable risk score, in under ~15 seconds, logged for later review.

## 2. Data / reference material
- Primary reference: arXiv (papers as PDFs or abstracts). No training data is
  needed — this is a retrieval + prompting pipeline, not a fine-tuned model.
- `data/sample_paper_excerpt.txt` is **synthetic starter data**, written for
  this project to exercise every code path (strong claim, evidence, and
  explicit limitations) without depending on network access to arXiv.

## 3. System workflow
1. User pastes text or uploads a PDF.
2. Backend extracts + chunks the text (`pdf_utils.py`).
3. Lightweight keyword retrieval selects the most claim/evidence-dense chunks.
4. `skeptic_agent.py` prompts the local Ollama model (`llama3.1` by default)
   for a structured JSON review, or — if Ollama isn't reachable — uses a
   deterministic rule-based fallback.
5. `guardrails.py` re-checks the structured output and computes a 0–100 risk
   score with explicit, human-readable flags.
6. The result is logged to SQLite and returned to the React frontend, which
   renders the claim, evidence, limitations, questions, and a risk gauge.

## 4. AI / agent component
The core AI/agent logic lives in three places:
- **Prompt workflow** (`SYSTEM_PROMPT` in `skeptic_agent.py`): forces strict
  JSON output grounded only in retrieved excerpts, explicitly forbidding
  invented numbers or citations.
- **Retrieval** (`pdf_utils.find_relevant_chunks`): scores chunks by claim/
  evidence keyword density so the LLM sees the most relevant ~6 excerpts
  instead of the whole paper (keeps cost and hallucination risk down).
- **Guardrail** (`guardrails.score_risk`): an independent, rule-based check
  that does not trust the LLM's own framing — e.g. a claim using absolute
  language ("state of the art", "100%") with fewer than 2 evidence bullets
  automatically raises the risk score, regardless of what the LLM said about
  its own confidence.

This matters because an LLM asked "how confident are you?" tends to be
overconfident; a separate, deterministic guardrail is more trustworthy and
easier to test.

## 5. Output explanation (plain English)
The UI shows five things per paper:
1. **Main claim** — the one-sentence takeaway, underlined like a reviewer's
   red pen.
2. **Method** — how the authors say they tested the claim.
3. **Evidence** — bullet list of passages that back the claim.
4. **Limitations** — bullet list of caveats the authors (or the guardrail)
   surfaced.
5. **Questions** — pointed follow-ups a skeptical reviewer would ask.

A gauge (0–100) shows overall risk: green/low means the claim is well
supported by what was retrieved, red/high means the reader should verify
before trusting or citing the paper.

## 6. Validation / test scenarios

| # | Scenario | Input | Expected guardrail behavior |
|---|----------|-------|------------------------------|
| 1 | Strong claim, thin evidence | Abstract with "state of the art", "outperforms all", no results section | High risk score, flag: "strong/absolute language but <2 evidence items" |
| 2 | Well-supported claim | Full abstract + method + results + limitations (see sample data) | Low/medium risk, evidence and limitations both populated |
| 3 | Empty / garbled PDF | Scanned image-only PDF | HTTP 422 with a clear "no extractable text" error, no silent failure |
| 4 | Ollama not running / model not pulled | Any text input | Falls back to rule-based analyzer, response tagged `analysis_mode: rule_based_fallback`, UI shows an explicit badge |

Manual testing was done by running each scenario against the local backend
(`/api/analyze/text` and `/api/analyze/pdf`) and confirming the response JSON
and risk flags matched the expected behavior above. All runs are also
recorded in the SQLite run log (`GET /api/logs`), which doubles as the
evaluation sheet.

## 7. Limitations
- Retrieval is keyword-based (see README §7 for the full list).
- Risk thresholds are heuristic and were tuned by hand against the scenarios
  above, not statistically validated against a labeled dataset.
- No OCR for scanned PDFs.
- Single-LLM-call design: no multi-step self-critique loop (a possible future
  improvement).

## 8. Future improvements
- Swap keyword retrieval for a real embedding-based vector store.
- Add a second LLM pass that critiques the first review ("debate" pattern).
- Support batch analysis of a reading list with a comparison view.
- Add user feedback (thumbs up/down per field) to build a small eval set.
