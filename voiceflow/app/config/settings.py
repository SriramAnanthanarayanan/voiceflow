"""Application settings with SQLite persistence."""

import sqlite3
import threading
from dataclasses import dataclass, asdict, fields
from pathlib import Path
from typing import Any

from voiceflow.app.utils.logging import get_logger
from voiceflow.app.utils.constants import DB_PATH, DEFAULT_HOTKEY, DEFAULT_MODEL

logger = get_logger(__name__)


@dataclass
class Settings:
    """Application settings."""
    hotkey: str = DEFAULT_HOTKEY
    whisper_model: str = DEFAULT_MODEL
    auto_paste: bool = True
    copy_only: bool = False
    language: str = "auto"
    start_with_windows: bool = False
    input_device: str = ""  # Substring of mic name; empty = system default


class SettingsStore:
    """
    Persists settings in SQLite.

    Thread-safe key-value storage.
    """

    def __init__(self, db_path: Path = DB_PATH):
        """
        Initialize settings store.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _init_db(self) -> None:
        """Create settings table if missing."""
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
        logger.debug(f"Settings database ready: {self.db_path}")

    def _connect(self) -> sqlite3.Connection:
        """Open database connection."""
        return sqlite3.connect(self.db_path)

    def load(self) -> Settings:
        """
        Load settings from database.

        Returns:
            Settings with stored values, defaults for missing keys.
        """
        with self._lock, self._connect() as conn:
            rows = conn.execute("SELECT key, value FROM settings").fetchall()

        stored: dict[str, str] = dict(rows)
        settings = Settings()

        for f in fields(Settings):
            if f.name not in stored:
                continue
            raw = stored[f.name]
            value: Any
            if f.type == "bool" or isinstance(getattr(settings, f.name), bool):
                value = raw == "1"
            else:
                value = raw
            setattr(settings, f.name, value)

        logger.debug(f"Settings loaded: {settings}")
        return settings

    def save(self, settings: Settings) -> None:
        """Persist all settings to database."""
        data = asdict(settings)
        with self._lock, self._connect() as conn:
            for key, value in data.items():
                stored = "1" if value is True else "0" if value is False else str(value)
                conn.execute(
                    "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
                    (key, stored),
                )
        logger.info("Settings saved")

    def set(self, key: str, value: Any) -> None:
        """Set single setting value."""
        settings = self.load()
        if not hasattr(settings, key):
            raise KeyError(f"Unknown setting: {key}")
        setattr(settings, key, value)
        self.save(settings)
