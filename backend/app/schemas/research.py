from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=1200)
    thread_id: int | None = Field(default=None, gt=0, le=2**63 - 1)


class ModelCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provision_id: str
    excerpt: str = Field(min_length=20, max_length=1600)


class ModelAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["answered", "unsupported"]
    answer: str = Field(max_length=3000)
    citations: list[ModelCitation] = Field(max_length=8)


class ProvisionReference(BaseModel):
    provision_id: str
    document_title: str
    document_version: str
    provision_type: str
    provision_number: str
    heading: str
    page_start: int | None
    page_end: int | None
    source_url: str
    source_sha256: str
    legal_status: str
    provision_status: str | None


class VerifiedCitation(ProvisionReference):
    excerpt: str


class ResearchResponse(BaseModel):
    status: Literal["answered", "unsupported"]
    answer: str
    citations: list[VerifiedCitation]
    suggestions: list[ProvisionReference]
    answer_id: int
    thread_id: int
    latency_ms: int
    provider: str | None = None
    model: str | None = None
