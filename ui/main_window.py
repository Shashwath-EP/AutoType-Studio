"""Main CustomTkinter dashboard window for AutoType Studio."""

from __future__ import annotations

import queue
from tkinter import filedialog, messagebox

import customtkinter as ctk  # type: ignore[import-untyped]

from core.session_manager import SessionManager
from core.state_manager import AppState
from core.text_processor import TextProcessor
from core.typing_profile import TypingProfile
from core.window_manager import WindowInfo, WindowManager
from ui.components import StatusBadge
from ui.profile_manager import ProfileManagerDialog
from ui.settings_window import SettingsWindow
from ui.statistics_panel import StatisticsPanel
from ui.theme import FONT_FAMILY, MONO_FONT, PALETTE
from utils.config_manager import ConfigManager
from utils.file_handler import get_clipboard_text, import_text_file
from utils.hotkey_manager import HotkeyManager
from utils.logger import get_logger

logger = get_logger(__name__)

MODE_LABELS = {
    "Standard Typing": "standard",
    "Natural Typing": "natural",
    "Human Simulation": "human",
    "Instant Insertion": "instant",
}
MODE_CODES = {v: k for k, v in MODE_LABELS.items()}


class MainWindow(ctk.CTk):
    """Primary desktop window for AutoType Studio."""

    def __init__(self) -> None:
        super().__init__()
        self.config = ConfigManager()
        self.window_manager = WindowManager()
        self.session = SessionManager(self.config, window_manager=self.window_manager)
        self._window_map: dict[str, int] = {}
        self._is_hidden = False

        theme = str(self.config.get("theme", "dark"))
        ctk.set_appearance_mode(theme)
        ctk.set_default_color_theme("blue")

        self.title("AutoType Studio — Human-Like Automatic Typing")
        self.geometry(str(self.config.get("window_geometry", "1160x780")))
        self.minsize(920, 640)

        self._build_layout()
        self._refresh_window_list()
        self._update_text_counts()

        self.hotkeys = HotkeyManager(
            {
                "start_resume": lambda: self.after(0, self._on_hotkey_start_resume),
                "pause": lambda: self.after(0, self._on_pause),
                "stop": lambda: self.after(0, self._on_stop),
                "toggle_window": lambda: self.after(0, self._toggle_visibility),
            }
        )
        self._register_hotkeys()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(60, self._poll_events)

    def _build_layout(self) -> None:
        # Top header bar
        header = ctk.CTkFrame(self, fg_color=PALETTE["bg_card"], corner_radius=0, height=58)
        header.pack(fill="x", padx=0, pady=0)

        ctk.CTkLabel(
            header,
            text="AutoType Studio",
            font=(FONT_FAMILY, 20, "bold"),
        ).pack(side="left", padx=18, pady=12)

        self.status_badge = StatusBadge(header, initial_state="IDLE")
        self.status_badge.pack(side="left", padx=10)

        self.theme_var = ctk.StringVar(value=str(self.config.get("theme", "dark")).title())
        ctk.CTkSegmentedButton(
            header,
            values=["Dark", "Light"],
            variable=self.theme_var,
            command=self._on_theme_change,
            width=120,
        ).pack(side="right", padx=18)

        ctk.CTkButton(
            header,
            text="Advanced Settings",
            width=140,
            command=self._open_settings,
        ).pack(side="right", padx=6)

        # Body grid (left editor + right controls)
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=14, pady=12)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        # Left column: text editor + toolbar
        editor_card = ctk.CTkFrame(body, fg_color=PALETTE["bg_card"], corner_radius=10)
        editor_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=0)

        toolbar = ctk.CTkFrame(editor_card, fg_color="transparent")
        toolbar.pack(fill="x", padx=12, pady=(10, 6))

        ctk.CTkButton(toolbar, text="Import File (.txt/.md/.docx)", command=self._import_file).pack(
            side="left", padx=(0, 6)
        )
        ctk.CTkButton(toolbar, text="Paste Clipboard", width=120, command=self._paste_clipboard).pack(
            side="left", padx=6
        )
        ctk.CTkButton(
            toolbar,
            text="Clear",
            width=70,
            fg_color="#4B5563",
            command=self._clear_text,
        ).pack(side="left", padx=6)

        self.counts_label = ctk.CTkLabel(
            toolbar,
            text="0 chars | 0 words | 0 sentences | 0 paragraphs",
            font=(FONT_FAMILY, 11),
            text_color=PALETTE["muted"],
        )
        self.counts_label.pack(side="right")

        self.textbox = ctk.CTkTextbox(editor_card, font=(MONO_FONT, 13), wrap="word")
        self.textbox.pack(fill="both", expand=True, padx=12, pady=(4, 10))
        self.textbox.bind("<KeyRelease>", lambda _e: self._update_text_counts())

        self.notice_label = ctk.CTkLabel(
            editor_card,
            text="Shortcuts: F6 Start/Resume  |  F7 Pause  |  F8 Emergency Stop  |  F9 Show/Hide",
            font=(FONT_FAMILY, 11),
            text_color=PALETTE["muted"],
        )
        self.notice_label.pack(anchor="w", padx=14, pady=(0, 8))

        # Right column: controls
        controls = ctk.CTkFrame(body, fg_color=PALETTE["bg_card"], corner_radius=10)
        controls.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=0)

        ctk.CTkLabel(controls, text="Typing Mode", font=(FONT_FAMILY, 12, "bold")).pack(
            anchor="w", padx=14, pady=(12, 2)
        )
        initial_mode_code = str(self.config.get("typing_mode", "natural"))
        self.mode_var = ctk.StringVar(value=MODE_CODES.get(initial_mode_code, "Natural Typing"))
        ctk.CTkOptionMenu(
            controls,
            values=list(MODE_LABELS.keys()),
            variable=self.mode_var,
            command=self._on_mode_change,
        ).pack(fill="x", padx=14, pady=(0, 8))

        ctk.CTkLabel(controls, text="Typing Profile", font=(FONT_FAMILY, 12, "bold")).pack(
            anchor="w", padx=14, pady=(6, 2)
        )
        profile_row = ctk.CTkFrame(controls, fg_color="transparent")
        profile_row.pack(fill="x", padx=14, pady=(0, 8))
        active_profile = str(self.config.get("active_profile", "Average Typist"))
        if active_profile not in self.config.profiles:
            active_profile = next(iter(self.config.profiles.keys()), "Average Typist")
        self.profile_var = ctk.StringVar(value=active_profile)
        self.profile_menu = ctk.CTkOptionMenu(
            profile_row,
            values=list(self.config.profiles.keys()),
            variable=self.profile_var,
            command=self._on_profile_change,
        )
        self.profile_menu.pack(side="left", expand=True, fill="x", padx=(0, 6))
        ctk.CTkButton(profile_row, text="Manage", width=68, command=self._open_profiles).pack(
            side="right"
        )

        # WPM slider
        wpm_row = ctk.CTkFrame(controls, fg_color="transparent")
        wpm_row.pack(fill="x", padx=14, pady=(6, 0))
        ctk.CTkLabel(wpm_row, text="Typing Speed (WPM)", font=(FONT_FAMILY, 12, "bold")).pack(
            side="left"
        )
        self.wpm_var = ctk.DoubleVar(value=float(self.config.get("wpm", 65)))
        self.wpm_value_lbl = ctk.CTkLabel(
            wpm_row, text=f"{int(self.wpm_var.get())} WPM", font=(FONT_FAMILY, 12, "bold")
        )
        self.wpm_value_lbl.pack(side="right")
        ctk.CTkSlider(
            controls, from_=10, to=200, number_of_steps=190, variable=self.wpm_var, command=self._on_wpm_change
        ).pack(fill="x", padx=14, pady=(2, 8))

        # Countdown
        cd_row = ctk.CTkFrame(controls, fg_color="transparent")
        cd_row.pack(fill="x", padx=14, pady=(4, 0))
        ctk.CTkLabel(cd_row, text="Start Countdown", font=(FONT_FAMILY, 12, "bold")).pack(
            side="left"
        )
        self.countdown_var = ctk.IntVar(value=int(self.config.get("countdown_seconds", 3)))
        self.cd_value_lbl = ctk.CTkLabel(
            cd_row, text=f"{self.countdown_var.get()} s", font=(FONT_FAMILY, 12, "bold")
        )
        self.cd_value_lbl.pack(side="right")
        ctk.CTkSlider(
            controls,
            from_=0,
            to=30,
            number_of_steps=30,
            variable=self.countdown_var,
            command=self._on_countdown_change,
        ).pack(fill="x", padx=14, pady=(2, 8))

        # Target window selector
        ctk.CTkLabel(controls, text="Target Window", font=(FONT_FAMILY, 12, "bold")).pack(
            anchor="w", padx=14, pady=(6, 2)
        )
        win_row = ctk.CTkFrame(controls, fg_color="transparent")
        win_row.pack(fill="x", padx=14, pady=(0, 8))
        self.target_var = ctk.StringVar(value="Auto-detect active window")
        self.target_menu = ctk.CTkOptionMenu(
            win_row,
            values=["Auto-detect active window"],
            variable=self.target_var,
        )
        self.target_menu.pack(side="left", expand=True, fill="x", padx=(0, 6))
        ctk.CTkButton(win_row, text="↻", width=34, command=self._refresh_window_list).pack(
            side="right"
        )

        # Action buttons
        btn_frame = ctk.CTkFrame(controls, fg_color="transparent")
        btn_frame.pack(fill="x", padx=14, pady=(14, 6))

        self.start_btn = ctk.CTkButton(
            btn_frame,
            text="Start Typing (F6)",
            height=38,
            font=(FONT_FAMILY, 13, "bold"),
            command=self._on_start,
        )
        self.start_btn.pack(fill="x", pady=(0, 6))

        sub_btns = ctk.CTkFrame(btn_frame, fg_color="transparent")
        sub_btns.pack(fill="x")
        self.pause_btn = ctk.CTkButton(
            sub_btns,
            text="Pause (F7)",
            height=34,
            command=self._on_pause,
            state="disabled",
        )
        self.pause_btn.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.resume_btn = ctk.CTkButton(
            sub_btns,
            text="Resume",
            height=34,
            command=self._on_resume,
            state="disabled",
        )
        self.resume_btn.pack(side="left", expand=True, fill="x", padx=(4, 0))

        self.stop_btn = ctk.CTkButton(
            btn_frame,
            text="Emergency Stop (F8)",
            height=34,
            fg_color="#DC2626",
            hover_color="#B91C1C",
            command=self._on_stop,
            state="disabled",
        )
        self.stop_btn.pack(fill="x", pady=(6, 0))

        # Progress bar
        self.progress_bar = ctk.CTkProgressBar(controls)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", padx=14, pady=(14, 4))

        self.est_label = ctk.CTkLabel(
            controls,
            text="Estimated duration: 00:00",
            font=(FONT_FAMILY, 11),
            text_color=PALETTE["muted"],
        )
        self.est_label.pack(anchor="w", padx=14, pady=(0, 10))

        # Bottom statistics panel
        self.stats_panel = StatisticsPanel(self)
        self.stats_panel.pack(fill="x", padx=14, pady=(0, 12))

    # --- Event handlers ---
    def _get_text(self) -> str:
        return self.textbox.get("1.0", "end-1c")

    def _update_text_counts(self) -> None:
        text = self._get_text()
        stats = TextProcessor.analyze(text)
        self.counts_label.configure(
            text=(
                f"{stats.characters} chars | {stats.words} words | "
                f"{stats.sentences} sentences | {stats.paragraphs} paragraphs"
            )
        )
        est = TextProcessor.estimate_duration_seconds(text, self.wpm_var.get())
        self.est_label.configure(text=f"Estimated duration: {TextProcessor.format_duration(est)}")
        if not self.session.state_manager.is_active():
            self.stats_panel.reset_for_text(stats.characters, stats.words, est)

    def _import_file(self) -> None:
        path = filedialog.askopenfilename(
            title="Import Text File",
            filetypes=[
                ("Supported Files", "*.txt *.md *.markdown *.docx"),
                ("Text Files", "*.txt"),
                ("Markdown Files", "*.md *.markdown"),
                ("Word Documents", "*.docx"),
            ],
        )
        if not path:
            return
        try:
            content = import_text_file(path)
            self.textbox.delete("1.0", "end")
            self.textbox.insert("1.0", content)
            self._update_text_counts()
            self.notice_label.configure(text=f"Imported: {path}")
        except Exception as exc:
            messagebox.showerror("Import Error", str(exc))

    def _paste_clipboard(self) -> None:
        content = get_clipboard_text()
        if content:
            self.textbox.insert("insert", content)
            self._update_text_counts()

    def _clear_text(self) -> None:
        self.textbox.delete("1.0", "end")
        self.progress_bar.set(0)
        self._update_text_counts()

    def _on_theme_change(self, choice: str) -> None:
        mode = choice.lower()
        ctk.set_appearance_mode(mode)
        self.config.set("theme", mode)

    def _on_mode_change(self, choice: str) -> None:
        self.config.set("typing_mode", MODE_LABELS.get(choice, "natural"))

    def _on_profile_change(self, name: str) -> None:
        self.config.set("active_profile", name)
        prof = self.config.profiles.get(name, {})
        if "wpm" in prof:
            self.wpm_var.set(float(prof["wpm"]))
            self.wpm_value_lbl.configure(text=f"{int(self.wpm_var.get())} WPM")
            self._update_text_counts()

    def _on_wpm_change(self, value: float) -> None:
        wpm = int(round(value))
        self.wpm_value_lbl.configure(text=f"{wpm} WPM")
        self.config.set("wpm", wpm)
        self._update_text_counts()

    def _on_countdown_change(self, value: float) -> None:
        secs = int(round(value))
        self.cd_value_lbl.configure(text=f"{secs} s")
        self.config.set("countdown_seconds", secs)

    def _refresh_window_list(self) -> None:
        windows: list[WindowInfo] = self.window_manager.list_open_windows()
        self._window_map.clear()
        labels = ["Auto-detect active window"]
        for w in windows:
            short_title = w.title if len(w.title) <= 42 else w.title[:39] + "..."
            label = f"{short_title} [{w.hwnd}]"
            labels.append(label)
            self._window_map[label] = w.hwnd
        self.target_menu.configure(values=labels)
        if self.target_var.get() not in labels:
            self.target_var.set(labels[0])

    def _build_active_profile(self) -> TypingProfile:
        raw = dict(self.config.profiles.get(self.profile_var.get(), {}))
        raw["wpm"] = float(self.wpm_var.get())
        return TypingProfile.from_dict(raw)

    def _on_start(self) -> None:
        text = self._get_text()
        if not text:
            messagebox.showinfo("No Text", "Please enter or import text before starting.")
            return
        mode_code = MODE_LABELS.get(self.mode_var.get(), "natural")
        profile = self._build_active_profile()
        target_hwnd = self._window_map.get(self.target_var.get())
        target_protection = bool(self.config.get("target_window_protection", True))
        self.progress_bar.set(0)
        self.session.start(
            text,
            mode=mode_code,
            profile=profile,
            countdown_seconds=int(self.countdown_var.get()),
            target_hwnd=target_hwnd,
            target_protection=target_protection,
        )

    def _on_hotkey_start_resume(self) -> None:
        if self.session.state == AppState.PAUSED:
            self._on_resume()
        elif not self.session.state_manager.is_active():
            self._on_start()

    def _on_pause(self) -> None:
        self.session.pause()

    def _on_resume(self) -> None:
        self.session.resume()

    def _on_stop(self) -> None:
        self.session.stop()

    def _toggle_visibility(self) -> None:
        if self._is_hidden:
            self.deiconify()
            self.lift()
            self._is_hidden = False
        else:
            self.withdraw()
            self._is_hidden = True

    def _open_profiles(self) -> None:
        def _on_changed(new_name: str) -> None:
            names = list(self.config.profiles.keys())
            self.profile_menu.configure(values=names)
            if new_name in names:
                self.profile_var.set(new_name)
                self._on_profile_change(new_name)

        ProfileManagerDialog(self, self.config, self.profile_var.get(), _on_changed)

    def _open_settings(self) -> None:
        def _on_saved() -> None:
            self._register_hotkeys()
            self.notice_label.configure(text="Settings saved.")

        SettingsWindow(self, self.config, self.profile_var.get(), _on_saved)

    def _register_hotkeys(self) -> None:
        bindings = self.config.get("hotkeys", {})
        conflicts = self.hotkeys.start(bindings)
        if conflicts:
            self.notice_label.configure(
                text=f"Warning: shortcut conflict detected ({conflicts[0][2]})."
            )

    def _poll_events(self) -> None:
        try:
            while True:
                event = self.session.events.get_nowait()
                if event.kind == "state":
                    state = str(event.data.get("state", "IDLE"))
                    self.status_badge.set_state(state)
                    self.stats_panel.set_status(state)
                    self._update_button_states(state)
                elif event.kind == "countdown":
                    secs = int(event.data.get("seconds", 0))
                    self.status_badge.set_state("COUNTDOWN", f"{secs}s")
                elif event.kind == "progress":
                    total = max(1, int(event.data.get("total_chars", 1)))
                    typed = int(event.data.get("chars_typed", 0))
                    self.progress_bar.set(min(1.0, typed / total))
                    self.stats_panel.update_progress(event.data)
                elif event.kind == "notice":
                    self.notice_label.configure(text=str(event.data.get("message", "")))
                elif event.kind == "error":
                    msg = str(event.data.get("message", "Unknown error"))
                    self.notice_label.configure(text=msg)
                    messagebox.showerror("AutoType Studio Error", msg)
        except queue.Empty:
            pass
        self.after(60, self._poll_events)

    def _update_button_states(self, state: str) -> None:
        active = state in {"COUNTDOWN", "TYPING", "PAUSED"}
        self.start_btn.configure(state="disabled" if active else "normal")
        self.stop_btn.configure(state="normal" if active else "disabled")
        self.pause_btn.configure(state="normal" if state in {"COUNTDOWN", "TYPING"} else "disabled")
        self.resume_btn.configure(state="normal" if state == "PAUSED" else "disabled")

    def _on_close(self) -> None:
        self.session.stop()
        self.hotkeys.stop()
        try:
            self.config.set("window_geometry", self.geometry(), save=True)
        except Exception:
            pass
        self.destroy()
