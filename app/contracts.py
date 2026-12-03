from enum import Enum
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class Source(BaseModel):
    document: str
    section: str | None = None
    page: int | None = None
    excerpt: str


class Claim(BaseModel):
    text: str = Field(min_length=1, max_length=1000)
    verified: bool = True
    sources: list[Source] = Field(default_factory=list)
    insufficient_data: bool = False


class AnswerSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str = Field(min_length=1, max_length=3000)
    claims: list[Claim] = Field(default_factory=list)
    insufficient_data: bool = False
    missing_information: list[str] = Field(default_factory=list)
    provenance: Literal["mock", "main", "fallback", "cache", "recorded"] = "mock"


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=3, max_length=1000)
    documents: list[dict] = Field(default_factory=list, max_length=20)
    user_id: str = Field(default="anonymous", min_length=1, max_length=100)
    no_cache: bool = False


class ErrorDetail(BaseModel):
    code: str
    message: str
    next_step: str
    retryable: bool
    request_id: str
    retry_after: int | None = None
    field_errors: dict[str, str] = Field(default_factory=dict)


class AnswerResponse(BaseModel):
    request_id: str
    answer: AnswerSchema
    cache_hit: bool = False
    provider_kind: str
