"""Windows target-window detection, identification, and focus protection."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class WindowInfo:
    """Lightweight description of a desktop window."""

    hwnd: int
    title: str


class WindowManager:
    """Wraps PyWin32 for active-window detection and focus guard checks."""

    def __init__(self, win32gui_mod: Any | None = None) -> None:
        self._win32gui = win32gui_mod
        if self._win32gui is None and sys.platform == "win32":
            try:
                import win32gui  # type: ignore[import-untyped]

                self._win32gui = win32gui
            except ImportError:
                self._win32gui = None

    @property
    def available(self) -> bool:
        return self._win32gui is not None

    def get_active_window(self) -> WindowInfo | None:
        """Return the currently focused foreground window, if available."""
        if not self.available:
            return None
        try:
            hwnd = int(self._win32gui.GetForegroundWindow())
            if not hwnd:
                return None
            title = str(self._win32gui.GetWindowText(hwnd) or "").strip()
            return WindowInfo(hwnd=hwnd, title=title or "(Untitled Window)")
        except Exception:
            return None

    def list_open_windows(self) -> list[WindowInfo]:
        """Enumerate visible top-level windows with non-empty titles."""
        if not self.available:
            return []
        windows: list[WindowInfo] = []

        def _enum_cb(hwnd: int, _extra: Any) -> bool:
            try:
                if self._win32gui.IsWindowVisible(hwnd):
                    title = str(self._win32gui.GetWindowText(hwnd) or "").strip()
                    if title:
                        windows.append(WindowInfo(hwnd=int(hwnd), title=title))
            except Exception:
                pass
            return True

        try:
            self._win32gui.EnumWindows(_enum_cb, None)
        except Exception:
            return []
        return sorted(windows, key=lambda w: w.title.lower())

    def is_window_valid(self, hwnd: int | None) -> bool:
        """Return True if the target window handle still exists."""
        if not self.available or not hwnd:
            return True
        try:
            return bool(self._win32gui.IsWindow(hwnd))
        except Exception:
            return False

    def is_window_focused(self, hwnd: int | None) -> bool:
        """Return True if the given window handle is currently foregrounded."""
        if not self.available or not hwnd:
            return True
        try:
            return int(self._win32gui.GetForegroundWindow()) == int(hwnd)
        except Exception:
            return False

    def focus_window(self, hwnd: int) -> bool:
        """Attempt to bring the target window to the foreground."""
        if not self.available or not hwnd:
            return False
        try:
            self._win32gui.SetForegroundWindow(hwnd)
            return True
        except Exception:
            return False
