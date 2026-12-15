from datetime import datetime, timezone
import json
from pathlib import Path
import threading
import uuid

from app.config import TICKETS_LOG_PATH
from app.schemas.actions import ActionResult
from app.schemas.ingestion import IngestionResult

_ticket_lock = threading.Lock()


def create_support_ticket(
    intent_result: IngestionResult,
    tickets_path: Path = TICKETS_LOG_PATH,
) -> ActionResult:
    """Create and persist a support escalation ticket in JSONL format."""
    ticket = {
        "ticket_id": f"TKT-{uuid.uuid4().hex[:8].upper()}",
        "priority": intent_result.priority,
        "risk_profile": intent_result.risk_profile,
        "summary": intent_result.summary,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    tickets_path.parent.mkdir(parents=True, exist_ok=True)
    with _ticket_lock:
        with tickets_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(ticket, ensure_ascii=False) + "\n")

    return ActionResult(
        tool_name="create_support_ticket",
        status="escalated",
        data=ticket,
    )


def get_recent_tickets(
    limit: int = 20,
    tickets_path: Path = TICKETS_LOG_PATH,
) -> list[dict]:
    """Return the most recent escalation tickets (newest first)."""
    if not tickets_path.exists():
        return []

    with _ticket_lock:
        with tickets_path.open("r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]

    parsed: list[dict] = []
    for line in reversed(lines):
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                parsed.append(item)
        except json.JSONDecodeError:
            continue
        if len(parsed) >= limit:
            break

    return parsed
