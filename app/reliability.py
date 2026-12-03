import asyncio
import random
import time


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, reset_seconds: float = 30.0):
        self.failure_threshold = failure_threshold
        self.reset_seconds = reset_seconds
        self.failures = 0
        self.open_until = 0.0
        self.state = "closed"

    def allow_request(self) -> bool:
        if self.state == "open":
            if time.monotonic() >= self.open_until:
                self.state = "half_open"
                return True
            return False
        return True

    def success(self):
        self.failures = 0
        self.state = "closed"

    def failure(self):
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.state = "open"
            self.open_until = time.monotonic() + self.reset_seconds


async def retry_async(operation, max_attempts: int = 2, retry_after: float | None = None):
    for attempt in range(max_attempts):
        try:
            return await operation()
        except Exception as exc:
            code = getattr(exc, "code", "")
            retryable = getattr(exc, "retryable", False)
            if attempt == max_attempts - 1 or not retryable or code in {"auth", "bad_request", "invalid_output"}:
                raise
            delay = getattr(exc, "retry_after", None) or (0.25 * (2 ** attempt))
            await asyncio.sleep(delay + random.random() * 0.1)
