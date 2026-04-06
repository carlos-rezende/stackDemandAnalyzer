"""
SQLite helpers for demanded stacks and analysis history.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = PROJECT_ROOT / "data" / "career_analyzer.db"
DEFAULT_STACKS_JSON = PROJECT_ROOT / "data" / "job_stacks.json"


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    demanded_cols = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(demanded_stacks)").fetchall()
    }
    expected_demanded_cols = {"id", "name", "category", "weight", "trend"}
    if demanded_cols and demanded_cols != expected_demanded_cols:
        conn.execute("DROP TABLE demanded_stacks")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS demanded_stacks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL,
            weight REAL NOT NULL,
            trend REAL NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS analysis_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            input_source TEXT NOT NULL,
            linkedin_url TEXT,
            score REAL NOT NULL,
            matched_count INTEGER NOT NULL,
            missing_count INTEGER NOT NULL,
            payload_json TEXT NOT NULL
        )
        """
    )
    conn.commit()


def load_stacks_from_json(conn: sqlite3.Connection, json_path: Path | None = None) -> int:
    path = json_path or DEFAULT_STACKS_JSON
    if not path.is_file():
        return 0

    with path.open(encoding="utf-8") as file:
        rows = json.load(file)

    conn.execute("DELETE FROM demanded_stacks")
    inserted = 0
    for row in rows:
        name = str(row.get("name", "")).strip()
        category = str(row.get("category", "other")).strip().lower() or "other"
        weight = float(row.get("weight", 1.0) or 1.0)
        trend = float(row.get("trend", 0.5) or 0.5)
        if not name:
            continue
        conn.execute(
            """
            INSERT INTO demanded_stacks (name, category, weight, trend)
            VALUES (?, ?, ?, ?)
            """,
            (name, category, weight, trend),
        )
        inserted += 1
    conn.commit()
    return inserted


def get_dataset(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    cursor = conn.execute(
        """
        SELECT name, category, weight, trend
        FROM demanded_stacks
        ORDER BY weight DESC, trend DESC, name ASC
        """
    )
    return [dict(row) for row in cursor.fetchall()]


def save_analysis_history(
    conn: sqlite3.Connection,
    input_source: str,
    linkedin_url: str | None,
    score: float,
    matched_count: int,
    missing_count: int,
    payload: dict[str, Any],
) -> int:
    cursor = conn.execute(
        """
        INSERT INTO analysis_history (
            created_at, input_source, linkedin_url, score, matched_count, missing_count, payload_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            datetime.now(timezone.utc).isoformat(),
            input_source,
            linkedin_url,
            float(score),
            int(matched_count),
            int(missing_count),
            json.dumps(payload, ensure_ascii=False),
        ),
    )
    conn.commit()
    return int(cursor.lastrowid)


def get_history_payloads(conn: sqlite3.Connection, limit: int = 1000) -> list[dict[str, Any]]:
    cursor = conn.execute(
        """
        SELECT payload_json
        FROM analysis_history
        ORDER BY id DESC
        LIMIT ?
        """,
        (int(limit),),
    )
    payloads: list[dict[str, Any]] = []
    for row in cursor.fetchall():
        raw_json = row["payload_json"]
        try:
            payloads.append(json.loads(raw_json))
        except json.JSONDecodeError:
            continue
    return payloads


def get_history_entries(conn: sqlite3.Connection, limit: int = 2000) -> list[dict[str, Any]]:
    cursor = conn.execute(
        """
        SELECT created_at, payload_json
        FROM analysis_history
        ORDER BY id DESC
        LIMIT ?
        """,
        (int(limit),),
    )
    rows: list[dict[str, Any]] = []
    for row in cursor.fetchall():
        raw_json = row["payload_json"]
        try:
            payload = json.loads(raw_json)
        except json.JSONDecodeError:
            continue
        rows.append(
            {
                "created_at": row["created_at"],
                "payload": payload,
            }
        )
    return rows


def get_score_history(conn: sqlite3.Connection, limit: int = 200) -> list[dict[str, Any]]:
    cursor = conn.execute(
        """
        SELECT id, created_at, score
        FROM analysis_history
        ORDER BY id ASC
        LIMIT ?
        """,
        (int(limit),),
    )
    return [dict(row) for row in cursor.fetchall()]


def get_analysis_export(conn: sqlite3.Connection, history_id: int) -> dict[str, Any] | None:
    cursor = conn.execute(
        """
        SELECT id, created_at, input_source, linkedin_url, score, matched_count, missing_count, payload_json
        FROM analysis_history
        WHERE id = ?
        LIMIT 1
        """,
        (int(history_id),),
    )
    row = cursor.fetchone()
    if row is None:
        return None

    raw = dict(row)
    try:
        payload = json.loads(raw["payload_json"])
    except json.JSONDecodeError:
        payload = {}

    return {
        "history_id": raw["id"],
        "created_at": raw["created_at"],
        "input_source": raw["input_source"],
        "linkedin_url": raw["linkedin_url"],
        "score": raw["score"],
        "matched_count": raw["matched_count"],
        "missing_count": raw["missing_count"],
        "payload": payload,
    }


def ensure_db_ready(
    db_path: Path | None = None,
    json_path: Path | None = None,
) -> sqlite3.Connection:
    conn = get_connection(db_path)
    init_db(conn)
    load_stacks_from_json(conn, json_path)
    return conn
