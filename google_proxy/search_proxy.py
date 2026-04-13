from __future__ import annotations

import random
import time
from time import perf_counter
from typing import Any, Dict, List, Optional

from .browser_manager import BrowserManager
from .cookie_handler import dismiss_cookie_dialog
from .config import ProxyConfig
from .models import SearchRequest, SearchResponse, SearchResult
from .serp_scraper import SERPScraper
from .typing_simulator import TypingSimulator


class SearchProxy:
    """Main orchestrator for Google search execution and result extraction."""

    def __init__(self, config: Optional[ProxyConfig] = None) -> None:
        self.config = config or ProxyConfig()
        self.scraper = SERPScraper()
        self.typing = TypingSimulator(self.config)

    def search(self, request: SearchRequest) -> SearchResponse:
        start_time = perf_counter()
        pages_scraped = 0
        query = request.query
        requested_results = min(request.num_results, self.config.max_results)
        proxy: Dict[str, str] | None = None
        if request.proxy_server:
            proxy = {"server": request.proxy_server}

        try:
            with BrowserManager(
                self.config,
                headless=request.headless,
                timeout_seconds=request.timeout_seconds,
                proxy=proxy,
                locale=request.locale,
            ) as manager:
                page = manager.new_page()
                timeout_ms = request.timeout_seconds * 1000
                page.add_init_script(
                    """
                    Object.defineProperty(navigator, 'webdriver', {
                        get: () => undefined,
                        configurable: true
                    });
                    """
                )

                page.goto(self.config.google_home_url, wait_until="domcontentloaded", timeout=timeout_ms)
                dismiss_cookie_dialog(page, timeout_ms=5000)
                self.typing.type_text(page, "textarea[name='q'], input[name='q']", query, press_enter=True)
                page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
                page.wait_for_selector("div.g, #search, body", timeout=timeout_ms)
                pages_scraped = 1

                time.sleep(random.uniform(0.4, 1.0))

                if self.scraper.detect_captcha(page):
                    return SearchResponse.error_response(
                        query=query,
                        code="CAPTCHA_DETECTED",
                        message="Google CAPTCHA detected. Please try again later.",
                        retry_after_seconds=1800,
                        metadata={
                            "execution_time_ms": int((perf_counter() - start_time) * 1000),
                            "pages_scraped": pages_scraped,
                        },
                    )

                estimated_total = self.scraper.extract_estimated_total(page)
                ai_overview = self.scraper.extract_ai_overview(page)
                all_results: List[SearchResult] = []
                seen_urls: set[str] = set()
                stagnant_iterations = 0

                while len(all_results) < requested_results:
                    previous_total = len(all_results)
                    page_results = self.scraper.extract_results(
                        page,
                        start_position=previous_total + 1,
                        max_results=requested_results - previous_total,
                        seen_urls=seen_urls,
                    )
                    all_results.extend(page_results)
                    if len(all_results) >= requested_results:
                        break

                    if len(all_results) > previous_total:
                        stagnant_iterations = 0
                    else:
                        stagnant_iterations += 1
                        if stagnant_iterations >= 2:
                            break

                    advanced = False
                    if self.scraper.scroll_for_more_results(page):
                        advanced = True
                    elif self.scraper.click_more_results(page):
                        advanced = True
                    elif self.scraper.click_next_page(page, timeout_ms=timeout_ms):
                        advanced = True
                        pages_scraped += 1

                    if not advanced:
                        break

                    time.sleep(random.uniform(self.config.min_page_delay_seconds, self.config.max_page_delay_seconds))
                    page.wait_for_selector("div.g, #search, body", timeout=timeout_ms)

                return SearchResponse(
                    success=True,
                    query=query,
                    total_results=len(all_results),
                    estimated_total=estimated_total,
                    ai_overview=ai_overview,
                    results=all_results,
                    metadata={
                        "execution_time_ms": int((perf_counter() - start_time) * 1000),
                        "pages_scraped": pages_scraped,
                    },
                )

        except Exception as exc:
            code = "TIMEOUT_ERROR" if "timeout" in str(exc).lower() else "UNKNOWN_ERROR"
            return SearchResponse.error_response(
                query=query,
                code=code,
                message=str(exc),
                metadata={
                    "execution_time_ms": int((perf_counter() - start_time) * 1000),
                    "pages_scraped": pages_scraped,
                },
            )

    def search_from_query(self, query: str, **kwargs: Any) -> SearchResponse:
        return self.search(SearchRequest(query=query, **kwargs))
