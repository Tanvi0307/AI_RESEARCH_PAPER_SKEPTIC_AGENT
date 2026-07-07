"""
database.py
Minimal SQLite logging so every agent run (input, output, risk score,
timestamp) is auditable — the "Logs/evaluation sheet" module from the
project brief.
"""

from __future__ import annotations
import sqlite3
import json
import os
from datetime import datetime, timezone
from typing import Dict, List

DB_PATH = os.path.join(os.path.dirname(__file__), "skeptic_agent.db")


def init_db() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            paper_title TEXT,
            source_type TEXT,
            analysis_mode TEXT,
            risk_score INTEGER,
            risk_level TEXT,
            summary TEXT,
            output_json TEXT
        )
        """
    )
    conn.commit()
    conn.close()


def log_run(review: Dict) -> int:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(
        """
        INSERT INTO runs (created_at, paper_title, source_type, analysis_mode, risk_score, risk_level, summary, output_json)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(),
            review.get("paper_title"),
            review.get("source_type", "text"),
            review.get("analysis_mode"),
            review.get("risk_score"),
            review.get("risk_level"),
            review.get("summary"),
            json.dumps(review),
        ),
    )
    conn.commit()
    run_id = cur.lastrowid
    conn.close()
    return run_id


def get_recent_runs(limit: int = 20) -> List[Dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, created_at, paper_title, source_type, analysis_mode, risk_score, risk_level, summary FROM runs "
        "ORDER BY id DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]
