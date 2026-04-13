from __future__ import annotations

from google_proxy.config import ProxyConfig
from google_proxy.typing_simulator import TypingSimulator


class FakeKeyboard:
    def __init__(self) -> None:
        self.typed: list[str] = []
        self.pressed: list[str] = []

    def type(self, char: str) -> None:
        self.typed.append(char)

    def press(self, key: str) -> None:
        self.pressed.append(key)


class FakePage:
    def __init__(self) -> None:
        self.keyboard = FakeKeyboard()
        self.clicked: list[str] = []
        self.filled: list[tuple[str, str]] = []

    def click(self, selector: str) -> None:
        self.clicked.append(selector)

    def fill(self, selector: str, value: str) -> None:
        self.filled.append((selector, value))


def test_typing_simulator_types_character_by_character(monkeypatch) -> None:
    delays: list[float] = []
    monkeypatch.setattr("google_proxy.typing_simulator.random.randint", lambda a, b: a)
    monkeypatch.setattr("google_proxy.typing_simulator.time.sleep", lambda s: delays.append(s))

    simulator = TypingSimulator(
        ProxyConfig(
            min_keystroke_delay_ms=10,
            max_keystroke_delay_ms=10,
            min_pre_submit_delay_ms=20,
            max_pre_submit_delay_ms=20,
        )
    )
    page = FakePage()

    simulator.type_text(page, "input[name='q']", "abc", press_enter=True)

    assert page.clicked == ["input[name='q']"]
    assert page.filled == [("input[name='q']", "")]
    assert page.keyboard.typed == ["a", "b", "c"]
    assert page.keyboard.pressed == ["Enter"]
    assert delays == [0.01, 0.01, 0.01, 0.02]
