import json
from pathlib import Path

import pytest

from app.schemas.ingestion import IngestionResult
from app.services.agent_loop import run_agent_loop

_DATASET_PATH = Path(__file__).resolve().parents[1] / "evals" / "dataset.json"
_CASES = json.loads(_DATASET_PATH.read_text(encoding="utf-8"))


@pytest.mark.parametrize("case", _CASES, ids=[c["name"] for c in _CASES])
def test_golden_eval_case(case, tmp_path, monkeypatch):
    monkeypatch.setattr(
        "app.services.ticket_service.TICKETS_LOG_PATH",
        tmp_path / "tickets.jsonl",
    )
    intent_result = IngestionResult(
        intent=case["intent"],
        risk_profile=case["risk_profile"],
        priority=case["priority"],
        requires_action=case["requires_action"],
        summary=case["summary"],
    )
    action_result, kb_context = run_agent_loop(intent_result)
    assert action_result.tool_name == case["expected_tool"]
    assert action_result.status == case["expected_status"]
    if case["expect_rag"]:
        assert len(kb_context) >= 1
