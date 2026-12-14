from app.schemas.actions import ActionResult
from app.schemas.ingestion import IngestionResult
from app.services.action_router import route_and_execute
from app.services.rag_service import retrieve_rag_context
from app.services.ticket_service import create_support_ticket

MAX_AGENT_STEPS = 3


def run_agent_loop(
    intent_result: IngestionResult,
) -> tuple[ActionResult, list[dict[str, str]]]:
    """Bounded deterministic Plan -> Execute -> Verify loop (max 3 steps)."""
    steps = 0
    action_result = route_and_execute(intent_result)
    steps += 1

    # Step 2 (Verify & Escalate): if an order is Delayed, auto-escalate a ticket.
    if (
        steps < MAX_AGENT_STEPS
        and action_result.tool_name == "order_lookup"
        and action_result.status == "executed"
        and (action_result.data or {}).get("order_status") == "Delayed"
    ):
        action_result = create_support_ticket(intent_result)
        steps += 1

    # Step 3 (Ground): retrieve RAG context (ChromaDB + static KB) if no tool executed.
    kb_context: list[dict[str, str]] = []
    if steps < MAX_AGENT_STEPS and action_result.status == "skipped":
        kb_context = retrieve_rag_context(intent_result.summary)

    return action_result, kb_context
