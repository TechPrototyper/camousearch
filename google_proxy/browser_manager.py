from __future__ import annotations

from typing import Any, Dict, Optional

from camoufox.sync_api import Camoufox

from .config import ProxyConfig


class BrowserManager:
    """Manage Camoufox browser lifecycle for a single search request."""

    def __init__(
        self,
        config: ProxyConfig,
        *,
        headless: Optional[bool] = None,
        timeout_seconds: Optional[int] = None,
        proxy: Dict[str, str] | None = None,
        locale: str = "en-US",
    ) -> None:
        self._config = config
        self._headless = config.headless if headless is None else headless
        self._timeout_ms = (timeout_seconds or config.default_timeout_seconds) * 1000
        self._proxy = proxy
        self._locale = locale
        self._camoufox_cm: Optional[Any] = None
        self.browser: Optional[Any] = None

    def __enter__(self) -> "BrowserManager":
        camoufox_kwargs: Dict[str, Any] = {
            "headless": self._headless,
            "humanize": True,
            "block_webrtc": True,
            "geoip": False,  # Disable GeoIP to avoid random country assignment
            "locale": self._locale,
            "os": [self._config.camoufox_os],
            "window": (self._config.viewport_width, self._config.viewport_height),
            "firefox_user_prefs": {
                "dom.webdriver.enabled": False,
            },
            "enable_cache": True,
        }
        if self._proxy is not None:
            camoufox_kwargs["proxy"] = self._proxy
            camoufox_kwargs["geoip"] = True  # Re-enable GeoIP when using proxy

        self._camoufox_cm = Camoufox(**camoufox_kwargs)
        self.browser = self._camoufox_cm.__enter__()
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if self._camoufox_cm is not None:
            self._camoufox_cm.__exit__(exc_type, exc, tb)
        self.browser = None
        self._camoufox_cm = None

    def new_page(self) -> Any:
        if self.browser is None:
            raise RuntimeError("Browser is not initialized")
        page_kwargs: Dict[str, Dict[str, int]] = {
            "viewport": {"width": self._config.viewport_width, "height": self._config.viewport_height},
            "screen": {"width": self._config.screen_width, "height": self._config.screen_height},
        }
        try:
            page = self.browser.new_page(**page_kwargs)
        except TypeError:
            page = self.browser.new_page()
            if hasattr(page, "set_viewport_size"):
                page.set_viewport_size(page_kwargs["viewport"])
        if hasattr(page, "set_default_navigation_timeout"):
            page.set_default_navigation_timeout(self._config.navigation_timeout_ms)
        if hasattr(page, "set_default_timeout"):
            page.set_default_timeout(min(self._timeout_ms, self._config.navigation_timeout_ms))
        return page
