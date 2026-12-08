import pytest
from pydantic import ValidationError

from app.schemas.assistant import AssistantResult
from app.schemas.ingestion import IngestionRequest, IngestionResult
from app.services.action_router import route_and_execute
from app.services.audit_service import get_recent_audit_events, record_audit_event


def test_request_trims_message():
    request = IngestionRequest(message="  Hi there  ")
    assert request.message == "Hi there"


def test_request_rejects_blank_message():
    with pytest.raises(ValidationError):
        IngestionRequest(message="   ")


def test_result_rejects_invalid_intent():
    with pytest.raises(ValidationError):
        IngestionResult(
            intent="shopping",
            risk_profile="low",
            priority="low",
            requires_action=False,
            summary="A test",
        )


def test_result_accepts_valid_data():
    result = IngestionResult(
        intent="greeting",
        risk_profile="low",
        priority="low",
        requires_action=False,
        summary="The user greeted the assistant.",
    )
    assert result.intent == "greeting"
    assert result.token_metadata.estimated_input_tokens == 0


def test_router_skips_when_no_action_required():
    result = IngestionResult(
        intent="greeting",
        risk_profile="low",
        priority="low",
        requires_action=False,
        summary="User said hello.",
    )
    action = route_and_execute(result)
    assert action.tool_name is None
    assert action.status == "skipped"
    assert action.data is None


def test_router_executes_current_time():
    result = IngestionResult(
        intent="current_time",
        risk_profile="low",
        priority="low",
        requires_action=True,
        summary="User asked for the current time.",
    )
    tool_result = route_and_execute(result)
    assert tool_result is not None
    assert tool_result.tool_name == "get_current_utc_time"
    assert tool_result.status == "executed"
    assert "utc_iso" in tool_result.data


def test_router_looks_up_known_order():
    result = IngestionResult(
        intent="order_tracking",
        risk_profile="medium",
        priority="medium",
        requires_action=True,
        summary="User is asking about order ORD-1001.",
    )
    tool_result = route_and_execute(result)
    assert tool_result is not None
    assert tool_result.tool_name == "order_lookup"
    assert tool_result.status == "executed"
    assert tool_result.data["order_id"] == "ORD-1001"


def test_router_escalates_high_risk_payment_issue():
    result = IngestionResult(
        intent="payment_issue",
        risk_profile="high",
        priority="high",
        requires_action=True,
        summary="User reports duplicate charge.",
    )
    tool_result = route_and_execute(result)
    assert tool_result is not None
    assert tool_result.tool_name == "create_support_ticket"
    assert tool_result.status == "escalated"
    assert tool_result.data["ticket_id"].startswith("TKT-")


def test_audit_service_records_and_reads_events(tmp_path):
    audit_file = tmp_path / "audit.jsonl"
    assistant_result = AssistantResult(
        intent="current_time",
        risk_profile="low",
        priority="low",
        requires_action=True,
        summary="User asked for the current time.",
        response_markdown="The current UTC time is ...",
    )
    record_audit_event("What time is it?", assistant_result, audit_path=audit_file)
    events = get_recent_audit_events(limit=5, audit_path=audit_file)
    assert len(events) == 1
    assert events[0]["intent"] == "current_time"
    assert events[0]["message_preview"] == "What time is it?"
