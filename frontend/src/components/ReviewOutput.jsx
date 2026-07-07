import React from "react";
import RiskGauge from "./RiskGauge.jsx";

function Bullets({ items, empty }) {
  if (!items || items.length === 0) {
    return <p className="bullets__empty">{empty}</p>;
  }
  return (
    <ul className="bullets">
      {items.map((item, i) => (
        <li key={i}>{item}</li>
      ))}
    </ul>
  );
}

const SOURCE_LABELS = {
  text: "Pasted text",
  pdf: "PDF (native text)",
  scanned_pdf_ocr: "Scanned PDF — read via OCR",
  docx: "Word document (.docx)",
  image_ocr: "Photo/image — read via OCR",
  handwritten_image_ocr: "Handwritten photo — read via OCR",
};

export default function ReviewOutput({ review }) {
  if (!review) return null;

  const isFallback = review.analysis_mode === "rule_based_fallback";
  const sourceLabel = SOURCE_LABELS[review.source_type] || review.source_type;

  return (
    <div className="panel review">
      <header className="review__header">
        <div>
          <span className="eyebrow">Skeptical review</span>
          <h2 className="review__title">{review.paper_title}</h2>
          <div className="review__meta">
            {sourceLabel && <span className="badge badge--source">{sourceLabel}</span>}
            {review.ocr_used && <span className="badge badge--source">OCR applied</span>}
          </div>
          {isFallback && (
            <p className="badge badge--info">
              Rule-based fallback analyzer used (no LLM key configured) — output
              is extractive, not AI-generated.
            </p>
          )}
        </div>
        <RiskGauge score={review.risk_score} level={review.risk_level} />
      </header>

      {/* Mode & risk explanation block — answers "what does this mean" directly in the UI */}
      <div className="explainbox">
        <div className="explainbox__row">
          <span className="explainbox__label">Mode: {review.analysis_mode}</span>
          <p>{review.mode_explanation}</p>
        </div>
        <div className="explainbox__row">
          <span className="explainbox__label">Risk: {review.risk_score}/100 ({review.risk_level})</span>
          <p>{review.risk_explanation}</p>
        </div>
      </div>

      {review.flags && review.flags.length > 0 && (
        <div className="flagbox">
          <span className="flagbox__title">Guardrail flags</span>
          <ul className="bullets bullets--flag">
            {review.flags.map((f, i) => (
              <li key={i}>{f}</li>
            ))}
          </ul>
        </div>
      )}

      <section className="review__section">
        <h3>Summary</h3>
        <p className="summary">{review.summary}</p>
      </section>

      <section className="review__section">
        <h3>Main claim</h3>
        <p className="claim">{review.main_claim}</p>
      </section>

      <section className="review__section">
        <h3>Method</h3>
        <p>{review.method}</p>
      </section>

      <div className="review__grid">
        <section className="review__section">
          <h3>Evidence found</h3>
          <Bullets items={review.evidence} empty="No supporting evidence passages were retrieved." />
        </section>

        <section className="review__section">
          <h3>Limitations</h3>
          <Bullets items={review.limitations} empty="No limitations stated in the retrieved text." />
        </section>
      </div>

      <section className="review__section">
        <h3>Questions a skeptical reviewer would ask</h3>
        <Bullets items={review.questions} empty="No questions generated." />
      </section>

      <footer className="review__footer">
        <span>{review.chunks_used} excerpt(s) analyzed</span>
        <span>Run #{review.run_id}</span>
        <span>Mode: {review.analysis_mode}</span>
      </footer>
    </div>
  );
}
