"""Pause controller for punctuation, sentence, paragraph, and thinking pauses."""

from __future__ import annotations

import random


class PauseController:
    """Calculates additional pauses after punctuation and text boundaries."""

    def __init__(
        self,
        *,
        comma_pause_ms: tuple[int, int] = (80, 180),
        sentence_pause_ms: tuple[int, int] = (220, 440),
        paragraph_pause_ms: tuple[int, int] = (450, 900),
        thinking_pause_enabled: bool = False,
        thinking_pause_frequency: float = 0.05,
        thinking_pause_ms: tuple[int, int] = (400, 900),
        thinking_pause_boundary: str = "sentence",
        rng: random.Random | None = None,
    ) -> None:
        self.comma_pause_ms = comma_pause_ms
        self.sentence_pause_ms = sentence_pause_ms
        self.paragraph_pause_ms = paragraph_pause_ms
        self.thinking_pause_enabled = thinking_pause_enabled
        self.thinking_pause_frequency = max(0.0, min(1.0, thinking_pause_frequency))
        self.thinking_pause_ms = thinking_pause_ms
        self.thinking_pause_boundary = thinking_pause_boundary
        self.rng = rng or random.Random()

    def _sample_seconds(self, bounds_ms: tuple[int, int]) -> float:
        lo, hi = bounds_ms
        if hi <= 0:
            return 0.0
        return self.rng.uniform(lo, hi) / 1000.0

    def get_post_char_pause(self, char: str, next_char: str | None) -> float:
        """Return extra pause (in seconds) after typing `char`."""
        pause = 0.0
        is_word_end = char == " "
        is_sentence_end = char in ".!?" and (next_char is None or next_char.isspace())
        is_paragraph_end = char == "\n"

        if char in ",;:":
            pause += self._sample_seconds(self.comma_pause_ms)
        elif is_sentence_end:
            pause += self._sample_seconds(self.sentence_pause_ms)
        elif is_paragraph_end:
            pause += self._sample_seconds(self.paragraph_pause_ms)

        if self.thinking_pause_enabled and self.thinking_pause_frequency > 0:
            boundary_match = (
                (self.thinking_pause_boundary == "word" and is_word_end)
                or (self.thinking_pause_boundary == "sentence" and is_sentence_end)
                or (self.thinking_pause_boundary == "paragraph" and is_paragraph_end)
            )
            if boundary_match and self.rng.random() < self.thinking_pause_frequency:
                pause += self._sample_seconds(self.thinking_pause_ms)

        return pause
