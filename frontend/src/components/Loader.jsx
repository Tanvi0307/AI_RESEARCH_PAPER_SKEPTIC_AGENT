import React from "react";

export default function Loader({ label = "Reading closely…" }) {
  return (
    <div className="loader">
      <span className="loader__mark" aria-hidden="true">
        <svg width="34" height="34" viewBox="0 0 34 34" fill="none">
          <circle
            cx="14"
            cy="14"
            r="9.5"
            stroke="currentColor"
            strokeWidth="2.4"
            strokeDasharray="40 20"
          />
          <line x1="21" y1="21" x2="30" y2="30" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" />
        </svg>
      </span>
      <span className="loader__label">{label}</span>
    </div>
  );
}
