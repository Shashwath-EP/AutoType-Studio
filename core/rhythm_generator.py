"""Variable keystroke rhythm, word-level pacing, and typing burst generator."""

from __future__ import annotations

import random

from core.speed_controller import MAX_CHAR_DELAY, MIN_CHAR_DELAY


class RhythmGenerator:
    """Computes natural timing multipliers around a baseline character delay."""

    def __init__(
        self,
        *,
        variation_enabled: bool = True,
        variation_intensity: float = 0.25,
        word_rhythm_enabled: bool = True,
        burst_enabled: bool = False,
        burst_frequency: float = 0.12,
        burst_speed_multiplier: float = 1.22,
        burst_length_words: tuple[int, int] = (4, 8),
        rng: random.Random | None = None,
    ) -> None:
        self.variation_enabled = variation_enabled
        self.variation_intensity = max(0.0, min(0.8, variation_intensity))
        self.word_rhythm_enabled = word_rhythm_enabled
        self.burst_enabled = burst_enabled
        self.burst_frequency = max(0.0, min(1.0, burst_frequency))
        self.burst_speed_multiplier = max(0.5, min(2.5, burst_speed_multiplier))
        self.burst_length_words = burst_length_words
        self.rng = rng or random.Random()

        self._burst_words_remaining = 0
        self._current_burst_multiplier = 1.0
        self._prev_multiplier = 1.0

    def on_word_start(self) -> None:
        """Potentially start, continue, or smoothly decay a typing burst."""
        if not self.burst_enabled:
            self._current_burst_multiplier = 1.0
            self._burst_words_remaining = 0
            return

        if self._burst_words_remaining > 0:
            self._burst_words_remaining -= 1
            if self._burst_words_remaining == 0:
                # Gradually ease back toward baseline.
                self._current_burst_multiplier = 1.0 + (self._current_burst_multiplier - 1.0) * 0.4
        else:
            if abs(self._current_burst_multiplier - 1.0) > 0.02:
                self._current_burst_multiplier = 1.0 + (self._current_burst_multiplier - 1.0) * 0.4
            else:
                self._current_burst_multiplier = 1.0
                if self.rng.random() < self.burst_frequency:
                    lo, hi = self.burst_length_words
                    self._burst_words_remaining = self.rng.randint(lo, hi)
                    self._current_burst_multiplier = self.burst_speed_multiplier

    def compute_delay(self, base_delay: float, char: str, word_length: int) -> float:
        """Compute an irregular, bounded delay for typing `char`."""
        multiplier = 1.0

        if self.variation_enabled and self.variation_intensity > 0:
            jitter = self.rng.gauss(0.0, self.variation_intensity * 0.55)
            jitter = max(-self.variation_intensity, min(self.variation_intensity, jitter))
            multiplier *= 1.0 + jitter

        if self.word_rhythm_enabled and word_length > 0:
            if word_length <= 3:
                multiplier *= 0.88
            elif word_length >= 8:
                multiplier *= 1.12

        if char in ".,!?;:":
            multiplier *= 1.18
        elif char.isupper():
            multiplier *= 1.08
        elif char.isdigit():
            multiplier *= 1.1

        # Apply burst speed-up (higher speed multiplier -> smaller delay).
        if self._current_burst_multiplier > 0:
            multiplier /= self._current_burst_multiplier

        # Smooth transition from previous multiplier.
        smoothed = 0.7 * multiplier + 0.3 * self._prev_multiplier
        self._prev_multiplier = smoothed

        delay = base_delay * smoothed
        return max(MIN_CHAR_DELAY, min(MAX_CHAR_DELAY, delay))
