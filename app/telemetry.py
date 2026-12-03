import json
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from datetime import datetime, timezone

SECRET_MARKERS = ("key", "secret", "token", "password", "authorization")
REDACTED = "[REDACTED]"


def redact(value):
    if isinstance(value, dict):
        return {
            key: (REDACTED if any(marker in key.lower() for marker in SECRET_MARKERS) else redact(item))
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, str):
        return value
    return value


class JsonlFormatter(logging.Formatter):
    def format(self, record):
        payload = getattr(record, "payload", {})
        payload = redact(payload)
        payload.update({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "event": record.getMessage(),
        })
        return json.dumps(payload, ensure_ascii=False)


def configure_logging():
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    logger = logging.getLogger("study_helper")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    handler = RotatingFileHandler(log_dir / "app.jsonl", maxBytes=2_000_000,
                                  backupCount=3, encoding="utf-8")
    handler.setFormatter(JsonlFormatter())
    logger.addHandler(handler)
    return logger


def log_event(logger, request_id: str, event: str, **fields):
    logger.info(event, extra={"payload": {"request_id": request_id, **fields}})
