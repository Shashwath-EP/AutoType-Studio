"""Advanced settings modal for timing, pauses, bursts, mistakes, hotkeys, and safety."""

from __future__ import annotations

from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk  # type: ignore[import-untyped]

from ui.theme import FONT_FAMILY
from utils.config_manager import ConfigManager
from utils.validators import detect_hotkey_conflicts


class SettingsWindow(ctk.CTkToplevel):
    """Modal window exposing all advanced typing profile and application settings."""

    def __init__(
        self,
        master,
        config: ConfigManager,
        profile_name: str,
        on_saved: Callable[[], None],
    ) -> None:
        super().__init__(master)
        self.title("Advanced Settings")
        self.geometry("580x640")
        self.transient(master)
        self.grab_set()

        self.config = config
        self.profile_name = profile_name
        self.on_saved = on_saved
        self.profile = dict(self.config.profiles.get(profile_name, {}))

        scroll = ctk.CTkScrollableFrame(self)
        scroll.pack(fill="both", expand=True, padx=14, pady=12)

        ctk.CTkLabel(
            scroll,
            text=f"Profile Behaviour: {profile_name}",
            font=(FONT_FAMILY, 15, "bold"),
        ).pack(anchor="w", pady=(4, 8))

        self.var_enabled = ctk.BooleanVar(value=bool(self.profile.get("timing_variation_enabled", True)))
        ctk.CTkSwitch(scroll, text="Enable Keystroke Timing Variation", variable=self.var_enabled).pack(anchor="w", pady=4)

        self.var_intensity = ctk.DoubleVar(value=float(self.profile.get("timing_variation_intensity", 0.28)))
        self._labeled_slider(scroll, "Timing Variation Intensity", self.var_intensity, 0.0, 0.7)

        self.word_rhythm = ctk.BooleanVar(value=bool(self.profile.get("word_rhythm_enabled", True)))
        ctk.CTkSwitch(scroll, text="Enable Word-Level Speed Variation", variable=self.word_rhythm).pack(anchor="w", pady=4)

        self.burst_enabled = ctk.BooleanVar(value=bool(self.profile.get("burst_enabled", True)))
        ctk.CTkSwitch(scroll, text="Enable Typing Bursts", variable=self.burst_enabled).pack(anchor="w", pady=4)

        self.burst_mult = ctk.DoubleVar(value=float(self.profile.get("burst_speed_multiplier", 1.22)))
        self._labeled_slider(scroll, "Burst Speed Multiplier", self.burst_mult, 1.0, 1.8)

        self.thinking_enabled = ctk.BooleanVar(value=bool(self.profile.get("thinking_pause_enabled", True)))
        ctk.CTkSwitch(scroll, text="Enable Thinking Pauses", variable=self.thinking_enabled).pack(anchor="w", pady=4)

        self.thinking_freq = ctk.DoubleVar(value=float(self.profile.get("thinking_pause_frequency", 0.05)))
        self._labeled_slider(scroll, "Thinking Pause Frequency", self.thinking_freq, 0.0, 0.35)

        self.drift_enabled = ctk.BooleanVar(value=bool(self.profile.get("speed_drift_enabled", True)))
        ctk.CTkSwitch(scroll, text="Enable Gradual Speed Changes", variable=self.drift_enabled).pack(anchor="w", pady=4)

        # Mistakes & Corrections
        ctk.CTkLabel(
            scroll,
            text="Simulated Mistakes & Corrections (Human Mode)",
            font=(FONT_FAMILY, 14, "bold"),
        ).pack(anchor="w", pady=(14, 6))

        self.mistake_enabled = ctk.BooleanVar(value=bool(self.profile.get("mistake_enabled", False)))
        ctk.CTkSwitch(scroll, text="Enable Simulated Mistakes (off by default)", variable=self.mistake_enabled).pack(anchor="w", pady=4)

        self.mistake_rate = ctk.DoubleVar(value=float(self.profile.get("mistake_rate", 0.02)))
        self._labeled_slider(scroll, "Mistake Rate (probability per letter)", self.mistake_rate, 0.0, 0.12)

        self.correction_enabled = ctk.BooleanVar(value=bool(self.profile.get("correction_enabled", True)))
        ctk.CTkSwitch(scroll, text="Enable Automatic Backspace Correction", variable=self.correction_enabled).pack(anchor="w", pady=4)

        # Safety & App Settings
        ctk.CTkLabel(
            scroll,
            text="Safety, Input & Privacy",
            font=(FONT_FAMILY, 14, "bold"),
        ).pack(anchor="w", pady=(14, 6))

        self.target_protect = ctk.BooleanVar(value=bool(self.config.get("target_window_protection", True)))
        ctk.CTkSwitch(scroll, text="Auto-pause when target window loses focus", variable=self.target_protect).pack(anchor="w", pady=4)

        self.unicode_fallback = ctk.BooleanVar(value=bool(self.config.get("unicode_sendinput_fallback", True)))
        ctk.CTkSwitch(scroll, text="Use Windows SendInput for Unicode characters", variable=self.unicode_fallback).pack(anchor="w", pady=4)

        self.save_history = ctk.BooleanVar(value=bool(self.config.get("save_session_history", False)))
        ctk.CTkSwitch(scroll, text="Save local session summary history (SQLite, no text)", variable=self.save_history).pack(anchor="w", pady=4)

        # Hotkeys
        ctk.CTkLabel(
            scroll,
            text="Global Shortcuts",
            font=(FONT_FAMILY, 14, "bold"),
        ).pack(anchor="w", pady=(14, 6))

        hotkeys = dict(self.config.get("hotkeys", {}))
        self.hk_vars: dict[str, ctk.StringVar] = {}
        for action, label in (
            ("start_resume", "Start / Resume"),
            ("pause", "Pause"),
            ("stop", "Emergency Stop"),
            ("toggle_window", "Show / Hide Window"),
        ):
            row = ctk.CTkFrame(scroll, fg_color="transparent")
            row.pack(fill="x", pady=3)
            ctk.CTkLabel(row, text=label, width=180, anchor="w").pack(side="left")
            var = ctk.StringVar(value=str(hotkeys.get(action, "")))
            self.hk_vars[action] = var
            ctk.CTkEntry(row, textvariable=var, width=120).pack(side="left", padx=8)

        # Action buttons
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=14, pady=(0, 12))
        ctk.CTkButton(btn_row, text="Save Settings", command=self._save).pack(
            side="right", padx=(8, 0)
        )
        ctk.CTkButton(btn_row, text="Cancel", fg_color="#4B5563", command=self.destroy).pack(
            side="right"
        )

    def _labeled_slider(self, parent, label: str, var: ctk.DoubleVar, lo: float, hi: float) -> None:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=(4, 2))
        ctk.CTkLabel(row, text=label, font=(FONT_FAMILY, 12)).pack(side="left")
        val_lbl = ctk.CTkLabel(row, text=f"{var.get():.2f}", font=(FONT_FAMILY, 12, "bold"))
        val_lbl.pack(side="right")

        def _update(v: float) -> None:
            val_lbl.configure(text=f"{float(v):.2f}")

        ctk.CTkSlider(parent, from_=lo, to=hi, variable=var, command=_update).pack(fill="x", pady=(0, 6))

    def _save(self) -> None:
        new_hotkeys = {k: v.get().strip().lower() for k, v in self.hk_vars.items()}
        conflicts = detect_hotkey_conflicts(new_hotkeys)
        if conflicts:
            a, b, key = conflicts[0]
            messagebox.showwarning(
                "Shortcut Conflict",
                f"'{key.upper()}' is assigned to both '{a}' and '{b}'. Please choose unique shortcuts.",
            )
            return

        self.profile["timing_variation_enabled"] = self.var_enabled.get()
        self.profile["timing_variation_intensity"] = round(self.var_intensity.get(), 3)
        self.profile["word_rhythm_enabled"] = self.word_rhythm.get()
        self.profile["burst_enabled"] = self.burst_enabled.get()
        self.profile["burst_speed_multiplier"] = round(self.burst_mult.get(), 3)
        self.profile["thinking_pause_enabled"] = self.thinking_enabled.get()
        self.profile["thinking_pause_frequency"] = round(self.thinking_freq.get(), 3)
        self.profile["speed_drift_enabled"] = self.drift_enabled.get()
        self.profile["mistake_enabled"] = self.mistake_enabled.get()
        self.profile["mistake_rate"] = round(self.mistake_rate.get(), 4)
        self.profile["correction_enabled"] = self.correction_enabled.get()

        self.config.profiles[self.profile_name] = self.profile
        self.config.save_profiles()

        self.config.set("target_window_protection", self.target_protect.get(), save=False)
        self.config.set("unicode_sendinput_fallback", self.unicode_fallback.get(), save=False)
        self.config.set("save_session_history", self.save_history.get(), save=False)
        self.config.set("hotkeys", new_hotkeys, save=False)
        self.config.save_settings()

        self.on_saved()
        self.destroy()
