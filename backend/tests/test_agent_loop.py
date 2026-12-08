from app.schemas.ingestion import IngestionResult
from app.services.agent_loop import run_agent_loop
from app.services.session_service import get_session_context, record_session_turn


def test_agent_loop_grounds_skipped_intent_with_rag():
    result = IngestionResult(
        intent="general_question",
        risk_profile="low",
        priority="low",
        requires_action=False,
        summary="How can I reset my password?",
    )
    action_result, kb_context = run_agent_loop(result)
    assert action_result.status == "skipped"
    assert len(kb_context) >= 1


def test_session_memory_records_and_reads_turns(tmp_path):
    db_path = tmp_path / "sessions.db"
    record_session_turn("sess-1", "greeting", "User said hi.", db_path=db_path)
    record_session_turn("sess-1", "order_tracking", "User asked about ORD-1001.", db_path=db_path)

    turns = get_session_context("sess-1", limit=5, db_path=db_path)
    assert len(turns) == 2
    assert turns[0]["intent"] == "greeting"
    assert turns[1]["intent"] == "order_tracking"
