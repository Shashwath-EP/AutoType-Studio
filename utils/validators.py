"""Validation helpers for user settings, typing parameters, and hotkeys."""

from __future__ import annotations

MIN_WPM = 10
MAX_WPM = 200
MIN_COUNTDOWN = 0
MAX_COUNTDOWN = 30


def clamp_wpm(wpm: float) -> float:
    """Clamp typing speed to the supported [10, 200] WPM range."""
    return max(float(MIN_WPM), min(float(MAX_WPM), float(wpm)))


def clamp_countdown(seconds: int) -> int:
    """Clamp start countdown to [0, 30] seconds."""
    return max(MIN_COUNTDOWN, min(MAX_COUNTDOWN, int(seconds)))


def clamp_unit(value: float, low: float = 0.0, high: float = 1.0) -> float:
    """Clamp a floating-point value to [low, high]."""
    return max(low, min(high, float(value)))


def validate_pause_range(min_ms: float, max_ms: float) -> tuple[int, int]:
    """Ensure pause bounds are non-negative integers with min <= max."""
    lo = max(0, int(round(min_ms)))
    hi = max(lo, int(round(max_ms)))
    return lo, hi


def detect_hotkey_conflicts(hotkeys: dict[str, str]) -> list[tuple[str, str, str]]:
    """Return list of (action_a, action_b, normalized_key) for duplicate bindings."""
    seen: dict[str, str] = {}
    conflicts: list[tuple[str, str, str]] = []
    for action, key in hotkeys.items():
        norm = key.strip().lower()
        if not norm:
            continue
        if norm in seen:
            conflicts.append((seen[norm], action, norm))
        else:
            seen[norm] = action
    return conflicts
