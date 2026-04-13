from __future__ import annotations

import time
from typing import Any, Iterable

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

COOKIE_BUTTON_LABELS: tuple[str, ...] = (
    "Accept all",
    "Alle akzeptieren",
    "Reject all",
    "Alle ablehnen",
)

COOKIE_DIALOG_SELECTORS: tuple[str, ...] = (
    "form[action*='consent']",
    "div[role='dialog']",
    "div[jsname][aria-modal='true']",
)


def dismiss_cookie_dialog(page: Any, timeout_ms: int = 5000) -> bool:
    deadline = time.monotonic() + (timeout_ms / 1000)

    while time.monotonic() < deadline:
        for context in _iter_contexts(page):
            if not _is_cookie_context(context):
                continue
            if _click_cookie_button(context):
                return True

        page.wait_for_timeout(150)

    return False


def _iter_contexts(page: Any) -> Iterable[Any]:
    yield page
    for frame in page.frames:
        yield frame


def _is_cookie_context(context: Any) -> bool:
    url = getattr(context, "url", "") or ""
    if "consent.google" in url or "consent" in url:
        return True

    for selector in COOKIE_DIALOG_SELECTORS:
        try:
            if context.locator(selector).count() > 0:
                return True
        except PlaywrightError:
            continue
    return False


def _click_cookie_button(context: Any) -> bool:
    for label in COOKIE_BUTTON_LABELS:
        try:
            by_role = context.get_by_role("button", name=label, exact=True)
            if by_role.count() > 0 and _click_locator(by_role.first):
                return True
        except PlaywrightError:
            pass

        for selector in (
            f"button:has-text('{label}')",
            f"[role='button']:has-text('{label}')",
            f"input[type='submit'][value='{label}']",
            f"input[type='button'][value='{label}']",
            f"[aria-label='{label}']",
        ):
            try:
                locator = context.locator(selector)
                if locator.count() > 0 and _click_locator(locator.first):
                    return True
            except PlaywrightError:
                continue

    return False


def _click_locator(locator: Any) -> bool:
    try:
        locator.click(timeout=1000)
        return True
    except (PlaywrightTimeoutError, PlaywrightError):
        return False
