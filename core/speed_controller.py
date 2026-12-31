"""Typing speed controller: WPM-to-delay math and gradual speed drift."""

from __future__ import annotations

import math

from utils.validators import clamp_wpm

CHARS_PER_WORD = 5.0
MIN_CHAR_DELAY = 0.005
MAX_CHAR_DELAY = 2.0


def base_char_delay(wpm: float) -> float:
    """Compute baseline per-character delay using 60 / (WPM * 5)."""
    safe_wpm = clamp_wpm(wpm)
    return 60.0 / (safe_wpm * CHARS_PER_WORD)


class SpeedController:
    """Tracks baseline WPM and optional gradual speed changes over a session."""

    def __init__(
        self,
        wpm: float,
        *,
        drift_enabled: bool = False,
        initial_speed_factor: float = 0.94,
        drift_amplitude: float = 0.1,
    ) -> None:
        self.base_wpm = clamp_wpm(wpm)
        self.drift_enabled = drift_enabled
        self.initial_speed_factor = max(0.5, min(1.5, initial_speed_factor))
        self.drift_amplitude = max(0.0, min(0.4, drift_amplitude))

    def get_base_delay(self) -> float:
        """Return the unadjusted constant character delay for the configured WPM."""
        return base_char_delay(self.base_wpm)

    def get_effective_wpm(self, char_index: int, total_chars: int) -> float:
        """Return WPM adjusted for warm-up and gentle sinusoidal drift."""
        if not self.drift_enabled or total_chars <= 0:
            return self.base_wpm

        # Smooth warm-up over the first ~40 characters from initial_speed_factor to 1.0.
        warmup_ratio = min(1.0, char_index / 40.0)
        warmup_factor = self.initial_speed_factor + (1.0 - self.initial_speed_factor) * warmup_ratio

        # Gentle wave across longer sessions.
        wave = math.sin(char_index / 85.0) * self.drift_amplitude
        return clamp_wpm(self.base_wpm * warmup_factor * (1.0 + wave))

    def get_char_delay(self, char_index: int, total_chars: int) -> float:
        """Return bounded per-character delay adjusted for gradual speed drift."""
        effective_wpm = self.get_effective_wpm(char_index, total_chars)
        delay = base_char_delay(effective_wpm)
        return max(MIN_CHAR_DELAY, min(MAX_CHAR_DELAY, delay))
