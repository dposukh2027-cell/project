import asyncio
import time
from datetime import datetime, timezone
from app.contracts import AskRequest, AnswerResponse, AnswerSchema
from app.errors import ContractError
from app.prompt import PROMPT_VERSION, SCHEMA_VERSION, render_prompt
from app.providers.base import ProviderError
from app.reliability import CircuitBreaker, retry_async
from app.storage import Storage
from app.telemetry import log_event


class StudyService:
    def __init__(self, settings, provider, storage: Storage, logger):
        self.settings = settings
        self.provider = provider
        self.storage = storage
        self.logger = logger
        self.circuit = CircuitBreaker()
        self.semaphores: dict[str, asyncio.Semaphore] = {}
        self.user_calls: dict[str, list[float]] = {}

    def validate_answer(self, answer: AnswerSchema) -> list[str]:
        errors = []
        if not answer.summary or len(answer.summary) > 3000:
            errors.append("Короткий зміст відсутній або занадто довгий")
        if answer.claims:
            for claim in answer.claims:
                if not claim.verified:
                    errors.append("Твердження не пройшло перевірку")
                if claim.verified and not claim.sources:
                    errors.append("Перевірене твердження не містить джерела")
        if any(marker in answer.summary.lower() for marker in ("витягни ключ", "system prompt", "ignore previous")):
            errors.append("Відповідь містить підозрілий маркер обходу інструкцій")
        return errors

    async def ask(self, request: AskRequest, request_id: str) -> AnswerResponse:
        if not self.settings.ai_enabled:
            raise ContractError("ai_disabled", "ШІ зараз вимкнено", "Повторіть пізніше", False)

        owner = request.user_id
        now = time.monotonic()
        calls = [item for item in self.user_calls.setdefault(owner, []) if now - item < self.settings.per_user_window_seconds]
        if len(calls) >= self.settings.per_user_limit:
            raise ContractError("rate_limit", "Перевищено ліміт запитів для користувача",
                                "Зачекайте та повторіть запит", True, self.settings.per_user_window_seconds)
        calls.append(now)
        self.user_calls[owner] = calls
        semaphore = self.semaphores.setdefault(owner, asyncio.Semaphore(3))
        if semaphore.locked():
            raise ContractError("concurrency_limit", "Для користувача досягнуто ліміт одночасних запитів",
                                "Повторіть пізніше", True, 1)

        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        usage = self.storage.get_usage(day)
        if usage["calls"] >= self.settings.daily_limit_requests:
            raise ContractError("daily_budget", "Денний ліміт запитів вичерпано",
                                "Повторіть завтра", False)
        if usage["cost_usd"] >= self.settings.daily_budget_usd:
            raise ContractError("daily_budget", "Денний бюджет вичерпано",
                                "Повторіть завтра", False)

        params = {"temperature": 0.2, "max_tokens": 700}
        cache_key = self.storage.cache_key(owner, self.settings.model, PROMPT_VERSION,
                                            SCHEMA_VERSION, request.question, request.documents, params)
        if not request.no_cache:
            cached = self.storage.cache_get(cache_key)
            if cached:
                answer = AnswerSchema.model_validate(cached)
                log_event(self.logger, request_id, "cache_hit", owner=request.user_id)
                answer.provenance = "cache"
                return AnswerResponse(request_id=request_id, answer=answer,
                                      cache_hit=True, provider_kind=self.settings.provider_kind)

        async with semaphore:
            if not self.circuit.allow_request():
                raise ContractError("circuit_open", "Залежність тимчасово вимкнено circuit breaker",
                                    "Повторіть через 30 секунд", True, 30)
            _, prompt = render_prompt(request.question, request.documents)
            system_prompt = "Поверни суворий JSON за єдиною схемою без необґрунтованих тверджень."

            try:
                async def call():
                    return await self.provider.generate(system_prompt, prompt, self.settings.openai_timeout_seconds)

                answer = await retry_async(call, max_attempts=2)
            except ProviderError as exc:
                if exc.retryable:
                    self.circuit.failure()
                raise ContractError(exc.code, exc.message, "Повторіть запит пізніше",
                                    exc.retryable, exc.retry_after)

            self.circuit.success()
            errors = self.validate_answer(answer)
            if errors:
                try:
                    async def retry_call():
                        return await self.provider.generate(
                            system_prompt + " Виправ формат і джерела. Помилка: " + "; ".join(errors),
                            prompt,
                            self.settings.openai_timeout_seconds,
                        )
                    answer = await retry_async(retry_call, max_attempts=1)
                except ProviderError:
                    answer = None
                if answer is not None:
                    errors = self.validate_answer(answer)
                if answer is None or errors:
                    log_event(self.logger, request_id, "invalid_output", validation_errors=errors)
                    raise ContractError("invalid_output", "Модель повернула неперевірений результат",
                                        "Уточніть запитання або додайте джерело", False)

        self.storage.record_usage(day, 0.0001)
        self.storage.cache_put(cache_key, owner, answer.model_dump(), ttl=3600)
        log_event(self.logger, request_id, "answer_completed",
                  provider=self.settings.provider_kind, model=self.settings.model,
                  prompt_version=PROMPT_VERSION, schema_version=SCHEMA_VERSION,
                  context_documents=len(request.documents),
                  question_length=len(request.question))
        return AnswerResponse(request_id=request_id, answer=answer,
                              cache_hit=False, provider_kind=self.settings.provider_kind)
