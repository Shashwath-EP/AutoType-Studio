"""Tracks typed character count to guarantee safe backspace corrections."""

from __future__ import annotations

from dataclasses import dataclass

from core.mistake_generator import SimulatedMistake


@dataclass(frozen=True)
class CorrectionPlan:
    """Safe backspace + retype sequence to restore intended source text."""

    backspaces: int
    retype_text: str


class CorrectionHandler:
    """Ensures simulated mistakes are corrected without deleting pre-existing text."""

    def __init__(self) -> None:
        self.session_chars_typed: int = 0
        self.mistakes_generated: int = 0
        self.mistakes_corrected: int = 0

    def reset(self) -> None:
        """Reset session counters before a new typing run."""
        self.session_chars_typed = 0
        self.mistakes_generated = 0
        self.mistakes_corrected = 0

    def record_typed(self, count: int) -> None:
        """Record characters typed during the current session."""
        if count > 0:
            self.session_chars_typed += count

    def record_backspaces(self, count: int) -> int:
        """Record backspaces safely clamped to characters typed this session."""
        safe = max(0, min(count, self.session_chars_typed))
        self.session_chars_typed -= safe
        return safe

    def plan_correction(self, mistake: SimulatedMistake) -> CorrectionPlan:
        """Compute exact backspaces and replacement text for a simulated mistake.

        Backspaces are strictly bounded by `session_chars_typed` so pre-existing
        text in the target application can never be deleted.
        """
        desired_backspaces = len(mistake.typed_text)
        safe_backspaces = max(0, min(desired_backspaces, self.session_chars_typed))
        return CorrectionPlan(
            backspaces=safe_backspaces,
            retype_text=mistake.intended_text,
        )
