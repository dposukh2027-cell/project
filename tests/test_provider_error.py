import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.service import StudyService


def test_422_contract_for_bad_payload():
    with TestClient(app) as client:
        response = client.post("/ask", json={"question": "", "documents": []})
    assert response.status_code == 422
