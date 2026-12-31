"""Optional simulated typographical mistake generator."""

from __future__ import annotations

import random
from dataclasses import dataclass

# Approximate QWERTY neighboring keys for realistic substitution mistakes.
NEIGHBOR_KEYS: dict[str, str] = {
    "a": "sqwz",
    "b": "vghn",
    "c": "xdfv",
    "d": "erfcxs",
    "e": "wsdr",
    "f": "rtgvcd",
    "g": "tyhbvf",
    "h": "yujnbg",
    "i": "ujko",
    "j": "uikmnh",
    "k": "ijolm",
    "l": "okp",
    "m": "njk",
    "n": "bhjm",
    "o": "iklp",
    "p": "ol",
    "q": "wa",
    "r": "edft",
    "s": "wedxza",
    "t": "rfgy",
    "u": "yhji",
    "v": "cfgb",
    "w": "qase",
    "x": "zsdc",
    "y": "tghu",
    "z": "asx",
}


@dataclass(frozen=True)
class SimulatedMistake:
    """Describes a generated mistake and how many chars must be consumed/corrected."""

    kind: str  # "wrong_char" | "missing_char" | "repeated_char" | "transposition"
    typed_text: str
    intended_text: str
    source_chars_consumed: int


class MistakeGenerator:
    """Generates occasional simulated typing mistakes (disabled by default)."""

    def __init__(
        self,
        *,
        enabled: bool = False,
        rate: float = 0.0,
        rng: random.Random | None = None,
    ) -> None:
        self.enabled = enabled
        self.rate = max(0.0, min(0.25, rate))
        self.rng = rng or random.Random()

    def maybe_generate(self, text: str, index: int) -> SimulatedMistake | None:
        """Optionally produce a simulated mistake starting at `text[index]`."""
        if not self.enabled or self.rate <= 0 or index >= len(text):
            return None

        ch = text[index]
        if not ch.isalpha():
            return None
        if self.rng.random() >= self.rate:
            return None

        options = ["wrong_char", "repeated_char"]
        if index + 1 < len(text) and text[index + 1].isalpha():
            options.append("missing_char")
            if text[index + 1].lower() != ch.lower():
                options.append("transposition")

        kind = self.rng.choice(options)

        if kind == "wrong_char":
            neighbors = NEIGHBOR_KEYS.get(ch.lower(), "e")
            wrong = self.rng.choice(neighbors)
            if ch.isupper():
                wrong = wrong.upper()
            return SimulatedMistake(
                kind="wrong_char",
                typed_text=wrong,
                intended_text=ch,
                source_chars_consumed=1,
            )

        if kind == "repeated_char":
            return SimulatedMistake(
                kind="repeated_char",
                typed_text=ch + ch,
                intended_text=ch,
                source_chars_consumed=1,
            )

        next_ch = text[index + 1]
        if kind == "missing_char":
            return SimulatedMistake(
                kind="missing_char",
                typed_text=next_ch,
                intended_text=ch + next_ch,
                source_chars_consumed=2,
            )

        # transposition
        return SimulatedMistake(
            kind="transposition",
            typed_text=next_ch + ch,
            intended_text=ch + next_ch,
            source_chars_consumed=2,
        )
