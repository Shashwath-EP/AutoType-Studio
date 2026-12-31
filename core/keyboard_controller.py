"""Keyboard input abstraction supporting PyAutoGUI, Win32 SendInput, and mocking."""

from __future__ import annotations

import time
from typing import Protocol

from core.unicode_input import is_windows, send_unicode_char
from utils.logger import get_logger

logger = get_logger(__name__)


class KeyboardBackend(Protocol):
    """Protocol for injectable keyboard backends (used for unit testing)."""

    def type_char(self, char: str) -> None: ...
    def press_backspace(self, count: int = 1) -> None: ...
    def paste_text(self, text: str) -> None: ...


class SystemKeyboardController:
    """Real Windows keyboard controller using PyAutoGUI and SendInput fallback."""

    def __init__(self, unicode_fallback: bool = True) -> None:
        self.unicode_fallback = unicode_fallback
        self._pyautogui = None

    def _get_pyautogui(self):
        if self._pyautogui is None:
            import pyautogui  # type: ignore[import-untyped]

            pyautogui.PAUSE = 0
            pyautogui.FAILSAFE = False
            self._pyautogui = pyautogui
        return self._pyautogui

    def type_char(self, char: str) -> None:
        """Type a single character, routing special keys and Unicode appropriately."""
        if not char:
            return
        pyautogui = self._get_pyautogui()

        if char == "\n":
            pyautogui.press("enter")
            return
        if char == "\t":
            pyautogui.press("tab")
            return

        if ord(char) > 127 or char == "\u00a0":
            if self.unicode_fallback and is_windows() and send_unicode_char(char):
                return
            logger.warning("Unicode character U+%04X could not be typed via SendInput.", ord(char))
            return

        if 32 <= ord(char) <= 126:
            pyautogui.write(char, interval=0)
            return

        # Control character outside \n and \t: skip safely.
        logger.warning("Skipped unsupported control character U+%04X.", ord(char))

    def press_backspace(self, count: int = 1) -> None:
        """Press backspace `count` times."""
        if count <= 0:
            return
        pyautogui = self._get_pyautogui()
        for _ in range(count):
            pyautogui.press("backspace")

    def paste_text(self, text: str) -> None:
        """Insert text via clipboard (Ctrl+V), preserving previous clipboard content."""
        import pyperclip  # type: ignore[import-untyped]

        pyautogui = self._get_pyautogui()
        previous: str | None = None
        try:
            previous = pyperclip.paste()
        except Exception:
            previous = None

        try:
            pyperclip.copy(text)
            time.sleep(0.03)
            pyautogui.hotkey("ctrl", "v")
            time.sleep(0.08)
        finally:
            if previous is not None:
                try:
                    pyperclip.copy(previous)
                except Exception:
                    pass
