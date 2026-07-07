import React, { useEffect, useState, useCallback } from "react";
import UploadForm from "./components/UploadForm.jsx";
import ReviewOutput from "./components/ReviewOutput.jsx";
import LogsPanel from "./components/LogsPanel.jsx";
import Loader from "./components/Loader.jsx";

const API_BASE = "/api";

export default function App() {
  const [review, setReview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [logs, setLogs] = useState([]);

  const refreshLogs = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/logs`);
      if (res.ok) setLogs(await res.json());
    } catch {
      // logs are non-critical; fail silently
    }
  }, []);

  useEffect(() => {
    refreshLogs();
  }, [refreshLogs]);

  const handleTextSubmit = async ({ title, text }) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/analyze/text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title, text }),
      });
      if (!res.ok) {
        const detail = (await res.json().catch(() => ({}))).detail;
        throw new Error(
          detail ||
            `Analysis failed (server returned ${res.status}, no error detail — check the backend terminal for a traceback).`
        );
      }
      const data = await res.json();
      setReview(data);
      refreshLogs();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleFileSubmit = async ({ title, file, handwritten }) => {
    setLoading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      if (title) formData.append("title", title);
      formData.append("handwritten", handwritten ? "true" : "false");
      const res = await fetch(`${API_BASE}/analyze/file`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) {
        const detail = (await res.json().catch(() => ({}))).detail;
        throw new Error(
          detail ||
            `Analysis failed (server returned ${res.status}, no error detail — check the backend terminal for a traceback).`
        );
      }
      const data = await res.json();
      setReview(data);
      refreshLogs();
    } catch (err) {
      setError(
        err.message === "Failed to fetch"
          ? "Couldn't reach the backend — it may have restarted mid-request or isn't running. Try again in a moment."
          : err.message
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app">
      <header className="app__header">
        <div className="app__brand">
          <span className="app__mark">§</span>
          <div>
            <h1>Skeptic</h1>
            <p>An agent that reads papers the way a reviewer #2 would.</p>
          </div>
        </div>
        
      </header>

      <main className="app__main">
        <UploadForm onSubmitText={handleTextSubmit} onSubmitFile={handleFileSubmit} disabled={loading} />

        {loading && <Loader label="Cross-examining the paper…" />}
        {error && <div className="panel error">⚠ {error}</div>}
        {!loading && review && <ReviewOutput review={review} />}

        <LogsPanel logs={logs} />
      </main>

      <footer className="app__footer">
        <span>AI Research Paper Skeptic Agent — student project, not a substitute for peer review.</span>
      </footer>
    </div>
  );
}
