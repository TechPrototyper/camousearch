from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class MockNode:
    text: str = ""
    attrs: dict[str, str] = field(default_factory=dict)
    children: dict[str, list["MockNode"]] = field(default_factory=dict)

    def locator(self, selector: str) -> "MockLocator":
        return MockLocator(self.children.get(selector, []))

    def inner_text(self) -> str:
        return self.text

    def get_attribute(self, name: str) -> str | None:
        return self.attrs.get(name)

    def click(self, timeout: int = 0) -> None:
        return None

    def scroll_into_view_if_needed(self, timeout: int = 0) -> None:
        return None


class MockLocator:
    def __init__(self, nodes: list[MockNode] | None = None) -> None:
        self._nodes = nodes or []

    @property
    def first(self) -> "MockLocator":
        return MockLocator(self._nodes[:1])

    def count(self) -> int:
        return len(self._nodes)

    def nth(self, index: int) -> MockNode:
        return self._nodes[index]

    def locator(self, selector: str) -> "MockLocator":
        child_nodes: list[MockNode] = []
        for node in self._nodes:
            child_nodes.extend(node.children.get(selector, []))
        return MockLocator(child_nodes)

    def inner_text(self) -> str:
        return self._nodes[0].inner_text() if self._nodes else ""

    def get_attribute(self, name: str) -> str | None:
        return self._nodes[0].get_attribute(name) if self._nodes else None

    def click(self, timeout: int = 0) -> None:
        if self._nodes:
            self._nodes[0].click(timeout=timeout)

    def scroll_into_view_if_needed(self, timeout: int = 0) -> None:
        if self._nodes:
            self._nodes[0].scroll_into_view_if_needed(timeout=timeout)


class MockPage:
    def __init__(self, selector_map: dict[str, list[MockNode]] | None = None) -> None:
        self.selector_map = selector_map or {}
        self.url = "https://www.google.com/search?q=test"
        self.frames: list[Any] = []

    def locator(self, selector: str) -> MockLocator:
        return MockLocator(self.selector_map.get(selector, []))

    def content(self) -> str:
        return "<html></html>"
