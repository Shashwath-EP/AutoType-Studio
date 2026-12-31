"""Thread-safe finite state machine for AutoType Studio sessions."""

from __future__ import annotations

import threading
from enum import Enum


class AppState(str, Enum):
    """Supported application typing session states."""

    IDLE = "IDLE"
    COUNTDOWN = "COUNTDOWN"
    TYPING = "TYPING"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    STOPPED = "STOPPED"
    ERROR = "ERROR"


VALID_TRANSITIONS: dict[AppState, set[AppState]] = {
    AppState.IDLE: {AppState.COUNTDOWN, AppState.TYPING, AppState.ERROR},
    AppState.COUNTDOWN: {AppState.TYPING, AppState.PAUSED, AppState.STOPPED, AppState.ERROR},
    AppState.TYPING: {AppState.PAUSED, AppState.COMPLETED, AppState.STOPPED, AppState.ERROR},
    AppState.PAUSED: {AppState.TYPING, AppState.COUNTDOWN, AppState.STOPPED, AppState.ERROR},
    AppState.COMPLETED: {AppState.IDLE, AppState.COUNTDOWN, AppState.TYPING},
    AppState.STOPPED: {AppState.IDLE, AppState.COUNTDOWN, AppState.TYPING},
    AppState.ERROR: {AppState.IDLE, AppState.COUNTDOWN, AppState.TYPING},
}


class StateManager:
    """Thread-safe state machine with strict transition validation."""

    def __init__(self, initial: AppState = AppState.IDLE) -> None:
        self._state = initial
        self._lock = threading.Lock()
        self._error_message: str | None = None

    @property
    def state(self) -> AppState:
        with self._lock:
            return self._state

    @property
    def error_message(self) -> str | None:
        with self._lock:
            return self._error_message

    def is_active(self) -> bool:
        """Return True while a session is running, paused, or counting down."""
        with self._lock:
            return self._state in {AppState.COUNTDOWN, AppState.TYPING, AppState.PAUSED}

    def transition(self, new_state: AppState, error_message: str | None = None) -> bool:
        """Attempt to transition to `new_state`. Returns True if transition succeeded."""
        with self._lock:
            if new_state == self._state:
                return True
            allowed = VALID_TRANSITIONS.get(self._state, set())
            if new_state not in allowed:
                return False
            self._state = new_state
            self._error_message = error_message if new_state == AppState.ERROR else None
            return True

    def reset(self) -> None:
        """Force reset back to IDLE."""
        with self._lock:
            self._state = AppState.IDLE
            self._error_message = None
