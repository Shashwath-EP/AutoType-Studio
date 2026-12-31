"""Local JSON configuration, profile persistence, and optional SQLite history."""

from __future__ import annotations

import copy
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from utils.logger import get_logger

logger = get_logger(__name__)


def get_base_dir() -> Path:
    """Return the application base directory."""
    return Path(__file__).resolve().parent.parent


class ConfigManager:
    """Manages local JSON settings, typing profiles, and optional session history."""

    def __init__(self, base_dir: Path | None = None) -> None:
        self.base_dir = base_dir or get_base_dir()
        self.config_dir = self.base_dir / "config"
        self.data_dir = self.base_dir / "data"
        self.data_dir.mkdir(parents=True, exist_ok=True)

        self.defaults_path = self.config_dir / "defaults.json"
        self.builtin_profiles_path = self.config_dir / "profiles.json"
        self.user_config_path = self.data_dir / "user_config.json"
        self.user_profiles_path = self.data_dir / "user_profiles.json"
        self.history_db_path = self.data_dir / "session_history.db"

        self.settings: dict[str, Any] = self._load_settings()
        self.profiles: dict[str, dict[str, Any]] = self._load_profiles()

    def _read_json(self, path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        try:
            with path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Failed to read %s: %s", path.name, exc)
            return {}

    def _write_json(self, path: Path, data: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, ensure_ascii=False)

    def _load_settings(self) -> dict[str, Any]:
        defaults = self._read_json(self.defaults_path)
        user_cfg = self._read_json(self.user_config_path)
        merged = copy.deepcopy(defaults)
        for key, value in user_cfg.items():
            if key == "hotkeys" and isinstance(value, dict):
                merged.setdefault("hotkeys", {}).update(value)
            else:
                merged[key] = value
        return merged

    def _load_profiles(self) -> dict[str, dict[str, Any]]:
        builtin = self._read_json(self.builtin_profiles_path)
        custom = self._read_json(self.user_profiles_path)
        merged = copy.deepcopy(builtin)
        for name, profile in custom.items():
            if isinstance(profile, dict):
                merged[name] = profile
        return merged

    def get(self, key: str, default: Any = None) -> Any:
        return self.settings.get(key, default)

    def set(self, key: str, value: Any, save: bool = True) -> None:
        self.settings[key] = value
        if save:
            self.save_settings()

    def save_settings(self) -> None:
        try:
            self._write_json(self.user_config_path, self.settings)
        except OSError as exc:
            logger.error("Failed to save user settings: %s", exc)

    def save_profiles(self) -> None:
        builtin_names = set(self._read_json(self.builtin_profiles_path).keys())
        custom_or_modified: dict[str, dict[str, Any]] = {}
        for name, data in self.profiles.items():
            if name not in builtin_names or not data.get("builtin", False):
                custom_or_modified[name] = data
        try:
            self._write_json(self.user_profiles_path, custom_or_modified)
        except OSError as exc:
            logger.error("Failed to save user profiles: %s", exc)

    def upsert_profile(self, name: str, data: dict[str, Any]) -> None:
        entry = copy.deepcopy(data)
        entry["name"] = name
        self.profiles[name] = entry
        self.save_profiles()

    def delete_profile(self, name: str) -> bool:
        profile = self.profiles.get(name)
        if not profile or profile.get("builtin", False):
            return False
        del self.profiles[name]
        self.save_profiles()
        return True

    def record_session_history(
        self,
        *,
        mode: str,
        profile_name: str,
        total_chars: int,
        typed_chars: int,
        elapsed_seconds: float,
        effective_wpm: float,
        mistakes: int,
        corrections: int,
        status: str,
    ) -> None:
        """Persist summary metrics only (never typed text) when explicitly enabled."""
        if not self.settings.get("save_session_history", False):
            return
        try:
            with sqlite3.connect(self.history_db_path) as conn:
                conn.execute(
                    """
                    CREATE TABLE IF NOT EXISTS sessions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        mode TEXT NOT NULL,
                        profile_name TEXT NOT NULL,
                        total_chars INTEGER NOT NULL,
                        typed_chars INTEGER NOT NULL,
                        elapsed_seconds REAL NOT NULL,
                        effective_wpm REAL NOT NULL,
                        mistakes INTEGER NOT NULL,
                        corrections INTEGER NOT NULL,
                        status TEXT NOT NULL
                    )
                    """
                )
                conn.execute(
                    """
                    INSERT INTO sessions (
                        timestamp, mode, profile_name, total_chars, typed_chars,
                        elapsed_seconds, effective_wpm, mistakes, corrections, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        datetime.now(timezone.utc).isoformat(),
                        mode,
                        profile_name,
                        total_chars,
                        typed_chars,
                        round(elapsed_seconds, 2),
                        round(effective_wpm, 2),
                        mistakes,
                        corrections,
                        status,
                    ),
                )
        except sqlite3.Error as exc:
            logger.error("Failed to record session history: %s", exc)
