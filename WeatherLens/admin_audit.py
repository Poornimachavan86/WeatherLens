"""Lightweight local audit trail for WeatherLens admin actions.

For production persistence on Streamlit Community Cloud, replace this local SQLite
store with a managed database insert-only audit role or external log service.
"""
from pathlib import Path
import sqlite3
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent
AUDIT_DB = ROOT / 'data' / 'weatherlens_audit.sqlite3'


def record_event(actor, action, details=''):
    AUDIT_DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(AUDIT_DB) as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS audit_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            occurred_at TEXT NOT NULL,
            actor TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT NOT NULL
        )''')
        conn.execute('INSERT INTO audit_events(occurred_at, actor, action, details) VALUES (?, ?, ?, ?)',
                     (datetime.now(timezone.utc).isoformat(), str(actor)[:120], str(action)[:120], str(details)[:500]))


def recent_events(limit=200):
    if not AUDIT_DB.exists():
        return []
    with sqlite3.connect(AUDIT_DB) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute('SELECT occurred_at, actor, action, details FROM audit_events ORDER BY id DESC LIMIT ?',
                            (max(1, min(int(limit), 1000)),)).fetchall()
    return [dict(row) for row in rows]
