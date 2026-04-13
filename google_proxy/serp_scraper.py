from __future__ import annotations

from typing import Any, List, Optional

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from .config import (
    AI_OVERVIEW_CONTAINER_SELECTORS,
    AI_OVERVIEW_SOURCE_SELECTORS,
    AI_OVERVIEW_SUMMARY_SELECTORS,
    CAPTCHA_INDICATORS,
    MORE_RESULTS_SELECTORS,
    NEXT_PAGE_SELECTORS,
    RESULT_COUNT_SELECTORS,
    RESULT_LINK_SELECTOR,
    RESULT_SELECTORS,
    SNIPPET_SELECTORS,
    TITLE_SELECTORS,
    URL_SELECTORS,
)
from .models import AIOverview, AIOverviewSource, SearchResult


class SERPScraper:
    """Extract organic search results from a Google SERP page."""

    def detect_captcha(self, page: Any) -> bool:
        html = page.content().lower()
        if any(indicator in html for indicator in CAPTCHA_INDICATORS):
            return True
        return page.locator("iframe[src*='recaptcha']").count() > 0

    def extract_estimated_total(self, page: Any) -> Optional[str]:
        for selector in RESULT_COUNT_SELECTORS:
            locator = page.locator(selector).first
            if locator.count() > 0:
                text = locator.inner_text().strip()
                if text:
                    return text
        return None

    def extract_ai_overview(self, page: Any) -> Optional[AIOverview]:
        container = self._find_ai_overview_container(page)
        if container is None:
            return None

        summary = self._extract_text(container, AI_OVERVIEW_SUMMARY_SELECTORS) or self._extract_ai_overview_summary_fallback(container)
        sources = self._extract_ai_overview_sources(container)
        if not summary and not sources:
            return None
        return AIOverview(summary=summary or "", sources=sources)

    def extract_results(
        self,
        page: Any,
        *,
        start_position: int = 1,
        max_results: int = 100,
        seen_urls: Optional[set[str]] = None,
    ) -> List[SearchResult]:
        results: List[SearchResult] = []
        known_urls = seen_urls if seen_urls is not None else set()
        current_position = start_position

        link_locator = page.locator(RESULT_LINK_SELECTOR)
        for index in range(link_locator.count()):
            link = link_locator.nth(index)
            href = (link.get_attribute("href") or "").strip()
            title_locator = link.locator("h3").first
            title = title_locator.inner_text().strip() if title_locator.count() > 0 else ""

            if (
                not title
                or not href
                or href in known_urls
                or not href.startswith(("http://", "https://"))
                or "/search" in href
                or "google.com/url" in href
            ):
                continue

            snippet = self._find_snippet_for_link(link)
            results.append(SearchResult(position=current_position, title=title, url=href, snippet=snippet or ""))
            known_urls.add(href)
            current_position += 1

            if len(results) >= max_results:
                return results

        if results:
            return results

        containers: List[Any] = []
        for selector in RESULT_SELECTORS:
            found = page.locator(selector)
            if found.count() > 0:
                containers = [found.nth(index) for index in range(found.count())]
                break

        for container in containers:
            title = self._extract_text(container, TITLE_SELECTORS)
            url = self._extract_href(container, URL_SELECTORS)
            snippet = self._extract_text(container, SNIPPET_SELECTORS)

            if (
                not title
                or not url
                or url in known_urls
                or not url.startswith(("http://", "https://"))
                or "/search" in url
                or "google.com/url" in url
            ):
                continue

            results.append(SearchResult(position=current_position, title=title, url=url, snippet=snippet or ""))
            known_urls.add(url)
            current_position += 1

            if len(results) >= max_results:
                break

        return results

    def has_next_page(self, page: Any) -> bool:
        for selector in NEXT_PAGE_SELECTORS:
            if page.locator(selector).count() > 0:
                return True
        return False

    def click_more_results(self, page: Any) -> bool:
        for selector in MORE_RESULTS_SELECTORS:
            locator = page.locator(selector).first
            if locator.count() == 0:
                continue
            if self._click_locator(locator):
                return True
        return False

    def click_next_page(self, page: Any, *, timeout_ms: int) -> bool:
        for selector in NEXT_PAGE_SELECTORS:
            locator = page.locator(selector).first
            if locator.count() == 0:
                continue

            previous_url = page.url
            if not self._click_locator(locator):
                continue

            try:
                page.wait_for_load_state("domcontentloaded", timeout=timeout_ms)
            except (PlaywrightTimeoutError, PlaywrightError):
                continue

            return page.url != previous_url or page.locator(RESULT_LINK_SELECTOR).count() > 0
        return False

    def scroll_for_more_results(self, page: Any, *, max_scrolls: int = 4) -> bool:
        previous_count = page.locator(RESULT_LINK_SELECTOR).count()
        for _ in range(max_scrolls):
            page.mouse.wheel(0, 1_700)
            page.wait_for_timeout(250)
            current_count = page.locator(RESULT_LINK_SELECTOR).count()
            if current_count > previous_count:
                return True
            previous_count = current_count
        return False

    def _find_snippet_for_link(self, link: Any) -> Optional[str]:
        for depth in range(1, 5):
            ancestor = link.locator(f"xpath=ancestor::div[{depth}]").first
            if ancestor.count() == 0:
                continue
            snippet = self._extract_text(ancestor, SNIPPET_SELECTORS)
            if snippet:
                return snippet
        return None

    @staticmethod
    def _find_ai_overview_container(page: Any) -> Optional[Any]:
        for selector in AI_OVERVIEW_CONTAINER_SELECTORS:
            locator = page.locator(selector).first
            if locator.count() == 0:
                continue
            text = locator.inner_text().strip().lower()
            if "ai overview" in text:
                return locator
        return None

    @staticmethod
    def _extract_ai_overview_summary_fallback(container: Any) -> Optional[str]:
        lines = [line.strip() for line in container.inner_text().splitlines() if line.strip()]
        for line in lines:
            lower = line.lower()
            if lower in {"ai overview", "overview"}:
                continue
            if lower.startswith(("show more", "show less", "learn more")):
                continue
            if len(line) >= 40:
                return line
        return None

    @staticmethod
    def _extract_ai_overview_sources(container: Any) -> List[AIOverviewSource]:
        sources: List[AIOverviewSource] = []
        seen_urls: set[str] = set()
        for selector in AI_OVERVIEW_SOURCE_SELECTORS:
            links = container.locator(selector)
            if links.count() == 0:
                continue
            for index in range(links.count()):
                link = links.nth(index)
                href = (link.get_attribute("href") or "").strip()
                title = link.inner_text().strip()
                if (
                    not href
                    or not href.startswith(("http://", "https://"))
                    or "google.com/search" in href
                    or "google.com/url" in href
                    or href in seen_urls
                ):
                    continue
                if not title:
                    title = href
                seen_urls.add(href)
                sources.append(AIOverviewSource(title=title, url=href))
            if sources:
                break
        return sources

    @staticmethod
    def _extract_text(container: Any, selectors: tuple[str, ...]) -> Optional[str]:
        for selector in selectors:
            locator = container.locator(selector).first
            if locator.count() > 0:
                text = locator.inner_text().strip()
                if text:
                    return text
        return None

    @staticmethod
    def _extract_href(container: Any, selectors: tuple[str, ...]) -> Optional[str]:
        for selector in selectors:
            locator = container.locator(selector).first
            if locator.count() > 0:
                href = locator.get_attribute("href")
                if href:
                    return href.strip()
        return None

    @staticmethod
    def _click_locator(locator: Any) -> bool:
        try:
            locator.scroll_into_view_if_needed(timeout=1_000)
        except (PlaywrightTimeoutError, PlaywrightError):
            pass
        try:
            locator.click(timeout=2_000)
            return True
        except (PlaywrightTimeoutError, PlaywrightError):
            return False
