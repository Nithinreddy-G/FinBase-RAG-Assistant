from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.llm_service import ABSTENTION_MESSAGE
from app.services.retriever import RetrievedChunk


@pytest.fixture
def client():
    with patch("app.main.build_index", return_value=0):
        with TestClient(app) as c:
            yield c


def _fake_chunk():
    return RetrievedChunk(
        text="The applicable foreclosure charge is 3% of the outstanding principal.",
        metadata={"source": "sample_5.pdf", "page": 21, "section": "Foreclosure Charges", "category": "personal_loans"},
        distance=0.05,
    )


def test_home_endpoint(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["message"] == "FinBase API is running"


def test_chat_rejects_empty_question(client):
    resp = client.post("/api/chat", json={"question": "   ", "conversation_id": "t1"})
    assert resp.status_code == 422


def test_chat_returns_grounded_answer_with_sources(client):
    with patch("app.routes.chat.retrieve", return_value=[_fake_chunk()]):
        with patch("app.routes.chat.generate_answer", return_value="The foreclosure charge is 3%."):
            resp = client.post(
                "/api/chat",
                json={"question": "What is the foreclosure charge?", "conversation_id": "t2"},
            )
    assert resp.status_code == 200
    body = resp.json()
    assert body["grounded"] is True
    assert body["sources"][0]["document"] == "sample_5.pdf"
    assert body["conversation_id"] == "t2"


def test_chat_abstains_when_nothing_retrieved(client):
    with patch("app.routes.chat.retrieve", return_value=[]):
        with patch("app.routes.chat.generate_answer", return_value=ABSTENTION_MESSAGE):
            resp = client.post(
                "/api/chat",
                json={"question": "Does FinBase offer a 30-year home loan?", "conversation_id": "t3"},
            )
    assert resp.status_code == 200
    body = resp.json()
    assert body["grounded"] is False
    assert body["sources"] == []


def test_chat_reset_clears_history(client):
    resp = client.post("/api/chat/reset", json={"conversation_id": "t4"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_chat_handles_retrieval_failure_gracefully(client):
    with patch("app.routes.chat.retrieve", side_effect=RuntimeError("vector db down")):
        resp = client.post(
            "/api/chat", json={"question": "What is the FD rate?", "conversation_id": "t5"}
        )
    assert resp.status_code == 503
