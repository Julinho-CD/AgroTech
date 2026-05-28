import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SITE"))

import main


def test_health_endpoint():
    client = main.app.test_client()

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json["status"] == "ok"


def test_ask_endpoint_validates_question():
    client = main.app.test_client()

    response = client.post("/ask", json={})

    assert response.status_code == 400


def test_ask_endpoint_returns_structured_payload(monkeypatch):
    client = main.app.test_client()

    monkeypatch.setattr(
        main,
        "ask",
        lambda question, payload, user_key: {
            "answer": "Resposta teste",
            "sources": [],
            "metrics": {"retrieved_contexts": 0},
            "filters": {},
        },
    )

    response = client.post("/ask", json={"question": "teste"})

    assert response.status_code == 200
    assert response.json["answer"] == "Resposta teste"


def test_history_endpoint_lists_interactions(monkeypatch):
    client = main.app.test_client()

    monkeypatch.setattr(
        main,
        "list_interactions",
        lambda: [
            {
                "answer_id": 10,
                "created_at": "2026-05-19T10:00:00",
                "question": "Qual foi a receita?",
                "answer": "Resposta",
                "sources": [],
                "metrics": {"retrieved_contexts": 1},
                "filters": {"question_category": "factual_numeric"},
            }
        ],
    )

    response = client.get("/api/history")

    assert response.status_code == 200
    assert response.json["interactions"][0]["answer_id"] == 10


def test_history_detail_endpoint_returns_one_interaction(monkeypatch):
    client = main.app.test_client()

    monkeypatch.setattr(
        main,
        "list_interactions",
        lambda: [
            {
                "answer_id": 11,
                "created_at": "2026-05-19T10:00:00",
                "question": "Pergunta",
                "answer": "Resposta",
                "sources": [],
                "metrics": {},
                "filters": {},
            }
        ],
    )

    response = client.get("/api/history/11")

    assert response.status_code == 200
    assert response.json["question"] == "Pergunta"
