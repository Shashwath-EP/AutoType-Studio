"""Unified typing engine supporting Standard, Natural, Human, and Instant modes."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from core.human_typing_engine import HumanTypingEngine, ProgressFn, WaitFn
from core.keyboard_controller import KeyboardBackend
from core.speed_controller import base_char_delay
from core.text_processor import TextProcessor
from core.typing_profile import TypingProfile

TYPING_MODES = ("standard", "natural", "human", "instant")


class TypingEngine:
    """Dispatches typing execution across all four supported modes."""

    def __init__(self, backend: KeyboardBackend) -> None:
        self.backend = backend

    def run(
        self,
        text: str,
        *,
        mode: str,
        profile: TypingProfile,
        wait_fn: WaitFn,
        on_progress: ProgressFn | None = None,
        before_char_fn: Callable[[], bool] | None = None,
        rng_seed: int | None = None,
    ) -> dict[str, Any]:
        """Execute typing for `text` in the selected mode."""
        normalized = TextProcessor.normalize(text)
        total = len(normalized)
        if total == 0:
            return {"stopped": False, "chars_typed": 0, "mistakes": 0, "corrections": 0}

        if mode == "instant":
            if before_char_fn and not before_char_fn():
                return {"stopped": True, "chars_typed": 0, "mistakes": 0, "corrections": 0}
            self.backend.paste_text(normalized)
            if on_progress:
                on_progress(total, total, 0, 0)
            return {"stopped": False, "chars_typed": total, "mistakes": 0, "corrections": 0}

        if mode == "standard":
            delay = base_char_delay(profile.wpm)
            for idx, ch in enumerate(normalized):
                if before_char_fn and not before_char_fn():
                    return {"stopped": True, "chars_typed": idx, "mistakes": 0, "corrections": 0}
                self.backend.type_char(ch)
                if on_progress:
                    on_progress(idx + 1, total, 0, 0)
                if idx + 1 < total and wait_fn(delay):
                    return {
                        "stopped": True,
                        "chars_typed": idx + 1,
                        "mistakes": 0,
                        "corrections": 0,
                    }
            return {"stopped": False, "chars_typed": total, "mistakes": 0, "corrections": 0}

        engine = HumanTypingEngine(
            profile,
            mode="human" if mode == "human" else "natural",
            rng_seed=rng_seed,
        )
        return engine.execute(
            normalized,
            self.backend,
            wait_fn,
            on_progress=on_progress,
            before_char_fn=before_char_fn,
        )
