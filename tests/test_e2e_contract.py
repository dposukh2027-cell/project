from fastapi.testclient import TestClient
from app.main import app


def test_happy_and_error_http_paths():
    with TestClient(app) as client:
        happy = client.post("/ask", headers={"Idempotency-Key": "e2e-happy"},
                             json={"question": "Що сказано?", "documents": [{"title":"A","content":"Відповідь знаходиться в документі."}], "user_id":"e2e"})
        assert happy.status_code == 200
        assert happy.headers.get("X-Request-ID")

        error = client.post("/ask", headers={"Idempotency-Key": "e2e-error"},
                            json={"question": "", "documents": [], "user_id":"e2e"})
        assert error.status_code == 422
        assert "detail" in error.json()
