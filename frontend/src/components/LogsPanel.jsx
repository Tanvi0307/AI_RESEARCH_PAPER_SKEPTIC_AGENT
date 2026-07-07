import React from "react";

export default function LogsPanel({ logs }) {
  if (!logs || logs.length === 0) {
    return (
      <div className="panel logs">
        <span className="eyebrow">Run log</span>
        <p className="bullets__empty">No reviews yet. Run one to see it logged here.</p>
      </div>
    );
  }

  return (
    <div className="panel logs">
      <span className="eyebrow">Run log</span>
      <table className="logs__table">
        <thead>
          <tr>
            <th>#</th>
            <th>Title</th>
            <th>Source</th>
          
            <th>Risk</th>
            <th>When</th>
          </tr>
        </thead>
        <tbody>
          {logs.map((run) => (
            <tr key={run.id}>
              <td>{run.id}</td>
              <td className="logs__title">{run.paper_title}</td>
              <td>{run.source_type}</td>
              
              <td>
                <span className={`pill pill--${run.risk_level}`}>{run.risk_score}</span>
              </td>
              <td>{new Date(run.created_at).toLocaleString()}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
