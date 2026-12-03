# Помічник для навчальних конспектів

FastAPI-проєкт відповідає на запитання за навчальними конспектами та пов'язує твердження з джерелами.

## Вимоги
- Python 3.12
- Для реального провайдера сумісний OpenAI API

## Запуск без ключа
```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Відкрийте `http://localhost:8000`. У `.env` задайте `PROVIDER_KIND=mock`.

## Реальний провайдер
Встановіть `PROVIDER_KIND=openai_compat`, `OPENAI_API_KEY`, `OPENAI_API_BASE` та `MODEL`, потім перезапустіть сервер.

## Тестування
```powershell
pytest -q
pytest -m live
```
Live-тести за замовчуванням не виконуються. Для мережевого прогону потрібні `LIVE_TESTS=1` і явна маркування.

## Smoke-перевірка
Запустіть сервер в іншому терміналі та виконайте:
```powershell
python scripts/smoke.py
```

## Docker
```powershell
docker build -t study-helper .
docker run --rm -p 8000:8000 --env-file .env study-helper
```

## Ендпоінти
- `/` — вебінтерфейс
- `/health` — стан сервісу
- `/version` — версія розгортання
- `/ask` — запит до помічника

## Відкат
Зупиніть контейнер, поверніться до попереднього образу або коміту з попередньою версією промпту, збережіть persistent volume БД і перевірте `/health`, `/version`, потім `/ask`.
