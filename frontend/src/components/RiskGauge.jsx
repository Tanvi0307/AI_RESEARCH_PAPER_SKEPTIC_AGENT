import React from "react";

/**
 * Signature visual for the app: a hand-annotated "red pen" dial.
 * Sweeps from 0 (trust it) to 100 (verify before you cite it).
 */
export default function RiskGauge({ score = 0, level = "low" }) {
  const clamped = Math.max(0, Math.min(100, score));
  const angle = -90 + (clamped / 100) * 180; // -90deg (left) to +90deg (right)

  const levelCopy = {
    low: "Reads clean",
    medium: "Worth a second look",
    high: "Verify before you cite this",
  };

  return (
    <div className={`gauge gauge--${level}`}>
      <svg viewBox="0 0 200 120" className="gauge__svg">
        <path d="M 20 100 A 80 80 0 0 1 180 100" className="gauge__track" />
        <path
          d="M 20 100 A 80 80 0 0 1 180 100"
          className="gauge__fill"
          style={{ strokeDasharray: `${(clamped / 100) * 251.2} 251.2` }}
        />
        <g style={{ transform: `rotate(${angle}deg)`, transformOrigin: "100px 100px" }}>
          <line x1="100" y1="100" x2="100" y2="34" className="gauge__needle" />
          <circle cx="100" cy="100" r="6" className="gauge__hub" />
        </g>
        <text x="100" y="95" textAnchor="middle" className="gauge__number">
          {clamped}
        </text>
      </svg>
      <p className="gauge__caption">{levelCopy[level] || levelCopy.low}</p>
    </div>
  );
}
