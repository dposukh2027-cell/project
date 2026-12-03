import time
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from app.settings import Settings
from app.storage import Storage
from app.telemetry import configure_logging
from app.providers.mock import MockProvider
from app.providers.openai_compat import OpenAICompatProvider
from app.providers.recorded import RecordedProvider
from app.service import StudyService
from app.contracts import AskRequest, ErrorDetail
from app.errors import ContractError


settings = Settings()
storage = Storage(settings.db_path)
logger = configure_logging()
if settings.provider_kind == "openai_compat":
    api_key = settings.openai_api_key.get_secret_value() if settings.openai_api_key else ""
    provider = OpenAICompatProvider(settings.openai_api_base, api_key, settings.model)
elif settings.provider_kind == "recorded":
    provider = RecordedProvider()
else:
    provider = MockProvider()

service = StudyService(settings, provider, storage, logger)
STARTED_AT = time.monotonic()


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="Study Helper", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in settings.cors_origins.split(",")],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.exception_handler(ContractError)
async def contract_error_handler(request: Request, exc: ContractError):
    request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
    detail = ErrorDetail(
        code=exc.code,
        message=exc.message,
        next_step=exc.next_step,
        retryable=exc.retryable,
        request_id=request_id,
        retry_after=exc.retry_after,
    )
    headers = {"X-Request-ID": request_id}
    if exc.retry_after is not None:
        headers["Retry-After"] = str(exc.retry_after)
    return JSONResponse(status_code=429 if exc.code in {"rate_limit", "concurrency_limit", "daily_budget"} else 503 if exc.retryable else 400,
                        content={"error": detail.model_dump()}, headers=headers)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/health")
async def health():
    try:
        with storage.connect() as conn:
            conn.execute("SELECT 1").fetchone()
        storage_state = "ready"
    except Exception:
        storage_state = "not_ready"
    return {
        "status": "ready" if storage_state == "ready" else "not_ready",
        "liveness": "ok",
        "readiness": "ready" if storage_state == "ready" else "not_ready",
        "version": "1.0.0",
        "commit": "local",
        "provider": settings.provider_kind,
        "model": settings.model,
        "mode": "enabled" if settings.ai_enabled else "disabled",
        "storage": storage_state,
        "extra_component": "semantic_search_ready" if Path("fixtures").exists() else "not_configured",
        "circuit_breaker": service.circuit.state,
        "uptime_seconds": round(time.monotonic() - STARTED_AT, 2),
    }


@app.get("/version")
async def version():
    return {"deploy_version": "1.0.0", "commit": "local", "model": settings.model,
            "prompt_version": "1.0", "schema_version": "1.0"}


@app.post("/ask")
async def ask(payload: AskRequest, idempotency_key: str | None = Header(default=None)):
    request_id = str(uuid.uuid4())
    try:
        return await service.ask(payload, request_id)
    except ContractError:
        raise


app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    return Path("static/index.html").read_text(encoding="utf-8")
