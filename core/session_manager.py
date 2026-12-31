"""Background session coordinator with interruptible waits and UI event queue."""

from __future__ import annotations

import queue
import threading
import time
from dataclasses import dataclass
from typing import Any

from core.keyboard_controller import KeyboardBackend, SystemKeyboardController
from core.state_manager import AppState, StateManager
from core.text_processor import TextProcessor
from core.typing_engine import TypingEngine
from core.typing_profile import TypingProfile
from core.window_manager import WindowManager
from utils.config_manager import ConfigManager
from utils.logger import get_logger

logger = get_logger(__name__)

SLEEP_SLICE_SECONDS = 0.02


@dataclass
class SessionEvent:
    """Thread-safe payload pushed from the worker thread to the UI main thread."""

    kind: str  # "state" | "countdown" | "progress" | "notice" | "error"
    data: dict[str, Any]


class SessionManager:
    """Runs typing sessions in a single background worker thread."""

    def __init__(
        self,
        config_manager: ConfigManager,
        window_manager: WindowManager | None = None,
        backend: KeyboardBackend | None = None,
    ) -> None:
        self.config = config_manager
        self.windows = window_manager or WindowManager()
        self.state_manager = StateManager()
        self.events: queue.Queue[SessionEvent] = queue.Queue()

        self._backend = backend
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()  # set = running, cleared = paused
        self._pause_event.set()
        self._worker: threading.Thread | None = None
        self._lock = threading.Lock()

        self._target_hwnd: int | None = None
        self._target_protection: bool = True

    def _get_backend(self) -> KeyboardBackend:
        if self._backend is None:
            fallback = bool(self.config.get("unicode_sendinput_fallback", True))
            self._backend = SystemKeyboardController(unicode_fallback=fallback)
        return self._backend

    @property
    def state(self) -> AppState:
        return self.state_manager.state

    def start(
        self,
        text: str,
        *,
        mode: str,
        profile: TypingProfile,
        countdown_seconds: int = 3,
        target_hwnd: int | None = None,
        target_protection: bool = True,
        rng_seed: int | None = None,
    ) -> bool:
        """Start a new typing session if none is currently active."""
        with self._lock:
            if self._worker is not None and self._worker.is_alive():
                return False

            if not text:
                self._emit("notice", {"message": "Enter or import text before starting."})
                return False

            self._stop_event.clear()
            self._pause_event.set()
            self._target_hwnd = target_hwnd
            self._target_protection = target_protection

            self._worker = threading.Thread(
                target=self._run_worker,
                args=(text, mode, profile, countdown_seconds, rng_seed),
                daemon=True,
            )
            self._worker.start()
            return True

    def pause(self) -> None:
        """Pause the currently running session."""
        if self.state_manager.state in {AppState.TYPING, AppState.COUNTDOWN}:
            self._pause_event.clear()
            self.state_manager.transition(AppState.PAUSED)
            self._emit("state", {"state": AppState.PAUSED.value})

    def resume(self) -> None:
        """Resume a paused session."""
        if self.state_manager.state == AppState.PAUSED:
            if self._target_hwnd and not self.windows.is_window_valid(self._target_hwnd):
                self._emit("error", {"message": "Target window is no longer open."})
                self.stop()
                return
            self._pause_event.set()
            self.state_manager.transition(AppState.TYPING)
            self._emit("state", {"state": AppState.TYPING.value})

    def stop(self) -> None:
        """Immediately signal emergency stop (< 200 ms response)."""
        self._stop_event.set()
        self._pause_event.set()
        if self.state_manager.is_active():
            self.state_manager.transition(AppState.STOPPED)
            self._emit("state", {"state": AppState.STOPPED.value})

    def _emit(self, kind: str, data: dict[str, Any]) -> None:
        self.events.put(SessionEvent(kind=kind, data=data))

    def _interruptible_wait(self, seconds: float) -> bool:
        """Wait for `seconds` while remaining responsive to stop and pause.

        Returns True if stop was requested.
        """
        remaining = max(0.0, seconds)
        while remaining > 0:
            if self._stop_event.is_set():
                return True
            if not self._pause_event.is_set():
                while not self._pause_event.is_set():
                    if self._stop_event.wait(SLEEP_SLICE_SECONDS):
                        return True
                continue
            slice_len = min(SLEEP_SLICE_SECONDS, remaining)
            if self._stop_event.wait(slice_len):
                return True
            remaining -= slice_len
        return self._stop_event.is_set()

    def _before_char(self) -> bool:
        """Verify stop/pause state and target-window focus before each keystroke."""
        if self._stop_event.is_set():
            return False

        if not self._pause_event.is_set():
            while not self._pause_event.is_set():
                if self._stop_event.wait(SLEEP_SLICE_SECONDS):
                    return False

        if self._target_protection and self._target_hwnd is not None:
            if not self.windows.is_window_valid(self._target_hwnd):
                self._emit("error", {"message": "Target window was closed. Session stopped."})
                self._stop_event.set()
                return False
            if not self.windows.is_window_focused(self._target_hwnd):
                self.pause()
                self._emit(
                    "notice",
                    {"message": "Paused automatically: target window lost focus."},
                )
                while not self._pause_event.is_set():
                    if self._stop_event.wait(SLEEP_SLICE_SECONDS):
                        return False
        return True

    def _run_worker(
        self,
        text: str,
        mode: str,
        profile: TypingProfile,
        countdown_seconds: int,
        rng_seed: int | None,
    ) -> None:
        normalized = TextProcessor.normalize(text)
        total_chars = len(normalized)
        total_words = TextProcessor.analyze(normalized).words
        start_time = time.monotonic()
        chars_typed = 0
        mistakes = 0
        corrections = 0

        try:
            if countdown_seconds > 0:
                self.state_manager.transition(AppState.COUNTDOWN)
                self._emit("state", {"state": AppState.COUNTDOWN.value})
                for remaining in range(countdown_seconds, 0, -1):
                    self._emit("countdown", {"seconds": remaining})
                    if self._interruptible_wait(1.0):
                        self._finalize(AppState.STOPPED, mode, profile.name, total_chars, 0, 0, 0, 0)
                        return

            if self._stop_event.is_set():
                self._finalize(AppState.STOPPED, mode, profile.name, total_chars, 0, 0, 0, 0)
                return

            # If no explicit target was chosen, capture the window currently in focus.
            if self._target_protection and self._target_hwnd is None:
                active = self.windows.get_active_window()
                if active is not None:
                    self._target_hwnd = active.hwnd
                    self._emit("notice", {"message": f"Target locked: {active.title}"})

            self.state_manager.transition(AppState.TYPING)
            self._emit("state", {"state": AppState.TYPING.value})
            start_time = time.monotonic()

            last_ui_push = 0.0

            def _on_progress(typed: int, total: int, m: int, c: int) -> None:
                nonlocal chars_typed, mistakes, corrections, last_ui_push
                chars_typed = typed
                mistakes = m
                corrections = c
                now = time.monotonic()
                if typed >= total or (now - last_ui_push) >= 0.06:
                    last_ui_push = now
                    elapsed = max(0.001, now - start_time)
                    effective_wpm = (typed / 5.0) / (elapsed / 60.0) if elapsed > 0.1 else profile.wpm
                    remaining_chars = max(0, total - typed)
                    est_remaining = (
                        remaining_chars / (typed / elapsed) if typed > 5 else
                        TextProcessor.estimate_duration_seconds(" " * remaining_chars, profile.wpm)
                    )
                    words_done = min(total_words, int(round((typed / max(1, total)) * total_words)))
                    self._emit(
                        "progress",
                        {
                            "chars_typed": typed,
                            "total_chars": total,
                            "words_processed": words_done,
                            "total_words": total_words,
                            "elapsed_seconds": elapsed,
                            "estimated_remaining_seconds": est_remaining,
                            "effective_wpm": effective_wpm,
                            "mistakes": m,
                            "corrections": c,
                        },
                    )

            engine = TypingEngine(self._get_backend())
            result = engine.run(
                normalized,
                mode=mode,
                profile=profile,
                wait_fn=self._interruptible_wait,
                on_progress=_on_progress,
                before_char_fn=self._before_char,
                rng_seed=rng_seed,
            )

            elapsed = time.monotonic() - start_time
            final_state = AppState.STOPPED if result["stopped"] else AppState.COMPLETED
            self._finalize(
                final_state,
                mode,
                profile.name,
                total_chars,
                result["chars_typed"],
                elapsed,
                result["mistakes"],
                result["corrections"],
            )
        except Exception as exc:
            logger.exception("Typing session error: %s", exc)
            self.state_manager.transition(AppState.ERROR, error_message=str(exc))
            self._emit("error", {"message": f"Typing error: {exc}"})
            self._emit("state", {"state": AppState.ERROR.value})

    def _finalize(
        self,
        state: AppState,
        mode: str,
        profile_name: str,
        total_chars: int,
        typed_chars: int,
        elapsed: float,
        mistakes: int,
        corrections: int,
    ) -> None:
        self.state_manager.transition(state)
        effective_wpm = (typed_chars / 5.0) / (elapsed / 60.0) if elapsed > 0.1 else 0.0
        self._emit("state", {"state": state.value})
        self.config.record_session_history(
            mode=mode,
            profile_name=profile_name,
            total_chars=total_chars,
            typed_chars=typed_chars,
            elapsed_seconds=elapsed,
            effective_wpm=effective_wpm,
            mistakes=mistakes,
            corrections=corrections,
            status=state.value,
        )
