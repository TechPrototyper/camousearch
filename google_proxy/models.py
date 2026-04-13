from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


TimeRange = Literal["any", "past_hour", "past_day", "past_week", "past_month", "past_year"]


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=2048)
    num_results: int = Field(default=10, ge=1, le=100)
    locale: str = Field(default="en-US", pattern=r"^[a-z]{2}(-[A-Z]{2})?$")
    country: str = Field(default="US", pattern=r"^[A-Z]{2}$")
    safe_search: bool = False
    time_range: TimeRange = "any"
    headless: bool = True
    timeout_seconds: int = Field(default=30, ge=10, le=120)
    proxy_server: Optional[str] = None  # e.g. 'http://user:pass@host:port'

    @field_validator("query")
    @classmethod
    def validate_query(cls, value: str) -> str:
        cleaned = "".join(ch for ch in value if ord(ch) >= 32 or ch in ("\t", "\n", "\r")).strip()
        if not cleaned:
            raise ValueError("Query cannot be empty")
        if len(cleaned) > 2048:
            raise ValueError("Query exceeds maximum length")
        return cleaned


class SearchResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    position: int = Field(ge=1)
    title: str
    url: str
    snippet: str = ""


class AIOverviewSource(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str
    url: str


class AIOverview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = ""
    sources: List[AIOverviewSource] = Field(default_factory=list)


class SearchError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str
    message: str
    details: Optional[Dict[str, Any]] = None
    retry_after_seconds: Optional[int] = None


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    success: bool
    query: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    total_results: int = 0
    estimated_total: Optional[str] = None
    ai_overview: Optional[AIOverview] = None
    results: List[SearchResult] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[SearchError] = None

    @classmethod
    def error_response(
        cls,
        query: str,
        code: str,
        message: str,
        *,
        details: Optional[Dict[str, Any]] = None,
        retry_after_seconds: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> "SearchResponse":
        return cls(
            success=False,
            query=query,
            total_results=0,
            results=[],
            error=SearchError(
                code=code,
                message=message,
                details=details,
                retry_after_seconds=retry_after_seconds,
            ),
            metadata=metadata or {},
        )
