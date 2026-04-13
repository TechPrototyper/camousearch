from __future__ import annotations

from urllib.parse import parse_qs, urlparse

from google_proxy.config import ProxyConfig


def test_build_search_url_includes_filters() -> None:
    config = ProxyConfig(max_results=100)
    url = config.build_search_url(
        query="open source",
        num_results=20,
        start=10,
        locale="en-US",
        country="US",
        safe_search=True,
        time_range="past_week",
    )

    parsed = parse_qs(urlparse(url).query)
    assert parsed["q"] == ["open source"]
    assert parsed["num"] == ["20"]
    assert parsed["start"] == ["10"]
    assert parsed["hl"] == ["en"]
    assert parsed["gl"] == ["us"]
    assert parsed["safe"] == ["active"]
    assert parsed["tbs"] == ["qdr:w"]


def test_build_search_url_clamps_result_count() -> None:
    config = ProxyConfig(max_results=5)
    url = config.build_search_url(query="x", num_results=999)
    parsed = parse_qs(urlparse(url).query)
    assert parsed["num"] == ["5"]
