from fastapi.testclient import TestClient

from app.main import app
from app.schemas.ingestion import IngestionResult

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_analyze_invalid_payload_returns_422():
    resp = client.post("/api/analyze", json={"message": "   "})
    assert resp.status_code == 422

    resp_extra = client.post("/api/analyze", json={"message": "hi", "session_id": "123"})
    assert resp_extra.status_code == 422


def test_analyze_success_with_mocked_llm(monkeypatch, tmp_path):
    audit_file = tmp_path / "audit.jsonl"
    monkeypatch.setattr("app.services.audit_service.AUDIT_LOG_PATH", audit_file)
    monkeypatch.setattr(
        "app.main.analyze_message",
        lambda msg: IngestionResult(
            intent="current_time",
            risk_profile="low",
            priority="low",
            requires_action=True,
            summary="User asked for the current time.",
        ),
    )
    monkeypatch.setattr(
        "app.main.generate_response",
        lambda intent_result, action_result=None, kb_context=None: f"Current UTC time is {action_result.data['utc_iso']}.",
    )

    resp = client.post("/api/analyze", json={"message": "What time is it?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["intent"] == "current_time"
    assert body["action_result"]["tool_name"] == "get_current_utc_time"
    assert body["action_result"]["status"] == "executed"
    assert "Current UTC time is" in body["response_markdown"]


def test_analyze_llm_failure_returns_502(monkeypatch):
    def _fail(msg):
        raise RuntimeError("Simulated provider failure")

    monkeypatch.setattr("app.main.analyze_message", _fail)
    resp = client.post("/api/analyze", json={"message": "Hello"})
    assert resp.status_code == 502


def test_history_endpoint():
    resp = client.get("/api/history?limit=5")
    assert resp.status_code == 200
    assert "items" in resp.json()
    assert isinstance(resp.json()["items"], list)


def test_tickets_endpoint():
    resp = client.get("/api/tickets?limit=5")
    assert resp.status_code == 200
    assert "items" in resp.json()
    assert isinstance(resp.json()["items"], list)


def test_rate_limit_returns_429(monkeypatch):
    monkeypatch.setattr("app.main.is_rate_limited", lambda ip: True)
    resp = client.post("/api/analyze", json={"message": "Hello"})
    assert resp.status_code == 429


def test_analyze_stream_sse(monkeypatch, tmp_path):
    audit_file = tmp_path / "audit.jsonl"
    monkeypatch.setattr("app.services.audit_service.AUDIT_LOG_PATH", audit_file)
    monkeypatch.setattr("app.main.is_rate_limited", lambda ip: False)
    monkeypatch.setattr(
        "app.main.analyze_message",
        lambda msg: IngestionResult(
            intent="greeting",
            risk_profile="low",
            priority="low",
            requires_action=False,
            summary="User greeted the assistant.",
        ),
    )
    monkeypatch.setattr(
        "app.main.generate_response",
        lambda intent_result, action_result=None, kb_context=None: "Hello!",
    )

    resp = client.post("/api/analyze/stream", json={"message": "Hi"})
    assert resp.status_code == 200
    assert "text/event-stream" in resp.headers["content-type"]
    assert '"stage": "classify"' in resp.text
    assert '"stage": "done"' in resp.text
