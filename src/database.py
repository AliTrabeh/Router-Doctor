from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def init_db(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS check_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    check_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    value REAL,
                    unit TEXT,
                    message TEXT NOT NULL,
                    details_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS diagnoses (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    overall_status TEXT NOT NULL,
                    likely_cause TEXT NOT NULL,
                    recommended_actions_json TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    status TEXT NOT NULL,
                    message TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS fix_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    fix_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details_json TEXT NOT NULL
                );
                """
            )

    def insert_check_result(self, result: dict[str, Any]) -> int:
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO check_results (
                    timestamp, check_name, status, value, unit, message, details_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    utc_now_iso(),
                    result.get("name", "unknown"),
                    result.get("status", "unknown"),
                    result.get("value"),
                    result.get("unit"),
                    result.get("message", ""),
                    json.dumps(result.get("details", {}), sort_keys=True),
                ),
            )
            return int(cursor.lastrowid)

    def insert_check_results(self, results: list[dict[str, Any]]) -> None:
        for result in results:
            self.insert_check_result(result)

    def insert_diagnosis(self, diagnosis: dict[str, Any]) -> int:
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO diagnoses (
                    timestamp, overall_status, likely_cause, recommended_actions_json
                ) VALUES (?, ?, ?, ?)
                """,
                (
                    utc_now_iso(),
                    diagnosis["overall_status"],
                    diagnosis["likely_cause"],
                    json.dumps(diagnosis.get("recommended_actions", [])),
                ),
            )
            return int(cursor.lastrowid)

    def insert_alert(self, status: str, message: str) -> int:
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO alerts (timestamp, status, message)
                VALUES (?, ?, ?)
                """,
                (utc_now_iso(), status, message),
            )
            return int(cursor.lastrowid)

    def get_latest_alert(self) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM alerts ORDER BY id DESC LIMIT 1"
            ).fetchone()

    def fetch_recent_check_results(self, limit: int = 20) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM check_results ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()

    def fetch_recent_diagnoses(self, limit: int = 20) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM diagnoses ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()

    def get_latest_diagnosis(self) -> sqlite3.Row | None:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM diagnoses ORDER BY id DESC LIMIT 1"
            ).fetchone()

    def get_latest_check_results_by_name(self) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                """
                SELECT cr.*
                FROM check_results cr
                INNER JOIN (
                    SELECT check_name, MAX(id) AS max_id
                    FROM check_results
                    GROUP BY check_name
                ) latest
                    ON cr.check_name = latest.check_name
                    AND cr.id = latest.max_id
                ORDER BY cr.check_name
                """
            ).fetchall()

    def insert_fix_attempt(self, attempt: dict[str, Any]) -> int:
        with self.connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO fix_attempts (
                    timestamp, fix_name, status, message, details_json
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    utc_now_iso(),
                    attempt.get("name", "unknown"),
                    attempt.get("status", "unknown"),
                    attempt.get("message", ""),
                    json.dumps(attempt.get("details", {}), sort_keys=True),
                ),
            )
            return int(cursor.lastrowid)

    def fetch_recent_fix_attempts(self, limit: int = 10) -> list[sqlite3.Row]:
        with self.connect() as conn:
            return conn.execute(
                "SELECT * FROM fix_attempts ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
