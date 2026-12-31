"""Dialog for creating, duplicating, and deleting custom typing profiles."""

from __future__ import annotations

import copy
from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk  # type: ignore[import-untyped]

from ui.theme import FONT_FAMILY
from utils.config_manager import ConfigManager


class ProfileManagerDialog(ctk.CTkToplevel):
    """Lightweight modal dialog to manage custom typing profiles."""

    def __init__(
        self,
        master,
        config: ConfigManager,
        active_profile_name: str,
        on_change: Callable[[str], None],
    ) -> None:
        super().__init__(master)
        self.title("Manage Typing Profiles")
        self.geometry("440x360")
        self.transient(master)
        self.grab_set()

        self.config = config
        self.on_change = on_change
        self.selected_var = ctk.StringVar(value=active_profile_name)

        ctk.CTkLabel(
            self, text="Typing Profiles", font=(FONT_FAMILY, 16, "bold")
        ).pack(anchor="w", padx=18, pady=(14, 6))

        self.listbox = ctk.CTkOptionMenu(
            self,
            values=list(self.config.profiles.keys()),
            variable=self.selected_var,
        )
        self.listbox.pack(fill="x", padx=18, pady=6)

        ctk.CTkLabel(
            self, text="New / Duplicate Profile Name", font=(FONT_FAMILY, 12)
        ).pack(anchor="w", padx=18, pady=(12, 4))
        self.name_entry = ctk.CTkEntry(self, placeholder_text="e.g. Demo Fast Profile")
        self.name_entry.pack(fill="x", padx=18, pady=4)

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=18, pady=16)

        ctk.CTkButton(btn_row, text="Duplicate Selected", command=self._duplicate).pack(
            side="left", expand=True, fill="x", padx=(0, 6)
        )
        ctk.CTkButton(
            btn_row,
            text="Delete Selected",
            fg_color="#DC2626",
            hover_color="#B91C1C",
            command=self._delete,
        ).pack(side="left", expand=True, fill="x", padx=(6, 0))

        self.info_label = ctk.CTkLabel(
            self,
            text="Built-in profiles cannot be deleted; duplicate them to customize.",
            font=(FONT_FAMILY, 11),
            text_color="#9CA3AF",
            wraplength=390,
        )
        self.info_label.pack(anchor="w", padx=18, pady=(4, 12))

        ctk.CTkButton(self, text="Close", command=self.destroy).pack(pady=(6, 14))

    def _refresh(self, select_name: str) -> None:
        names = list(self.config.profiles.keys())
        self.listbox.configure(values=names)
        if select_name in names:
            self.selected_var.set(select_name)
        elif names:
            self.selected_var.set(names[0])
        self.on_change(self.selected_var.get())

    def _duplicate(self) -> None:
        new_name = self.name_entry.get().strip()
        if not new_name:
            messagebox.showwarning("Profile Name", "Please enter a name for the new profile.")
            return
        if new_name in self.config.profiles:
            messagebox.showwarning("Duplicate Name", f"Profile '{new_name}' already exists.")
            return
        base = copy.deepcopy(self.config.profiles.get(self.selected_var.get(), {}))
        base["name"] = new_name
        base["builtin"] = False
        self.config.upsert_profile(new_name, base)
        self.name_entry.delete(0, "end")
        self._refresh(new_name)

    def _delete(self) -> None:
        name = self.selected_var.get()
        if not self.config.delete_profile(name):
            messagebox.showinfo(
                "Built-in Profile",
                f"'{name}' is a built-in profile and cannot be deleted.",
            )
            return
        self._refresh("Average Typist")
