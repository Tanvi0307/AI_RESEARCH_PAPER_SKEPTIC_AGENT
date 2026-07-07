import React, { useRef, useState } from "react";

const ACCEPTED = ".pdf,.docx,.png,.jpg,.jpeg,.webp,.bmp,.tiff";

export default function UploadForm({ onSubmitText, onSubmitFile, disabled }) {
  const [mode, setMode] = useState("text"); // "text" | "file"
  const [title, setTitle] = useState("");
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [handwritten, setHandwritten] = useState(false);
  const fileInputRef = useRef(null);

  const isImage = file && /\.(png|jpe?g|webp|bmp|tiff)$/i.test(file.name);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (mode === "text") {
      onSubmitText({ title: title || "Untitled input", text });
    } else if (file) {
      onSubmitFile({ title, file, handwritten });
    }
  };

  return (
    <form className="panel form" onSubmit={handleSubmit}>
      <div className="form__tabs" role="tablist" aria-label="Input method">
        <button
          type="button"
          role="tab"
          aria-selected={mode === "text"}
          className={`tab ${mode === "text" ? "tab--active" : ""}`}
          onClick={() => setMode("text")}
        >
          Paste abstract / excerpt
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={mode === "file"}
          className={`tab ${mode === "file" ? "tab--active" : ""}`}
          onClick={() => setMode("file")}
        >
          Upload PDF / Word / photo
        </button>
      </div>

      <label className="field">
        <span className="field__label">Title (optional)</span>
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="e.g. Attention Is All You Need"
          className="field__input"
        />
      </label>

      {mode === "text" ? (
        <label className="field">
          <span className="field__label">Paper text</span>
          <textarea
            className="field__textarea"
            rows={10}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste the abstract, introduction, and results sections here…"
            required
          />
          <span className="field__hint">
            More sections in = better claim/evidence matching. Abstract alone still works.
          </span>
        </label>
      ) : (
        <>
          <label className="field">
            <span className="field__label">File</span>
            <div
              className="dropzone"
              onClick={() => fileInputRef.current?.click()}
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                const dropped = e.dataTransfer.files?.[0];
                if (dropped) setFile(dropped);
              }}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept={ACCEPTED}
                className="dropzone__input"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
              <span className="dropzone__mark">⤓</span>
              <span>{file ? file.name : "Click or drop a PDF, Word doc, or photo here"}</span>
              <span className="dropzone__types">.pdf · .docx · .png/.jpg (typed or handwritten)</span>
            </div>
          </label>

          {isImage && (
            <label className="checkline">
              <input
                type="checkbox"
                checked={handwritten}
                onChange={(e) => setHandwritten(e.target.checked)}
              />
              <span>
                This is handwritten (notes, marginalia) — tunes OCR for handwriting
                instead of print
              </span>
            </label>
          )}

          <p className="field__hint">
            Scanned (image-only) PDFs are detected automatically and OCR'd —
            no need to convert them first. OCR accuracy on handwriting is
            best-effort, not exact.
          </p>
        </>
      )}

      <button className="btn btn--primary" type="submit" disabled={disabled}>
        {disabled ? "Reviewing…" : "Run skeptical review"}
      </button>
    </form>
  );
}
