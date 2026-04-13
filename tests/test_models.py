from __future__ import annotations

import pytest
from pydantic import ValidationError

from google_proxy.models import SearchRequest, SearchResponse


def test_search_request_trims_and_sanitizes_query() -> None:
    req = SearchRequest(query=" \n  hello world\t ")
    assert req.query == "hello world"


def test_search_request_rejects_empty_query() -> None:
    with pytest.raises(ValidationError):
        SearchRequest(query="   \n \t ")


def test_error_response_factory_populates_error_fields() -> None:
    resp = SearchResponse.error_response(
        query="x",
        code="UNKNOWN_ERROR",
        message="boom",
        details={"where": "test"},
        retry_after_seconds=10,
    )
    assert resp.success is False
    assert resp.error is not None
    assert resp.error.code == "UNKNOWN_ERROR"
    assert resp.error.details == {"where": "test"}
    assert resp.error.retry_after_seconds == 10
