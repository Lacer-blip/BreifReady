from typing import Literal
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    """Request payload for POST /analyze."""

    text: str


class AnalysisItem(BaseModel):
    """A single confirmed, unclear, or missing finding."""

    label: Literal["confirmed", "unclear", "missing"]
    category: str
    quote: str | None = None
    start: int | None = None
    end: int | None = None
    reason: str


class ClarifyingQuestion(BaseModel):
    """A prioritised question to ask the client."""

    priority: Literal["high", "medium", "low"]
    question: str
    related_category: str


class BriefSection(BaseModel):
    """One section inside the draft project brief."""

    title: str
    content: str
    status: Literal["confirmed", "to_be_confirmed"]


class DraftBrief(BaseModel):
    """Structured draft brief built from confirmed facts."""

    sections: list[BriefSection] = Field(default_factory=list)


class AnalyzeResponse(BaseModel):
    """Response payload returned by POST /analyze."""

    mode: Literal["ai", "basic"]
    notice: str | None = None
    items: list[AnalysisItem] = Field(default_factory=list)
    questions: list[ClarifyingQuestion] = Field(default_factory=list)
    brief: DraftBrief