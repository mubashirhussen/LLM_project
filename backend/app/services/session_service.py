from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import uuid

from app.config import APP_DB_PATH, MAX_CONVERSATION_HISTORY
from app.schemas.assistant import AssistantResult
from app.schemas.conversations import (
    ConversationDetail,
    ConversationSummary,
    MessageRecord,
)


def _get_conn(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS conversations (
            session_id TEXT PRIMARY KEY,
            title TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            message_id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            intent TEXT,
            risk_profile TEXT,
            priority TEXT,
            retrieval_status TEXT,
            FOREIGN KEY (session_id) REFERENCES conversations(session_id) ON DELETE CASCADE
        )
        """
    )
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_messages_session_ts ON messages (session_id, timestamp)"
    )
    return conn


def create_session(
    title: str | None = None,
    db_path: Path = APP_DB_PATH,
) -> str:
    """Create a new conversation session and return its session_id."""
    session_id = f"sess_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    with _get_conn(db_path) as conn:
        conn.execute(
            "INSERT INTO conversations (session_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (session_id, title, now, now),
        )
        conn.commit()
    return session_id


def save_turn(
    session_id: str,
    user_message: str,
    assistant_result: AssistantResult,
    retrieval_status: str | None = None,
    db_path: Path = APP_DB_PATH,
) -> str:
    """Persist user + assistant messages in a single transaction."""
    sid = session_id.strip() if session_id and session_id.strip() else f"sess_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    title_preview = user_message[:60]

    with _get_conn(db_path) as conn:
        existing = conn.execute(
            "SELECT 1 FROM conversations WHERE session_id = ?", (sid,)
        ).fetchone()
        if not existing:
            conn.execute(
                "INSERT INTO conversations (session_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (sid, title_preview, now, now),
            )
        else:
            conn.execute(
                "UPDATE conversations SET updated_at = ? WHERE session_id = ?",
                (now, sid),
            )

        conn.execute(
            """
            INSERT INTO messages (
                message_id, session_id, role, content, timestamp,
                intent, risk_profile, priority, retrieval_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"msg_{uuid.uuid4().hex[:12]}",
                sid,
                "user",
                user_message,
                now,
                assistant_result.intent,
                assistant_result.risk_profile,
                assistant_result.priority,
                retrieval_status,
            ),
        )
        conn.execute(
            """
            INSERT INTO messages (
                message_id, session_id, role, content, timestamp,
                intent, risk_profile, priority, retrieval_status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                f"msg_{uuid.uuid4().hex[:12]}",
                sid,
                "assistant",
                assistant_result.response_markdown,
                now,
                assistant_result.intent,
                assistant_result.risk_profile,
                assistant_result.priority,
                retrieval_status,
            ),
        )
        conn.commit()
    return sid


def list_conversations(
    limit: int = 20,
    db_path: Path = APP_DB_PATH,
) -> list[ConversationSummary]:
    if not db_path.exists():
        return []
    with _get_conn(db_path) as conn:
        rows = conn.execute(
            """
            SELECT c.session_id, c.title, c.created_at, c.updated_at, COUNT(m.message_id)
            FROM conversations c
            LEFT JOIN messages m ON c.session_id = m.session_id
            GROUP BY c.session_id
            ORDER BY c.updated_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [
        ConversationSummary(
            session_id=r[0],
            title=r[1],
            created_at=r[2],
            updated_at=r[3],
            message_count=r[4],
        )
        for r in rows
    ]


def get_conversation(
    session_id: str,
    limit: int | None = None,
    db_path: Path = APP_DB_PATH,
) -> ConversationDetail | None:
    if not session_id or not db_path.exists():
        return None
    with _get_conn(db_path) as conn:
        conv = conn.execute(
            "SELECT session_id, title, created_at, updated_at FROM conversations WHERE session_id = ?",
            (session_id,),
        ).fetchone()
        if not conv:
            return None

        query = """
            SELECT message_id, session_id, role, content, timestamp,
                   intent, risk_profile, priority, retrieval_status
            FROM messages
            WHERE session_id = ?
            ORDER BY timestamp ASC, rowid ASC
        """
        params: tuple = (session_id,)
        if limit is not None:
            query += " LIMIT ?"
            params = (session_id, limit)

        rows = conn.execute(query, params).fetchall()

    messages = [
        MessageRecord(
            message_id=r[0],
            session_id=r[1],
            role=r[2],
            content=r[3],
            timestamp=r[4],
            intent=r[5],
            risk_profile=r[6],
            priority=r[7],
            retrieval_status=r[8],
        )
        for r in rows
    ]
    return ConversationDetail(
        session_id=conv[0],
        title=conv[1],
        created_at=conv[2],
        updated_at=conv[3],
        messages=messages,
    )


def delete_conversation(
    session_id: str,
    db_path: Path = APP_DB_PATH,
) -> bool:
    if not session_id or not db_path.exists():
        return False
    with _get_conn(db_path) as conn:
        cursor = conn.execute(
            "DELETE FROM conversations WHERE session_id = ?",
            (session_id,),
        )
        conn.commit()
        return cursor.rowcount > 0


# Backward-compatible helpers used by earlier unit tests.
def record_session_turn(
    session_id: str,
    intent: str,
    summary: str,
    db_path: Path = APP_DB_PATH,
) -> None:
    if not session_id:
        return
    now = datetime.now(timezone.utc).isoformat()
    with _get_conn(db_path) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO conversations (session_id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (session_id, summary[:60], now, now),
        )
        conn.execute(
            """
            INSERT INTO messages (message_id, session_id, role, content, timestamp, intent)
            VALUES (?, ?, 'user', ?, ?, ?)
            """,
            (f"msg_{uuid.uuid4().hex[:12]}", session_id, summary, now, intent),
        )
        conn.commit()


def get_session_context(
    session_id: str,
    limit: int = MAX_CONVERSATION_HISTORY,
    db_path: Path = APP_DB_PATH,
) -> list[dict[str, str]]:
    detail = get_conversation(session_id, limit=limit, db_path=db_path)
    if not detail:
        return []
    return [
        {"intent": m.intent or "", "summary": m.content, "created_at": m.timestamp}
        for m in detail.messages
    ]
