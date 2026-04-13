from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional
from urllib.parse import urlencode

GOOGLE_BASE_URL = "https://www.google.com"
GOOGLE_SEARCH_URL_TEMPLATE = "https://www.google.com/search?q={query}&num=100"

CAPTCHA_INDICATORS = (
    "recaptcha",
    "captcha",
    "verify you are human",
    "google captcha",
    "h-captcha",
    "select images",
)

# Primary approach: Links containing h3 (most reliable across Google layouts)
RESULT_LINK_SELECTOR = "a:has(h3)"
# Fallback container-based selectors
RESULT_SELECTORS = ("div.g", "div.tF2Cxc", "div.MjjYud", "div[data-hveid]")
TITLE_SELECTORS = ("h3", "h3 span")
URL_SELECTORS = ("a[href]",)
SNIPPET_SELECTORS = ("div.VwiC3b", "div.IsZvec", "span.aCOpRe", "div.s", "div[data-sncf]")
RESULT_COUNT_SELECTORS = ("#result-stats", "div#result-stats")
NEXT_PAGE_SELECTORS = ("#pnnext", "a[aria-label='Next page']")
MORE_RESULTS_SELECTORS = (
    "a:has-text('More results')",
    "a[aria-label='More results']",
    "a:has-text('Mehr Ergebnisse')",
    "div[role='button']:has-text('More results')",
    "div[role='button']:has-text('Mehr Ergebnisse')",
)
AI_OVERVIEW_CONTAINER_SELECTORS = (
    "div:has(h1:has-text('AI Overview'))",
    "div:has(h2:has-text('AI Overview'))",
    "div:has(span:has-text('AI Overview'))",
    "div[data-attrid='wa:/description']",
    "div[data-snc]",
)
AI_OVERVIEW_SUMMARY_SELECTORS = (
    "div[data-attrid='wa:/description'] span",
    "div[data-attrid='description'] span",
    "div[role='heading'] + div span",
    "div.hgKElc",
    "p",
)
AI_OVERVIEW_SOURCE_SELECTORS = (
    "div[data-attrid='kc:/common/topic_overview'] a[href]",
    "div[role='list'] a[href]",
    "a[href]",
)

TIME_RANGE_MAP = {
    "any": None,
    "past_hour": "qdr:h",
    "past_day": "qdr:d",
    "past_week": "qdr:w",
    "past_month": "qdr:m",
    "past_year": "qdr:y",
}


@dataclass(frozen=True)
class ProxyConfig:
    default_timeout_seconds: int = int(os.getenv("GOOGLE_SEARCH_TIMEOUT", "30"))
    max_results: int = int(os.getenv("GOOGLE_SEARCH_MAX_RESULTS", "100"))
    headless: bool = os.getenv("GOOGLE_SEARCH_HEADLESS", "true").lower() == "true"
    navigation_timeout_ms: int = 30_000
    action_timeout_ms: int = 10_000
    min_keystroke_delay_ms: int = 50
    max_keystroke_delay_ms: int = 150
    min_pre_submit_delay_ms: int = 500
    max_pre_submit_delay_ms: int = 1_500
    min_page_delay_seconds: float = 0.8
    max_page_delay_seconds: float = 1.6
    google_home_url: str = GOOGLE_BASE_URL
    viewport_width: int = int(os.getenv("GOOGLE_SEARCH_VIEWPORT_WIDTH", "1366"))
    viewport_height: int = int(os.getenv("GOOGLE_SEARCH_VIEWPORT_HEIGHT", "768"))
    screen_width: int = int(os.getenv("GOOGLE_SEARCH_SCREEN_WIDTH", "1920"))
    screen_height: int = int(os.getenv("GOOGLE_SEARCH_SCREEN_HEIGHT", "1080"))
    camoufox_os: str = os.getenv("GOOGLE_CAMOUFOX_OS", "macos")

    def build_search_url(
        self,
        query: str,
        num_results: int,
        start: int = 0,
        locale: str = "en-US",
        country: str = "US",
        safe_search: bool = False,
        time_range: str = "any",
    ) -> str:
        hl = locale.split("-")[0].lower() if "-" in locale else locale.lower()
        params = {
            "q": query,
            "num": min(max(1, num_results), self.max_results),
            "start": max(0, start),
            "hl": hl,
            "gl": country.lower(),
            "safe": "active" if safe_search else "off",
        }
        tbs: Optional[str] = TIME_RANGE_MAP.get(time_range)
        if tbs:
            params["tbs"] = tbs
        return f"{GOOGLE_BASE_URL}/search?{urlencode(params)}"
