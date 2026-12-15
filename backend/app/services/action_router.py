from datetime import datetime, timezone

from app.schemas.actions import ActionResult
from app.schemas.ingestion import IngestionResult
from app.services.order_service import lookup_order
from app.services.ticket_service import create_support_ticket
from app.utils.logger import get_logger

log = get_logger(__name__)


def get_current_utc_time() -> ActionResult:
    """Return the current timezone-aware UTC timestamp in ISO 8601 format."""
    return ActionResult(
        tool_name="get_current_utc_time",
        status="executed",
        data={"utc_iso": datetime.now(timezone.utc).isoformat()},
    )


def route_and_execute(intent_result: IngestionResult) -> ActionResult:
    """Deterministically route a validated IngestionResult to an allowlisted tool."""
    # Rule A: No action
    if not intent_result.requires_action:
        return ActionResult(tool_name=None, status="skipped", data=None)

    # Rule B: High-risk or payment escalation
    if intent_result.risk_profile == "high" or intent_result.intent == "payment_issue":
        result = create_support_ticket(intent_result)
    # Rule C: Current time
    elif intent_result.intent == "current_time":
        result = get_current_utc_time()
    # Rule D: Order tracking
    elif intent_result.intent == "order_tracking":
        result = lookup_order(intent_result.summary)
    # Rule E: Other intents
    else:
        result = ActionResult(tool_name=None, status="skipped", data=None)

    log.info("Action router: tool=%s, status=%s", result.tool_name, result.status)
    return result
