from datetime import datetime, timezone
import json
from pathlib import Path
import re
import threading
from typing import Any

from app.config import AUDIT_LOG_PATH
from app.schemas.actions import ActionResult
from app.schemas.assistant import AssistantResult
from app.schemas.audit import AuditRecord

_audit_lock = threading.Lock()

# Redact long digit sequences (e.g. card numbers) and secret-like key=value pairs.
_CARD_RE = re.compile(r"\b(?:\d[ -]*?){13,19}\b")
_SECRET_RE = re.compile(
    r"(?i)\b(password|otp|pin|api[_-]?key|secret|token)\s*[:=]\s*\S+"
)


def _sanitize_preview(message: str, max_len: int = 120) -> str:
    cleaned = _CARD_RE.sub("[REDACTED_NUMBER]", message)
    cleaned = _SECRET_RE.sub(r"\1=[REDACTED]", cleaned)
    return cleaned[:max_len]


def record_audit_event(
    message: str,
    assistant_result: AssistantResult,
    audit_path: Path = AUDIT_LOG_PATH,
) -> dict[str, Any]:
    """Append a structured audit record for a processed request."""
    record = AuditRecord(
        timestamp=datetime.now(timezone.utc).isoformat(),
        message_preview=_sanitize_preview(message),
        intent=assistant_result.intent,
        risk_profile=assistant_result.risk_profile,
        priority=assistant_result.priority,
        requires_action=assistant_result.requires_action,
        action_result=assistant_result.action_result,
        estimated_input_tokens=assistant_result.token_metadata.estimated_input_tokens,
    )
    payload = record.model_dump()
    _append_jsonl(payload, audit_path)
    return payload


def record_failure_event(
    message: str,
    error_type: str,
    audit_path: Path = AUDIT_LOG_PATH,
) -> dict[str, Any]:
    """Append a safe failure audit record without exposing provider secrets."""
    record = AuditRecord(
        timestamp=datetime.now(timezone.utc).isoformat(),
        message_preview=_sanitize_preview(message),
        intent="unknown",
        risk_profile="unknown",
        priority="low",
        requires_action=False,
        action_result=ActionResult(
            tool_name=None,
            status="skipped",
            data={"error_type": error_type},
        ),
        estimated_input_tokens=0,
    )
    payload = record.model_dump()
    _append_jsonl(payload, audit_path)
    return payload


def _append_jsonl(payload: dict[str, Any], audit_path: Path) -> None:
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(payload, ensure_ascii=False) + "\n"
    with _audit_lock:
        with audit_path.open("a", encoding="utf-8") as f:
            f.write(line)


def get_recent_audit_events(
    limit: int = 20,
    audit_path: Path = AUDIT_LOG_PATH,
) -> list[dict[str, Any]]:
    """Return the most recent valid audit records (newest first)."""
    if not audit_path.exists():
        return []

    with _audit_lock:
        with audit_path.open("r", encoding="utf-8") as f:
            lines = [line.strip() for line in f if line.strip()]

    parsed: list[dict[str, Any]] = []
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
