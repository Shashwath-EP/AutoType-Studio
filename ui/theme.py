"""Design tokens and dark/light theme helpers for AutoType Studio."""

from __future__ import annotations

PALETTE = {
    "bg_card": ("#F3F4F6", "#1E222A"),
    "bg_panel": ("#FFFFFF", "#262B35"),
    "border": ("#D1D5DB", "#363D4A"),
    "accent": ("#2563EB", "#3B82F6"),
    "accent_hover": ("#1D4ED8", "#2563EB"),
    "success": ("#16A34A", "#22C55E"),
    "warning": ("#D97706", "#F59E0B"),
    "danger": ("#DC2626", "#EF4444"),
    "muted": ("#6B7280", "#9CA3AF"),
}

STATE_COLORS = {
    "IDLE": "#6B7280",
    "COUNTDOWN": "#F59E0B",
    "TYPING": "#22C55E",
    "PAUSED": "#3B82F6",
    "COMPLETED": "#10B981",
    "STOPPED": "#EF4444",
    "ERROR": "#DC2626",
}

FONT_FAMILY = "Segoe UI"
MONO_FONT = "Consolas"
