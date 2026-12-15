from fastapi.testclient import TestClient

from app.main import app
from app.schemas.actions import ActionResult
from app.schemas.assistant import AssistantResult
from app.schemas.ingestion import IngestionResult
from app.services.session_service import (
    create_session,
    delete_conversation,
    get_conversation,
    list_conversations,
    save_turn,
)

client = TestClient(app)


def _make_assistant_result(text: str = "Hello!") -> AssistantResult:
    return AssistantResult(
        intent="greeting",
        risk_profile="low",
        priority="low",
        requires_action=False,
        summary="User greeted.",
        action_result=ActionResult(tool_name=None, status="skipped", data=None),
        response_markdown=text,
    )


def test_conversation_persistence_and_isolation(tmp_path):
    db = tmp_path / "app.db"
    sid1 = create_session("Session 1", db_path=db)
    sid2 = create_session("Session 2", db_path=db)

    save_turn(sid1, "Hi from 1", _make_assistant_result("Reply 1"), db_path=db)
    save_turn(sid2, "Hi from 2", _make_assistant_result("Reply 2"), db_path=db)

    c1 = get_conversation(sid1, db_path=db)
    c2 = get_conversation(sid2, db_path=db)
    assert c1 is not None and len(c1.messages) == 2
    assert c1.messages[0].content == "Hi from 1"
    assert c1.messages[1].content == "Reply 1"
    assert c2 is not None and len(c2.messages) == 2
    assert c2.messages[0].content == "Hi from 2"

    assert len(list_conversations(db_path=db)) == 2
    assert delete_conversation(sid1, db_path=db) is True
    assert get_conversation(sid1, db_path=db) is None
    assert get_conversation(sid2, db_path=db) is not None


def test_conversation_api_endpoints(tmp_path, monkeypatch):
    db = tmp_path / "app.db"
    monkeypatch.setattr("app.services.session_service.APP_DB_PATH", db)
    monkeypatch.setattr("app.services.audit_service.AUDIT_LOG_PATH", tmp_path / "audit.jsonl")
    monkeypatch.setattr("app.main.is_rate_limited", lambda ip: False)
    monkeypatch.setattr(
        "app.main.analyze_message",
        lambda msg: IngestionResult(
            intent="greeting",
            risk_profile="low",
            priority="low",
            requires_action=False,
            summary="User greeted.",
        ),
    )
    monkeypatch.setattr(
        "app.main.generate_response",
        lambda intent_result, action_result=None, kb_context=None: "Hi there!",
    )

    resp = client.post("/api/analyze", json={"message": "Hello"})
    assert resp.status_code == 200
    sid = resp.json()["session_id"]
    assert sid.startswith("sess_")

    list_resp = client.get("/api/conversations")
    assert list_resp.status_code == 200
    assert any(c["session_id"] == sid for c in list_resp.json())

    get_resp = client.get(f"/api/conversations/{sid}")
    assert get_resp.status_code == 200
    assert len(get_resp.json()["messages"]) == 2

    del_resp = client.delete(f"/api/conversations/{sid}")
    assert del_resp.status_code == 200
    assert client.get(f"/api/conversations/{sid}").status_code == 404
