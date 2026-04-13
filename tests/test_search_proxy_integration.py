from __future__ import annotations

from typing import Any

from google_proxy.config import ProxyConfig
from google_proxy.models import AIOverview, AIOverviewSource, SearchRequest, SearchResult
from google_proxy.search_proxy import SearchProxy


class FakePage:
    def __init__(self) -> None:
        self.url = "https://www.google.com"

    def add_init_script(self, script: str) -> None:
        return None

    def goto(self, url: str, wait_until: str, timeout: int) -> None:
        self.url = url

    def wait_for_load_state(self, state: str, timeout: int) -> None:
        return None

    def wait_for_selector(self, selector: str, timeout: int) -> None:
        return None


class FakeBrowserManager:
    def __init__(self, *_args: Any, **_kwargs: Any) -> None:
        self.page = FakePage()

    def __enter__(self) -> "FakeBrowserManager":
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None

    def new_page(self) -> FakePage:
        return self.page


class FakeTyping:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, bool]] = []

    def type_text(self, page: Any, selector: str, text: str, *, press_enter: bool = False) -> None:
        _ = page
        self.calls.append((selector, text, press_enter))


class FakeScraper:
    def __init__(self) -> None:
        self.extract_calls = 0
        self.click_more_calls = 0

    def detect_captcha(self, page: Any) -> bool:
        _ = page
        return False

    def extract_estimated_total(self, page: Any) -> str:
        _ = page
        return "About 2 results"

    def extract_ai_overview(self, page: Any) -> AIOverview:
        _ = page
        return AIOverview(
            summary="Overview summary",
            sources=[AIOverviewSource(title="A", url="https://a.example")],
        )

    def extract_results(self, page: Any, *, start_position: int, max_results: int, seen_urls: set[str]) -> list[SearchResult]:
        _ = (page, max_results, seen_urls)
        self.extract_calls += 1
        if self.extract_calls == 1:
            return [SearchResult(position=start_position, title="R1", url="https://one.example", snippet="S1")]
        if self.extract_calls == 2:
            return [SearchResult(position=start_position, title="R2", url="https://two.example", snippet="S2")]
        return []

    def scroll_for_more_results(self, page: Any) -> bool:
        _ = page
        return False

    def click_more_results(self, page: Any) -> bool:
        _ = page
        self.click_more_calls += 1
        return self.click_more_calls == 1

    def click_next_page(self, page: Any, *, timeout_ms: int) -> bool:
        _ = (page, timeout_ms)
        return False


def test_search_proxy_paginates_with_mocked_browser(monkeypatch) -> None:
    monkeypatch.setattr("google_proxy.search_proxy.BrowserManager", FakeBrowserManager)
    monkeypatch.setattr("google_proxy.search_proxy.dismiss_cookie_dialog", lambda *_args, **_kwargs: True)
    monkeypatch.setattr("google_proxy.search_proxy.random.uniform", lambda a, b: a)
    monkeypatch.setattr("google_proxy.search_proxy.time.sleep", lambda _seconds: None)

    proxy = SearchProxy(config=ProxyConfig(max_results=10))
    proxy.scraper = FakeScraper()
    proxy.typing = FakeTyping()

    response = proxy.search(
        SearchRequest(
            query="test query",
            num_results=2,
            locale="en-US",
            country="US",
            headless=True,
            timeout_seconds=30,
        )
    )

    assert response.success is True
    assert response.total_results == 2
    assert [r.url for r in response.results] == ["https://one.example", "https://two.example"]
    assert response.metadata["pages_scraped"] == 1
    assert response.ai_overview is not None
    assert response.ai_overview.summary == "Overview summary"
    assert proxy.scraper.click_more_calls == 1
