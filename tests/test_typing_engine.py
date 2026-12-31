from core.typing_engine import TypingEngine
from core.typing_profile import TypingProfile


class MockBackend:
    def __init__(self) -> None:
        self.buf: list[str] = []
        self.pasted: str | None = None

    def type_char(self, char: str) -> None:
        self.buf.append(char)

    def press_backspace(self, count: int = 1) -> None:
        for _ in range(count):
            if self.buf:
                self.buf.pop()

    def paste_text(self, text: str) -> None:
        self.pasted = text
        self.buf = list(text)

    @property
    def text(self) -> str:
        return "".join(self.buf)


def test_standard_mode_accuracy_and_constant_delay():
    backend = MockBackend()
    engine = TypingEngine(backend)
    delays: list[float] = []
    source = "Hello World!"
    profile = TypingProfile(wpm=60)

    res = engine.run(
        source,
        mode="standard",
        profile=profile,
        wait_fn=lambda d: (delays.append(d), False)[1],
    )
    assert not res["stopped"]
    assert backend.text == source
    assert all(abs(d - 0.2) < 1e-6 for d in delays)


def test_natural_mode_accuracy():
    backend = MockBackend()
    engine = TypingEngine(backend)
    source = "Natural typing mode.\n\tWith indentation & symbols!"
    res = engine.run(
        source,
        mode="natural",
        profile=TypingProfile(wpm=80),
        wait_fn=lambda _d: False,
        rng_seed=7,
    )
    assert not res["stopped"]
    assert backend.text == source


def test_instant_mode_uses_paste():
    backend = MockBackend()
    engine = TypingEngine(backend)
    source = "Instant paste text."
    res = engine.run(
        source,
        mode="instant",
        profile=TypingProfile(wpm=60),
        wait_fn=lambda _d: False,
    )
    assert not res["stopped"]
    assert backend.pasted == source


def test_stop_interrupts_immediately():
    backend = MockBackend()
    engine = TypingEngine(backend)
    res = engine.run(
        "Long text " * 20,
        mode="standard",
        profile=TypingProfile(wpm=60),
        wait_fn=lambda _d: True,
    )
    assert res["stopped"]
    assert res["chars_typed"] == 1
