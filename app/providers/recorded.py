import json
from pathlib import Path
from app.providers.base import Provider, ProviderError
from app.contracts import AnswerSchema


class RecordedProvider(Provider):
    def __init__(self, mode: str = "replay", recording_path: str = "eval/recordings.jsonl"):
        self.mode = mode
        self.path = Path(recording_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    async def generate(self, system_prompt: str, user_prompt: str, timeout: float) -> AnswerSchema:
        if not self.path.exists():
            raise ProviderError("unavailable", "Записи recorded-провайдера відсутні", False)
        rows = [json.loads(line) for line in self.path.read_text(encoding="utf-8").splitlines() if line.strip()]
        fingerprint = str(hash(user_prompt))
        for row in rows:
            if row.get("question_hash") == fingerprint:
                return AnswerSchema.model_validate(row["response"])
        raise ProviderError("unavailable", "Немає запису для цього кейсу", False)
