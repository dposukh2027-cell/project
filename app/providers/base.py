from abc import ABC, abstractmethod
from app.contracts import AnswerSchema


class ProviderError(Exception):
    def __init__(self, code: str, message: str, retryable: bool = False, retry_after: int | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.retryable = retryable
        self.retry_after = retry_after


class Provider(ABC):
    @abstractmethod
    async def generate(self, system_prompt: str, user_prompt: str, timeout: float) -> AnswerSchema:
        raise NotImplementedError
