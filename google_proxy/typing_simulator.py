from __future__ import annotations

import random
import time
from typing import Any

from .config import ProxyConfig


class TypingSimulator:
    """Simulate human-like typing behavior with variable delays."""

    def __init__(self, config: ProxyConfig) -> None:
        self._config = config

    def type_text(self, page: Any, selector: str, text: str, *, press_enter: bool = False) -> None:
        page.click(selector)
        page.fill(selector, "")

        for character in text:
            page.keyboard.type(character)
            time.sleep(random.randint(self._config.min_keystroke_delay_ms, self._config.max_keystroke_delay_ms) / 1000)

        time.sleep(random.randint(self._config.min_pre_submit_delay_ms, self._config.max_pre_submit_delay_ms) / 1000)

        if press_enter:
            page.keyboard.press("Enter")
