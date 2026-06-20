# src/db/database.py
"""
SQLite Persistence Engine (Module 4 Storage Layer)

Manages the persistent relational audit log for the manufacturing facility.
Enforces strict schema constraints matching mandatory compliance reporting standards.
"""

import sqlite3
from typing import List, Dict, Any, Optional
from pathlib import Path

DB_PATH = Path("outputs/compliance_audit.db")


def get_connection() -> sqlite3.Connection:
    """Establishes an isolated SQLite connection with dictionary row factories."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    Initializes the immutable audit log table.
    Enforces all nine mandatory reporting fields specified in Module 4.
    """
    query = """
    CREATE TABLE IF NOT EXISTS audit_log (
        event_id TEXT PRIMARY KEY,
        timestamp TEXT NOT NULL,
        clip_id TEXT NOT NULL,
        zone TEXT NOT NULL,
        behavior_class TEXT NOT NULL,
        policy_rule_ref TEXT NOT NULL,
        event_description TEXT NOT NULL,
        severity TEXT NOT NULL,
        escalation_action TEXT NOT NULL
    )
    """
    with get_connection() as conn:
        conn.execute(query)
        conn.commit()


def insert_audit_record(record: Dict[str, Any]):
    """Inserts a validated, immutable compliance record into the audit store."""
    query = """
    INSERT INTO audit_log (
        event_id, timestamp, clip_id, zone, behavior_class, 
        policy_rule_ref, event_description, severity, escalation_action
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """
    values = (
        record["event_id"],
        record["timestamp"],
        record["clip_id"],
        record["zone"],
        record["behavior_class"],
        record["policy_rule_ref"],
        record["event_description"],
        record["severity"],
        record["escalation_action"]
    )
    with get_connection() as conn:
        conn.execute(query, values)
        conn.commit()


def fetch_audit_logs(
    severity_filter: Optional[str] = None,
    behavior_filter: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    """Fetches filtered historical compliance records for the operations dashboard."""
    query = "SELECT * FROM audit_log WHERE 1=1"
    params = []

    if severity_filter and severity_filter != "ALL":
        query += " AND severity = ?"
        params.append(severity_filter)

    if behavior_filter and behavior_filter != "ALL":
        query += " AND behavior_class = ?"
        params.append(behavior_filter)

    query += " ORDER BY timestamp DESC LIMIT ?"
    params.append(limit)

    with get_connection() as conn:
        cursor = conn.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]