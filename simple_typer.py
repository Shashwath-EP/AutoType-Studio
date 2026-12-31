"""HumanType Studio — Reliable, minimal desktop auto-typing app with human mistakes & rewrites.

Workflow:
  1. Paste or enter your text.
  2. Click inside the app/field where you want it typed.
  3. Press F6 right there, OR click "Start Typing" (auto-refocuses the target window).
  Press F8 or click "Stop" anytime to cancel immediately.
"""

from __future__ import annotations

import threading
import time
from tkinter import filedialog, messagebox

import customtkinter as ctk  # type: ignore[import-untyped]

from core.human_typing_engine import HumanTypingEngine
from core.keyboard_controller import SystemKeyboardController
from core.text_processor import TextProcessor
from core.typing_profile import TypingProfile
from core.window_manager import WindowManager
from utils.file_handler import get_clipboard_text, import_text_file
from utils.hotkey_manager import HotkeyManager

MISTAKE_LEVELS = {
    "Off": (False, 0.0),
    "Light": (True, 0.03),
    "Natural": (True, 0.06),
    "Heavy": (True, 0.10),
}


class HumanTypeApp(ctk.CTk):
    """Polished, always-on-top human-like auto-typer."""

    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("HumanType")
        self.geometry("490x520")
        self.minsize(420, 440)
        self.configure(fg_color="#0F172A")
        self.attributes("-topmost", True)

        self.keyboard = SystemKeyboardController(unicode_fallback=True)
        self.windows = WindowManager()
        self._stop_event = threading.Event()
        self._worker: threading.Thread | None = None
        self._last_target_hwnd: int | None = None
        self._topmost = True

        self._build_ui()
        self._update_counts()

        self.hotkeys = HotkeyManager(
            {
                "start": lambda: self.after(0, lambda: self.start_typing(refocus=False)),
                "stop": lambda: self.after(0, self.stop_typing),
            }
        )
        self.hotkeys.start({"start": "f6", "stop": "f8"})

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(250, self._track_active_window)

    def _build_ui(self) -> None:
        # Header bar
        header = ctk.CTkFrame(self, fg_color="#1E293B", corner_radius=0, height=54)
        header.pack(fill="x")

        ctk.CTkLabel(
            header,
            text="HumanType",
            font=("Segoe UI", 18, "bold"),
            text_color="#F8FAFC",
        ).pack(side="left", padx=16, pady=12)

        self.status_pill = ctk.CTkLabel(
            header,
            text="  READY  ",
            font=("Segoe UI", 11, "bold"),
            fg_color="#334155",
            text_color="#E2E8F0",
            corner_radius=12,
            height=24,
        )
        self.status_pill.pack(side="left", padx=6)

        self.pin_var = ctk.BooleanVar(value=True)
        ctk.CTkSwitch(
            header,
            text="Pin",
            variable=self.pin_var,
            width=64,
            font=("Segoe UI", 11),
            progress_color="#10B981",
            command=self._toggle_pin,
        ).pack(side="right", padx=14)

        # Target indicator card
        target_card = ctk.CTkFrame(self, fg_color="#1E293B", corner_radius=10)
        target_card.pack(fill="x", padx=14, pady=(12, 8))

        self.target_label = ctk.CTkLabel(
            target_card,
            text="Target: Click inside any app or text field first",
            font=("Segoe UI", 12, "bold"),
            text_color="#CBD5E1",
            anchor="w",
        )
        self.target_label.pack(fill="x", padx=12, pady=8)

        # Editor toolbar
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=14, pady=(2, 4))

        ctk.CTkButton(
            toolbar,
            text="Paste",
            width=68,
            height=28,
            fg_color="#334155",
            hover_color="#475569",
            command=self._paste_clipboard,
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            toolbar,
            text="Import",
            width=72,
            height=28,
            fg_color="#334155",
            hover_color="#475569",
            command=self._import_file,
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            toolbar,
            text="Clear",
            width=64,
            height=28,
            fg_color="#334155",
            hover_color="#475569",
            command=self._clear_text,
        ).pack(side="left")

        self.counts_label = ctk.CTkLabel(
            toolbar,
            text="0 words  |  0 chars",
            font=("Segoe UI", 11),
            text_color="#94A3B8",
        )
        self.counts_label.pack(side="right")

        # Main text input box
        self.textbox = ctk.CTkTextbox(
            self,
            font=("Consolas", 12),
            fg_color="#0B1120",
            border_color="#334155",
            border_width=1,
            corner_radius=10,
            wrap="word",
        )
        self.textbox.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        self.textbox.bind("<KeyRelease>", lambda _e: self._update_counts())

        # Settings card
        controls = ctk.CTkFrame(self, fg_color="#1E293B", corner_radius=10)
        controls.pack(fill="x", padx=14, pady=(0, 10))

        speed_row = ctk.CTkFrame(controls, fg_color="transparent")
        speed_row.pack(fill="x", padx=12, pady=(10, 2))
        ctk.CTkLabel(speed_row, text="Typing Speed", font=("Segoe UI", 12), text_color="#CBD5E1").pack(
            side="left"
        )
        self.wpm_var = ctk.IntVar(value=65)
        self.wpm_lbl = ctk.CTkLabel(
            speed_row, text="65 WPM", font=("Segoe UI", 12, "bold"), text_color="#F8FAFC"
        )
        self.wpm_lbl.pack(side="right")
        ctk.CTkSlider(
            controls,
            from_=20,
            to=160,
            number_of_steps=140,
            variable=self.wpm_var,
            button_color="#10B981",
            progress_color="#10B981",
            command=lambda v: self.wpm_lbl.configure(text=f"{int(round(v))} WPM"),
        ).pack(fill="x", padx=12, pady=(0, 8))

        mistake_row = ctk.CTkFrame(controls, fg_color="transparent")
        mistake_row.pack(fill="x", padx=12, pady=(0, 10))
        ctk.CTkLabel(
            mistake_row, text="Human Mistakes", font=("Segoe UI", 12), text_color="#CBD5E1"
        ).pack(side="left")
        self.mistake_var = ctk.StringVar(value="Natural")
        ctk.CTkSegmentedButton(
            mistake_row,
            values=list(MISTAKE_LEVELS.keys()),
            variable=self.mistake_var,
            selected_color="#10B981",
            selected_hover_color="#059669",
        ).pack(side="right")

        # Primary action buttons
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=14, pady=(0, 6))

        self.start_btn = ctk.CTkButton(
            actions,
            text="Start Typing  (F6)",
            height=44,
            corner_radius=10,
            fg_color="#10B981",
            hover_color="#059669",
            font=("Segoe UI", 14, "bold"),
            command=lambda: self.start_typing(refocus=True),
        )
        self.start_btn.pack(side="left", expand=True, fill="x", padx=(0, 8))

        self.stop_btn = ctk.CTkButton(
            actions,
            text="Stop  (F8)",
            height=44,
            width=112,
            corner_radius=10,
            fg_color="#EF4444",
            hover_color="#DC2626",
            state="disabled",
            font=("Segoe UI", 13, "bold"),
            command=self.stop_typing,
        )
        self.stop_btn.pack(side="right")

        # Progress bar & footer status
        self.progress = ctk.CTkProgressBar(self, progress_color="#10B981", height=6)
        self.progress.set(0)
        self.progress.pack(fill="x", padx=14, pady=(2, 4))

        self.footer_label = ctk.CTkLabel(
            self,
            text="Click where you want text typed, then press Start or F6.",
            font=("Segoe UI", 11),
            text_color="#94A3B8",
            anchor="w",
        )
        self.footer_label.pack(fill="x", padx=14, pady=(0, 10))

    def _toggle_pin(self) -> None:
        self._topmost = bool(self.pin_var.get())
        self.attributes("-topmost", self._topmost)

    def _set_status(self, pill: str, color: str, footer: str) -> None:
        self.status_pill.configure(text=f"  {pill}  ", fg_color=color)
        self.footer_label.configure(text=footer)

    def _update_counts(self) -> None:
        stats = TextProcessor.analyze(self.textbox.get("1.0", "end-1c"))
        self.counts_label.configure(text=f"{stats.words} words  |  {stats.characters} chars")

    def _paste_clipboard(self) -> None:
        text = get_clipboard_text()
        if text:
            self.textbox.insert("insert", text)
            self._update_counts()

    def _import_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Import Text File",
            filetypes=[
                ("Supported", "*.txt *.md *.markdown *.docx"),
                ("Text Files", "*.txt"),
                ("Word Documents", "*.docx"),
            ],
        )
        if not path:
            return
        try:
            content = import_text_file(path)
            self.textbox.delete("1.0", "end")
            self.textbox.insert("1.0", content)
            self._update_counts()
        except Exception as exc:
            messagebox.showerror("Import Error", str(exc))

    def _clear_text(self) -> None:
        self.textbox.delete("1.0", "end")
        self.progress.set(0)
        self._update_counts()

    def _track_active_window(self) -> None:
        if not (self._worker and self._worker.is_alive()):
            try:
                active = self.windows.get_active_window()
                if active and active.hwnd != self.winfo_id() and active.title != "HumanType":
                    self._last_target_hwnd = active.hwnd
                    short = active.title if len(active.title) <= 38 else active.title[:35] + "..."
                    self.target_label.configure(text=f"Target: {short}", text_color="#6EE7B7")
            except Exception:
                pass
        self.after(250, self._track_active_window)

    def start_typing(self, *, refocus: bool = True) -> None:
        if self._worker and self._worker.is_alive():
            return
        text = TextProcessor.normalize(self.textbox.get("1.0", "end-1c"))
        if not text:
            self._set_status("EMPTY", "#D97706", "Paste or enter some text first.")
            return

        if refocus and self._last_target_hwnd is None:
            self._set_status(
                "NO TARGET",
                "#D97706",
                "Click inside your target text field first, then click Start or press F6.",
            )
            return

        mistake_enabled, mistake_rate = MISTAKE_LEVELS.get(self.mistake_var.get(), (True, 0.06))
        profile = TypingProfile(
            name="HumanType",
            wpm=float(self.wpm_var.get()),
            timing_variation_enabled=True,
            timing_variation_intensity=0.32,
            word_rhythm_enabled=True,
            comma_pause_ms=(90, 200),
            sentence_pause_ms=(240, 480),
            paragraph_pause_ms=(450, 900),
            thinking_pause_enabled=True,
            thinking_pause_frequency=0.07,
            thinking_pause_ms=(350, 850),
            thinking_pause_boundary="sentence",
            burst_enabled=True,
            burst_frequency=0.14,
            burst_speed_multiplier=1.22,
            burst_length_words=(3, 7),
            mistake_enabled=mistake_enabled,
            mistake_rate=mistake_rate,
            correction_enabled=True,
            correction_delay_ms=(130, 320),
            speed_drift_enabled=True,
            initial_speed_factor=0.92,
            drift_amplitude=0.1,
        )

        self._stop_event.clear()
        self.progress.set(0)
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self._set_status("TYPING", "#059669", "Typing naturally... press F8 or Stop to cancel.")

        self._worker = threading.Thread(
            target=self._run_worker,
            args=(text, profile, refocus),
            daemon=True,
        )
        self._worker.start()

    def stop_typing(self) -> None:
        self._stop_event.set()
        self.after(0, lambda: self._set_status("STOPPED", "#DC2626", "Stopped by user."))

    def _run_worker(self, text: str, profile: TypingProfile, refocus: bool) -> None:
        try:
            if refocus and self._last_target_hwnd is not None:
                if not self.windows.is_window_valid(self._last_target_hwnd):
                    self._finish("NO TARGET", "#D97706", "Target window was closed.")
                    return
                self.windows.focus_window(self._last_target_hwnd)
                if self._stop_event.wait(0.22):
                    self._finish("STOPPED", "#DC2626", "Stopped by user.")
                    return
            else:
                time.sleep(0.08)

            engine = HumanTypingEngine(profile, mode="human")

            def _on_progress(typed: int, total: int, _m: int, fixed: int) -> None:
                pct = typed / max(1, total)
                self.after(
                    0,
                    lambda: (
                        self.progress.set(pct),
                        self.footer_label.configure(
                            text=f"Typing {typed}/{total} chars  |  Mistakes rewritten: {fixed}"
                        ),
                    ),
                )

            res = engine.execute(
                text,
                self.keyboard,
                wait_fn=lambda s: self._stop_event.wait(max(0.0, s)),
                on_progress=_on_progress,
            )

            if res["stopped"]:
                self._finish("STOPPED", "#DC2626", "Stopped by user.")
            else:
                self._finish(
                    "DONE",
                    "#10B981",
                    f"Finished! Rewrote {res['corrections']} human-like mistake(s).",
                )
        except Exception as exc:
            self._finish("ERROR", "#DC2626", f"Error: {exc}")

    def _finish(self, pill: str, color: str, footer: str) -> None:
        def _apply() -> None:
            self._set_status(pill, color, footer)
            self.start_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")

        self.after(0, _apply)

    def _on_close(self) -> None:
        self._stop_event.set()
        self.hotkeys.stop()
        self.destroy()


if __name__ == "__main__":
    app = HumanTypeApp()
    app.mainloop()
