from core.human_typing_engine import HumanTypingEngine
from core.typing_profile import TypingProfile


class BufferBackend:
    def __init__(self) -> None:
        self.buf: list[str] = []

    def type_char(self, char: str) -> None:
        self.buf.append(char)

    def press_backspace(self, count: int = 1) -> None:
        for _ in range(count):
            if self.buf:
                self.buf.pop()

    def paste_text(self, text: str) -> None:
        self.buf.extend(list(text))

    @property
    def text(self) -> str:
        return "".join(self.buf)


def test_human_simulation_with_mistakes_achieves_100_percent_accuracy():
    source = "The quick brown fox jumps over the lazy dog.\nSecond line with numbers 12345!"
    profile = TypingProfile(
        wpm=120,
        mistake_enabled=True,
        mistake_rate=0.15,
        correction_enabled=True,
        thinking_pause_enabled=True,
        burst_enabled=True,
    )
    backend = BufferBackend()
    engine = HumanTypingEngine(profile, mode="human", rng_seed=42)
    result = engine.execute(source, backend, wait_fn=lambda _s: False)

    assert not result["stopped"]
    assert result["mistakes"] > 0
    assert result["corrections"] == result["mistakes"]
    assert backend.text == source


def test_seeded_runs_are_deterministic():
    source = "Deterministic typing check, with punctuation!"
    profile = TypingProfile(wpm=90, mistake_enabled=True, mistake_rate=0.1)

    delays_a: list[float] = []
    delays_b: list[float] = []

    engine_a = HumanTypingEngine(profile, mode="human", rng_seed=123)
    engine_a.execute(source, BufferBackend(), wait_fn=lambda d: (delays_a.append(d), False)[1])

    engine_b = HumanTypingEngine(profile, mode="human", rng_seed=123)
    engine_b.execute(source, BufferBackend(), wait_fn=lambda d: (delays_b.append(d), False)[1])

    assert delays_a == delays_b
