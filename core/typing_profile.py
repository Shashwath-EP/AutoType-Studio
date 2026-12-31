"""Typing profile dataclass and serialization helpers."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from utils.validators import clamp_unit, clamp_wpm, validate_pause_range


@dataclass
class TypingProfile:
    """Stores all configurable parameters for a typing persona."""

    name: str = "Average Typist"
    description: str = ""
    builtin: bool = False
    wpm: float = 70.0

    # Keystroke & word-level timing
    timing_variation_enabled: bool = True
    timing_variation_intensity: float = 0.28
    word_rhythm_enabled: bool = True

    # Pauses (milliseconds)
    comma_pause_ms: tuple[int, int] = (80, 180)
    sentence_pause_ms: tuple[int, int] = (220, 440)
    paragraph_pause_ms: tuple[int, int] = (450, 900)

    # Thinking pauses
    thinking_pause_enabled: bool = True
    thinking_pause_frequency: float = 0.05
    thinking_pause_ms: tuple[int, int] = (400, 900)
    thinking_pause_boundary: str = "sentence"  # word | sentence | paragraph

    # Typing bursts
    burst_enabled: bool = True
    burst_frequency: float = 0.12
    burst_speed_multiplier: float = 1.22
    burst_length_words: tuple[int, int] = (4, 8)

    # Simulated mistakes & corrections (disabled by default)
    mistake_enabled: bool = False
    mistake_rate: float = 0.0
    correction_enabled: bool = True
    correction_delay_ms: tuple[int, int] = (90, 220)

    # Gradual speed changes
    speed_drift_enabled: bool = True
    initial_speed_factor: float = 0.94
    drift_amplitude: float = 0.1

    def __post_init__(self) -> None:
        self.wpm = clamp_wpm(self.wpm)
        self.timing_variation_intensity = clamp_unit(self.timing_variation_intensity, 0.0, 0.8)
        self.thinking_pause_frequency = clamp_unit(self.thinking_pause_frequency, 0.0, 1.0)
        self.burst_frequency = clamp_unit(self.burst_frequency, 0.0, 1.0)
        self.burst_speed_multiplier = clamp_unit(self.burst_speed_multiplier, 0.5, 2.5)
        self.mistake_rate = clamp_unit(self.mistake_rate, 0.0, 0.25)
        self.initial_speed_factor = clamp_unit(self.initial_speed_factor, 0.5, 1.5)
        self.drift_amplitude = clamp_unit(self.drift_amplitude, 0.0, 0.4)
        self.comma_pause_ms = validate_pause_range(*self.comma_pause_ms)
        self.sentence_pause_ms = validate_pause_range(*self.sentence_pause_ms)
        self.paragraph_pause_ms = validate_pause_range(*self.paragraph_pause_ms)
        self.thinking_pause_ms = validate_pause_range(*self.thinking_pause_ms)
        self.correction_delay_ms = validate_pause_range(*self.correction_delay_ms)
        lo_w, hi_w = int(self.burst_length_words[0]), int(self.burst_length_words[1])
        self.burst_length_words = (max(1, lo_w), max(max(1, lo_w), hi_w))
        if self.thinking_pause_boundary not in {"word", "sentence", "paragraph"}:
            self.thinking_pause_boundary = "sentence"

    def to_dict(self) -> dict[str, Any]:
        """Serialize profile to a JSON-compatible dictionary."""
        raw = asdict(self)
        for key in (
            "comma_pause_ms",
            "sentence_pause_ms",
            "paragraph_pause_ms",
            "thinking_pause_ms",
            "burst_length_words",
            "correction_delay_ms",
        ):
            raw[key] = list(raw[key])
        return raw

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TypingProfile:
        """Create a validated TypingProfile from a dictionary."""
        valid_fields = {f.name for f in cls.__dataclass_fields__.values()}
        filtered = {k: v for k, v in data.items() if k in valid_fields}
        for key in (
            "comma_pause_ms",
            "sentence_pause_ms",
            "paragraph_pause_ms",
            "thinking_pause_ms",
            "burst_length_words",
            "correction_delay_ms",
        ):
            if key in filtered and isinstance(filtered[key], list) and len(filtered[key]) == 2:
                filtered[key] = (filtered[key][0], filtered[key][1])
        return cls(**filtered)
