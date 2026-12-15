from datetime import datetime, timezone
from pathlib import Path
import sqlite3

from app.config import DATA_DIR

SESSIONS_DB_PATH = DATA_DIR / "sessions.db"


def _get_conn(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS session_turns (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            intent TEXT NOT NULL,
            summary TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    return conn


def record_session_turn(
    session_id: str,
    intent: str,
    summary: str,
    db_path: Path = SESSIONS_DB_PATH,
) -> None:
    """Persist a validated, summarized turn for a session."""
    if not session_id:
        return
    with _get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO session_turns (session_id, intent, summary, created_at) VALUES (?, ?, ?, ?)",
            (session_id, intent, summary, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()


def get_session_context(
    session_id: str,
    limit: int = 5,
    db_path: Path = SESSIONS_DB_PATH,
) -> list[dict[str, str]]:
    """Return the most recent summarized turns for a session (oldest first)."""
    if not session_id or not db_path.exists():
        return []
    with _get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT intent, summary, created_at
            FROM session_turns
            WHERE session_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()
    return [
        {"intent": r[0], "summary": r[1], "created_at": r[2]}
        for r in reversed(rows)
    ]
