"""Windows SendInput API wrapper for reliable Unicode character injection."""

from __future__ import annotations

import ctypes
import sys

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004

ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", ctypes.c_ushort),
        ("wScan", ctypes.c_ushort),
        ("dwFlags", ctypes.c_uint),
        ("time", ctypes.c_uint),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", ctypes.c_long),
        ("dy", ctypes.c_long),
        ("mouseData", ctypes.c_uint),
        ("dwFlags", ctypes.c_uint),
        ("time", ctypes.c_uint),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", ctypes.c_uint),
        ("wParamL", ctypes.c_ushort),
        ("wParamH", ctypes.c_ushort),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [
        ("ki", KEYBDINPUT),
        ("mi", MOUSEINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", ctypes.c_uint),
        ("union", _INPUT_UNION),
    ]


def is_windows() -> bool:
    """Return True when running on Windows."""
    return sys.platform == "win32"


def send_unicode_char(char: str) -> bool:
    """Send a single Unicode character (including surrogate pairs) via SendInput.

    Returns True on success, False if unavailable or SendInput fails.
    """
    if not is_windows() or not char:
        return False

    try:
        user32 = ctypes.windll.user32
        encoded = char.encode("utf-16-le")
        code_units = [
            int.from_bytes(encoded[i : i + 2], "little")
            for i in range(0, len(encoded), 2)
        ]

        events = []
        for unit in code_units:
            down = INPUT(
                type=INPUT_KEYBOARD,
                union=_INPUT_UNION(
                    ki=KEYBDINPUT(
                        wVk=0,
                        wScan=unit,
                        dwFlags=KEYEVENTF_UNICODE,
                        time=0,
                        dwExtraInfo=0,
                    )
                ),
            )
            up = INPUT(
                type=INPUT_KEYBOARD,
                union=_INPUT_UNION(
                    ki=KEYBDINPUT(
                        wVk=0,
                        wScan=unit,
                        dwFlags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP,
                        time=0,
                        dwExtraInfo=0,
                    )
                ),
            )
            events.append(down)
            events.append(up)

        arr = (INPUT * len(events))(*events)
        sent = user32.SendInput(len(events), ctypes.byref(arr), ctypes.sizeof(INPUT))
        return sent == len(events)
    except Exception:
        return False
