"""Audit trail: PostgreSQL first, local SQLite if the database role cannot write."""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from database.db import get_connection

LOCAL = Path(__file__).with_name("audit_local.db")


def _local():
    conn = sqlite3.connect(LOCAL)
    conn.execute("CREATE TABLE IF NOT EXISTS audit_logs (at TEXT, actor TEXT, action TEXT)")
    return conn


def log_event(actor, action):
    row = (str(actor)[:80], str(action)[:120])
    try:
        with get_connection(connect_timeout=5) as conn:
            conn.execute("INSERT INTO audit_logs (actor, action) VALUES (%s, %s)", row)
        return "database"
    except Exception:
        conn = _local()
        with conn:
            conn.execute("INSERT INTO audit_logs VALUES (?, ?, ?)",
                         (datetime.now(timezone.utc).isoformat(timespec="seconds"), *row))
        conn.close()
        return "local"


def recent_events(limit=100):
    """Return (rows, source)."""
    query = "SELECT at, actor, action FROM audit_logs ORDER BY at DESC LIMIT "
    try:
        with get_connection(connect_timeout=5) as conn:
            rows, source = conn.execute(query + "%s", (limit,)).fetchall(), "database"
    except Exception:
        conn = _local()
        rows, source = conn.execute(query + "?", (limit,)).fetchall(), "local"
        conn.close()
    return [{"Time (UTC)": str(r[0]), "User": r[1], "Action": r[2]} for r in rows], source
