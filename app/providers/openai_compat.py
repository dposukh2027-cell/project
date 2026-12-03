import asyncio
import json
import httpx
from app.providers.base import Provider, ProviderError
from app.contracts import AnswerSchema


class OpenAICompatProvider(Provider):
    def __init__(self, api_base: str, api_key: str, model: str):
        self.api_base = api_base.rstrip("/")
        self.api_key = api_key
        self.model = model

    async def generate(self, system_prompt: str, user_prompt: str, timeout: float) -> AnswerSchema:
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
            "max_tokens": 700,
            "response_format": {"type": "json_object"},
        }
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(f"{self.api_base}/chat/completions", headers=headers, json=payload)
        except httpx.TimeoutException:
            raise ProviderError("timeout", "Перевищено час очікування провайдера", True)
        except httpx.RequestError as exc:
            raise ProviderError("unavailable", "Мережа провайдера недоступна", True)

        if response.status_code == 429:
            raise ProviderError("rate_limit", "429 від провайдера", True,
                                int(response.headers.get("Retry-After", "1")))
        if response.status_code in {401, 403}:
            raise ProviderError("auth", "Помилка авторизації провайдера", False)
        if response.status_code >= 500:
            raise ProviderError("unavailable", "Провайдер тимчасово недоступний", True)
        if response.status_code >= 400:
            raise ProviderError("bad_request", "Провайдер відхилив запит", False)

        try:
            content = response.json()["choices"][0]["message"]["content"]
            data = json.loads(content)
            data.setdefault("provenance", "main")
            return AnswerSchema.model_validate(data)
        except (KeyError, json.JSONDecodeError, ValueError):
            raise ProviderError("invalid_json", "Провайдер повернув некоректний JSON", False)
