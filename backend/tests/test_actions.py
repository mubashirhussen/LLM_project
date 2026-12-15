from datetime import datetime

from app.schemas.ingestion import IngestionResult
from app.services.action_router import route_and_execute
from app.services.order_service import lookup_order
from app.services.ticket_service import create_support_ticket


def test_rule_a_no_action_returns_skipped():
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


def test_rule_b_payment_issue_escalates(tmp_path, monkeypatch):
    tickets_file = tmp_path / "tickets.jsonl"
    monkeypatch.setattr("app.services.ticket_service.TICKETS_LOG_PATH", tickets_file)

    result = IngestionResult(
        intent="payment_issue",
        risk_profile="low",
        priority="medium",
        requires_action=True,
        summary="User reports a billing error.",
    )
    action = create_support_ticket(result, tickets_path=tickets_file)
    assert action.tool_name == "create_support_ticket"
    assert action.status == "escalated"
    assert action.data["ticket_id"].startswith("TKT-")
    assert action.data["priority"] == "medium"
    assert action.data["risk_profile"] == "low"
    assert tickets_file.exists()


def test_rule_c_current_time_returns_utc_iso():
    result = IngestionResult(
        intent="current_time",
        risk_profile="low",
        priority="low",
        requires_action=True,
        summary="User asked for the current time.",
    )
    action = route_and_execute(result)
    assert action.tool_name == "get_current_utc_time"
    assert action.status == "executed"
    parsed = datetime.fromisoformat(action.data["utc_iso"])
    assert parsed.tzinfo is not None


def test_rule_d_order_lookup_found_and_not_found():
    found = lookup_order("Where is my order ord-1001?")
    assert found.tool_name == "order_lookup"
    assert found.status == "executed"
    assert found.data["order_id"] == "ORD-1001"
    assert found.data["order_status"] == "Shipped"

    missing_id = lookup_order("Where is my order?")
    assert missing_id.tool_name == "order_lookup"
    assert missing_id.status == "not_found"

    unknown_id = lookup_order("Where is ORD-9999?")
    assert unknown_id.tool_name == "order_lookup"
    assert unknown_id.status == "not_found"


def test_rule_e_other_intents_skipped():
    result = IngestionResult(
        intent="general_question",
        risk_profile="low",
        priority="low",
        requires_action=True,
        summary="User asked a general question.",
    )
    action = route_and_execute(result)
    assert action.tool_name is None
    assert action.status == "skipped"
    assert action.data is None
