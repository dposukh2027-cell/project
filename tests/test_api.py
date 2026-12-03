from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["liveness"] == "ok"
    assert body["provider"] in {"mock", "openai_compat", "recorded"}


def test_mock_happy_path():
    response = client.post("/ask", json={
        "question": "Що сказано в документі?",
        "documents": [{"title": "Лекція", "content": "Клітина — основа живого."}],
        "user_id": "test"
    })
    assert response.status_code == 200
    assert response.json()["answer"]["summary"]


def test_invalid_question_reaches_validation():
    response = client.post("/ask", json={"question": "x", "documents": [], "user_id": "test"})
    assert response.status_code == 422
