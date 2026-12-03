# Контракт API

## GET /health
Повертає liveness/readiness, provider, model, storage, circuit_breaker і uptime.

## GET /version
Повертає версію розгортання, коміт, модель і версії промпту й схеми.

## POST /ask
Клієнт передає заголовок `Idempotency-Key`.

Приклад запиту:
```json
{"question":"Що сказано в конспекті?","documents":[{"title":"Лекція","content":"Текст"}],"user_id":"demo","no_cache":false}
```

Успіх повертає `AnswerResponse`. Помилка повертає код, повідомлення, наступний крок, retryable, request_id і retry_after.
