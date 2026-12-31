"""Reusable CustomTkinter UI components."""

from __future__ import annotations

import customtkinter as ctk  # type: ignore[import-untyped]

from ui.theme import FONT_FAMILY, PALETTE, STATE_COLORS


class StatusBadge(ctk.CTkLabel):
    """Colored pill badge displaying the current session state."""

    def __init__(self, master, initial_state: str = "IDLE", **kwargs) -> None:
        super().__init__(
            master,
            text=f"  {initial_state}  ",
            font=(FONT_FAMILY, 12, "bold"),
            corner_radius=12,
            fg_color=STATE_COLORS.get(initial_state, "#6B7280"),
            text_color="#FFFFFF",
            height=26,
            **kwargs,
        )

    def set_state(self, state: str, extra: str = "") -> None:
        label = f"  {state}{f' ({extra})' if extra else ''}  "
        self.configure(text=label, fg_color=STATE_COLORS.get(state, "#6B7280"))


class MetricCard(ctk.CTkFrame):
    """Compact metric card showing a label and value."""

    def __init__(self, master, title: str, initial_value: str = "0", **kwargs) -> None:
        super().__init__(
            master,
            fg_color=PALETTE["bg_panel"],
            corner_radius=8,
            border_width=1,
            border_color=PALETTE["border"],
            **kwargs,
        )
        self.title_label = ctk.CTkLabel(
            self,
            text=title,
            font=(FONT_FAMILY, 11),
            text_color=PALETTE["muted"],
        )
        self.title_label.pack(anchor="w", padx=10, pady=(6, 0))

        self.value_label = ctk.CTkLabel(
            self,
            text=initial_value,
            font=(FONT_FAMILY, 15, "bold"),
        )
        self.value_label.pack(anchor="w", padx=10, pady=(0, 6))

    def set_value(self, value: str) -> None:
        self.value_label.configure(text=value)
