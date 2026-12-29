"""Admin audit trail stored in PostgreSQL."""
from database.db import get_connection

CREATE = """CREATE TABLE IF NOT EXISTS audit_logs (
  id BIGSERIAL PRIMARY KEY, at TIMESTAMPTZ NOT NULL DEFAULT now(),
  actor TEXT NOT NULL, action TEXT NOT NULL)"""


def log_event(actor, action):
    """Record an event. Never blocks the app; returns False if it was not saved."""
    try:
        with get_connection(connect_timeout=5) as conn:
            conn.execute(CREATE)
            conn.execute("INSERT INTO audit_logs (actor, action) VALUES (%s, %s)",
                         (str(actor)[:80], str(action)[:120]))
        return True
    except Exception:
        return False


def recent_events(limit=100):
    with get_connection(connect_timeout=5) as conn:
        conn.execute(CREATE)
        rows = conn.execute("SELECT at, actor, action FROM audit_logs "
                            "ORDER BY id DESC LIMIT %s", (limit,)).fetchall()
    return [{"Time": r[0], "User": r[1], "Action": r[2]} for r in rows]
