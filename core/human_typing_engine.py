"""Human-like typing engine combining speed, rhythm, pauses, mistakes, and corrections."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Any

from core.correction_handler import CorrectionHandler
from core.keyboard_controller import KeyboardBackend
from core.mistake_generator import MistakeGenerator
from core.pause_controller import PauseController
from core.rhythm_generator import RhythmGenerator
from core.speed_controller import SpeedController
from core.typing_profile import TypingProfile

WaitFn = Callable[[float], bool]  # returns True if stop was requested
ProgressFn = Callable[[int, int, int, int], None]  # typed, total, mistakes, corrections


def _word_length_at(text: str, index: int) -> int:
    start = index
    while start > 0 and not text[start - 1].isspace():
        start -= 1
    end = index
    n = len(text)
    while end < n and not text[end].isspace():
        end += 1
    return end - start


class HumanTypingEngine:
    """Executes Natural and Human Simulation typing with full interruptibility."""

    def __init__(
        self,
        profile: TypingProfile,
        *,
        mode: str = "human",
        rng_seed: int | None = None,
    ) -> None:
        self.profile = profile
        self.mode = mode
        self.rng = random.Random(rng_seed)

        is_human = mode == "human"
        self.speed = SpeedController(
            profile.wpm,
            drift_enabled=is_human and profile.speed_drift_enabled,
            initial_speed_factor=profile.initial_speed_factor,
            drift_amplitude=profile.drift_amplitude,
        )
        self.rhythm = RhythmGenerator(
            variation_enabled=profile.timing_variation_enabled,
            variation_intensity=profile.timing_variation_intensity,
            word_rhythm_enabled=profile.word_rhythm_enabled,
            burst_enabled=is_human and profile.burst_enabled,
            burst_frequency=profile.burst_frequency,
            burst_speed_multiplier=profile.burst_speed_multiplier,
            burst_length_words=profile.burst_length_words,
            rng=self.rng,
        )
        self.pauses = PauseController(
            comma_pause_ms=profile.comma_pause_ms,
            sentence_pause_ms=profile.sentence_pause_ms,
            paragraph_pause_ms=profile.paragraph_pause_ms,
            thinking_pause_enabled=is_human and profile.thinking_pause_enabled,
            thinking_pause_frequency=profile.thinking_pause_frequency,
            thinking_pause_ms=profile.thinking_pause_ms,
            thinking_pause_boundary=profile.thinking_pause_boundary,
            rng=self.rng,
        )
        self.mistakes = MistakeGenerator(
            enabled=is_human and profile.mistake_enabled,
            rate=profile.mistake_rate if is_human else 0.0,
            rng=self.rng,
        )
        self.corrector = CorrectionHandler()

    def execute(
        self,
        text: str,
        backend: KeyboardBackend,
        wait_fn: WaitFn,
        on_progress: ProgressFn | None = None,
        before_char_fn: Callable[[], bool] | None = None,
    ) -> dict[str, Any]:
        """Type `text` using the configured human-like model.

        Returns a summary dictionary with `stopped`, `chars_typed`, `mistakes`,
        and `corrections`.
        """
        self.corrector.reset()
        total = len(text)
        index = 0
        in_word = False

        while index < total:
            if before_char_fn and not before_char_fn():
                return self._summary(stopped=True, chars_typed=index)

            ch = text[index]
            if not ch.isspace() and not in_word:
                self.rhythm.on_word_start()
                in_word = True
            elif ch.isspace():
                in_word = False

            word_len = _word_length_at(text, index) if not ch.isspace() else 0

            mistake = self.mistakes.maybe_generate(text, index)
            if mistake is not None and self.profile.correction_enabled:
                self.corrector.mistakes_generated += 1

                # Type the mistaken characters.
                for m_ch in mistake.typed_text:
                    if before_char_fn and not before_char_fn():
                        return self._summary(stopped=True, chars_typed=index)
                    backend.type_char(m_ch)
                    self.corrector.record_typed(1)
                    base_delay = self.speed.get_char_delay(index, total)
                    delay = self.rhythm.compute_delay(base_delay, m_ch, word_len)
                    if wait_fn(delay):
                        return self._summary(stopped=True, chars_typed=index)

                # Brief recognition pause before correcting.
                lo, hi = self.profile.correction_delay_ms
                if wait_fn(self.rng.uniform(lo, hi) / 1000.0):
                    return self._summary(stopped=True, chars_typed=index)

                # Safely backspace only within session_chars_typed.
                plan = self.corrector.plan_correction(mistake)
                for _ in range(plan.backspaces):
                    if before_char_fn and not before_char_fn():
                        return self._summary(stopped=True, chars_typed=index)
                    backend.press_backspace(1)
                    self.corrector.record_backspaces(1)
                    if wait_fn(max(0.02, self.speed.get_char_delay(index, total) * 0.55)):
                        return self._summary(stopped=True, chars_typed=index)

                # Retype the intended text accurately.
                for r_ch in plan.retype_text:
                    if before_char_fn and not before_char_fn():
                        return self._summary(stopped=True, chars_typed=index)
                    backend.type_char(r_ch)
                    self.corrector.record_typed(1)
                    base_delay = self.speed.get_char_delay(index, total)
                    delay = self.rhythm.compute_delay(base_delay, r_ch, word_len)
                    if wait_fn(delay):
                        return self._summary(stopped=True, chars_typed=index)

                self.corrector.mistakes_corrected += 1
                index += mistake.source_chars_consumed
                if on_progress:
                    on_progress(
                        index,
                        total,
                        self.corrector.mistakes_generated,
                        self.corrector.mistakes_corrected,
                    )
                continue

            # Normal character typing.
            backend.type_char(ch)
            self.corrector.record_typed(1)
            index += 1

            if on_progress:
                on_progress(
                    index,
                    total,
                    self.corrector.mistakes_generated,
                    self.corrector.mistakes_corrected,
                )

            if index < total:
                base_delay = self.speed.get_char_delay(index, total)
                delay = self.rhythm.compute_delay(base_delay, ch, word_len)
                next_ch = text[index] if index < total else None
                delay += self.pauses.get_post_char_pause(ch, next_ch)
                if wait_fn(delay):
                    return self._summary(stopped=True, chars_typed=index)

        return self._summary(stopped=False, chars_typed=index)

    def _summary(self, *, stopped: bool, chars_typed: int) -> dict[str, Any]:
        return {
            "stopped": stopped,
            "chars_typed": chars_typed,
            "mistakes": self.corrector.mistakes_generated,
            "corrections": self.corrector.mistakes_corrected,
        }
