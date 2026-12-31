from core.window_manager import WindowManager


class FakeWin32Gui:
    def __init__(self, active: int = 100, valid: set[int] | None = None) -> None:
        self.active = active
        self.valid = valid or {100, 200}

    def GetForegroundWindow(self) -> int:
        return self.active

    def GetWindowText(self, hwnd: int) -> str:
        return f"Window {hwnd}"

    def IsWindow(self, hwnd: int) -> bool:
        return hwnd in self.valid

    def IsWindowVisible(self, hwnd: int) -> bool:
        return hwnd in self.valid

    def EnumWindows(self, cb, _extra) -> None:
        for h in sorted(self.valid):
            cb(h, None)


def test_window_focus_and_validity_checks():
    wm = WindowManager(win32gui_mod=FakeWin32Gui(active=100, valid={100, 200}))
    assert wm.is_window_focused(100)
    assert not wm.is_window_focused(200)
    assert wm.is_window_valid(200)
    assert not wm.is_window_valid(999)
    assert len(wm.list_open_windows()) == 2
