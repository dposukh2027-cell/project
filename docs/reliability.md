# Надійність

Залежності: браузер, FastAPI, SQLite, провайдер ШІ і семантичний компонент.

- База недоступна: readiness `not_ready`.
- Timeout, мережа, 5xx або обрив: обмежений retry і circuit breaker.
- 429: враховується Retry-After.
- Auth, bad_request і invalid_output: без повторів.
- ШІ вимкнено: AI_ENABLED=false або mock-режим.

Таймаути застосовуються до спроби провайдера, потоку й загального дедлайну. Обмежений retry використовує експоненційну паузу й jitter.
