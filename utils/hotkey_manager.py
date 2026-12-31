"""Global keyboard shortcut listener using pynput."""

from __future__ import annotations

from collections.abc import Callable

from utils.logger import get_logger
from utils.validators import detect_hotkey_conflicts

logger = get_logger(__name__)


def _normalize_pynput_key(key_name: str) -> str:
    """Convert a friendly key string like 'f6' into pynput GlobalHotKeys format '<f6>'."""
    cleaned = key_name.strip().lower()
    if not cleaned:
        return ""
    if cleaned.startswith("<") and cleaned.endswith(">"):
        return cleaned
    if len(cleaned) > 1 and "+" not in cleaned:
        return f"<{cleaned}>"
    parts = [p.strip() for p in cleaned.split("+") if p.strip()]
    formatted = [f"<{p}>" if len(p) > 1 and not p.startswith("<") else p for p in parts]
    return "+".join(formatted)


class HotkeyManager:
    """Registers and manages global F6–F9 (or custom) shortcuts."""

    def __init__(self, callbacks: dict[str, Callable[[], None]]) -> None:
        self._callbacks = callbacks
        self._listener = None

    def start(self, bindings: dict[str, str]) -> list[tuple[str, str, str]]:
        """Start global hotkey listener. Returns any detected conflicts."""
        self.stop()
        conflicts = detect_hotkey_conflicts(bindings)

        hotkey_map: dict[str, Callable[[], None]] = {}
        for action, key_name in bindings.items():
            cb = self._callbacks.get(action)
            if cb is None:
                continue
            token = _normalize_pynput_key(key_name)
            if token and token not in hotkey_map:
                hotkey_map[token] = cb

        if not hotkey_map:
            return conflicts

        try:
            from pynput import keyboard  # type: ignore[import-untyped]

            self._listener = keyboard.GlobalHotKeys(hotkey_map)
            self._listener.daemon = True
            self._listener.start()
            logger.info("Global hotkeys registered: %s", list(hotkey_map.keys()))
        except Exception as exc:
            logger.warning("Global hotkeys unavailable: %s", exc)
            self._listener = None

        return conflicts

    def stop(self) -> None:
        """Stop the active global hotkey listener."""
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None
