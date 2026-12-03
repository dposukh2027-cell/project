import asyncio
from app.settings import Settings
from app.storage import Storage
from app.telemetry import configure_logging
from app.providers.mock import MockProvider
from app.service import StudyService
from app.contracts import AskRequest


def test_service_without_http(tmp_path):
    settings = Settings(db_path=str(tmp_path/"test.db"))
    service = StudyService(settings, MockProvider(), Storage(settings.db_path), configure_logging())
    result = asyncio.run(service.ask(
        AskRequest(question="Сформулюй відповідь", documents=[{"title": "A", "content": "Текст"}],
                   user_id="test"),
        "req-test",
    ))
    assert result.answer.summary
