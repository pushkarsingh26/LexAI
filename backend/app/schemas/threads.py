from pydantic import BaseModel, ConfigDict, Field

from app.schemas.knowledge import SectionSummary
from app.schemas.research import ResearchResponse


class ThreadName(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=100)


class ThreadRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str


class HistoryEntry(ResearchResponse):
    question: str


class ThreadDetail(ThreadRead):
    history: list[HistoryEntry]
    pins: list[SectionSummary]
