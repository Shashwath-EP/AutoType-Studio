"""Real-time session statistics panel distinguishing measured vs. estimated values."""

from __future__ import annotations

import customtkinter as ctk  # type: ignore[import-untyped]

from core.text_processor import TextProcessor
from ui.components import MetricCard
from ui.theme import FONT_FAMILY, PALETTE


class StatisticsPanel(ctk.CTkFrame):
    """Displays live session progress, speed, timing, and error correction metrics."""

    def __init__(self, master, **kwargs) -> None:
        super().__init__(master, fg_color=PALETTE["bg_card"], corner_radius=10, **kwargs)

        header = ctk.CTkLabel(
            self,
            text="Session Statistics",
            font=(FONT_FAMILY, 13, "bold"),
        )
        header.grid(row=0, column=0, columnspan=4, sticky="w", padx=12, pady=(10, 6))

        self.cards: dict[str, MetricCard] = {}
        items = [
            ("chars", "Chars (Typed / Total)", "0 / 0"),
            ("remaining", "Chars Remaining", "0"),
            ("words", "Words (Done / Total)", "0 / 0"),
            ("wpm", "Effective WPM (meas.)", "0"),
            ("elapsed", "Elapsed (meas.)", "00:00"),
            ("eta", "Remaining (est.)", "00:00"),
            ("mistakes", "Mistakes / Fixed", "0 / 0"),
            ("status", "Status", "IDLE"),
        ]

        for idx, (key, title, initial) in enumerate(items):
            r = 1 + (idx // 4)
            c = idx % 4
            card = MetricCard(self, title, initial)
            card.grid(row=r, column=c, sticky="nsew", padx=6, pady=6)
            self.cards[key] = card

        for c in range(4):
            self.grid_columnconfigure(c, weight=1)

    def reset_for_text(self, total_chars: int, total_words: int, est_seconds: float) -> None:
        self.cards["chars"].set_value(f"0 / {total_chars}")
        self.cards["remaining"].set_value(str(total_chars))
        self.cards["words"].set_value(f"0 / {total_words}")
        self.cards["wpm"].set_value("0")
        self.cards["elapsed"].set_value("00:00")
        self.cards["eta"].set_value(TextProcessor.format_duration(est_seconds))
        self.cards["mistakes"].set_value("0 / 0")

    def update_progress(self, data: dict) -> None:
        typed = int(data.get("chars_typed", 0))
        total = int(data.get("total_chars", 0))
        remaining = max(0, total - typed)
        words_done = int(data.get("words_processed", 0))
        total_words = int(data.get("total_words", 0))
        eff_wpm = float(data.get("effective_wpm", 0.0))
        elapsed = float(data.get("elapsed_seconds", 0.0))
        eta = float(data.get("estimated_remaining_seconds", 0.0))
        mistakes = int(data.get("mistakes", 0))
        corrections = int(data.get("corrections", 0))

        self.cards["chars"].set_value(f"{typed} / {total}")
        self.cards["remaining"].set_value(str(remaining))
        self.cards["words"].set_value(f"{words_done} / {total_words}")
        self.cards["wpm"].set_value(f"{eff_wpm:.0f}")
        self.cards["elapsed"].set_value(TextProcessor.format_duration(elapsed))
        self.cards["eta"].set_value(TextProcessor.format_duration(eta))
        self.cards["mistakes"].set_value(f"{mistakes} / {corrections}")

    def set_status(self, status: str) -> None:
        self.cards["status"].set_value(status)
