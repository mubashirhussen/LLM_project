from app.schemas.actions import ActionResult
from app.schemas.assistant import AssistantResult
from app.services.audit_service import get_recent_audit_events, record_audit_event


def _make_assistant_result(intent: str = "greeting") -> AssistantResult:
    return AssistantResult(
        intent=intent,
        risk_profile="low",
        priority="low",
        requires_action=False,
        summary="Test summary.",
        action_result=ActionResult(tool_name=None, status="skipped", data=None),
        response_markdown="Hello!",
    )


def test_audit_append_and_newest_first(tmp_path):
    audit_file = tmp_path / "audit.jsonl"
    record_audit_event("First message", _make_assistant_result("greeting"), audit_path=audit_file)
    record_audit_event("Second message", _make_assistant_result("general_question"), audit_path=audit_file)

    events = get_recent_audit_events(limit=10, audit_path=audit_file)
    assert len(events) == 2
    assert events[0]["message_preview"] == "Second message"
    assert events[1]["message_preview"] == "First message"


def test_audit_missing_file_returns_empty(tmp_path):
    assert get_recent_audit_events(limit=10, audit_path=tmp_path / "missing.jsonl") == []


def test_audit_ignores_malformed_lines(tmp_path):
    audit_file = tmp_path / "audit.jsonl"
    record_audit_event("Valid message", _make_assistant_result(), audit_path=audit_file)
    with audit_file.open("a", encoding="utf-8") as f:
        f.write("{not valid json\n")

    events = get_recent_audit_events(limit=10, audit_path=audit_file)
    assert len(events) == 1
    assert events[0]["message_preview"] == "Valid message"


def test_audit_redacts_sensitive_patterns(tmp_path):
    audit_file = tmp_path / "audit.jsonl"
    record_audit_event(
        "My card 4111 2222 3333 4444 and password=secret123",
        _make_assistant_result(),
        audit_path=audit_file,
    )
    events = get_recent_audit_events(limit=10, audit_path=audit_file)
    preview = events[0]["message_preview"]
    assert "4111" not in preview
    assert "secret123" not in preview
    assert "[REDACTED_NUMBER]" in preview
    assert "[REDACTED]" in preview
