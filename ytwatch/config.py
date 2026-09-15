"""Configuration handling.

Reads ~/.config/ytwatch/config.json if present. CLI flags always take
precedence over config values, which take precedence over built-in defaults.
"""

import json
import os
from dataclasses import dataclass, replace
from pathlib import Path

DEFAULTS: dict = {
    "quality": 1080,
    "player": None,        # e.g. "mpv" or a path to a custom player
    "results": 10,         # default search result count
    "audio_only": False,   # default playback mode
    "data_dir": None,      # where history is stored
    "download_dir": "downloads",
}

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", str(Path.home() / ".config"))) / "ytwatch"
CONFIG_FILE = CONFIG_DIR / "config.json"


class Config:
    """Immutable-ish view over merged config + CLI overrides."""

    def __init__(self, values: dict):
        self._values = {**DEFAULTS, **(values or {})}

    def get(self, key: str, default=None):
        return self._values.get(key, DEFAULTS.get(key, default))

    def with_overrides(self, **kwargs) -> "Config":
        clean = {k: v for k, v in kwargs.items() if v is not None}
        return Config({**self._values, **clean})


def load() -> Config:
    try:
        raw = json.loads(CONFIG_FILE.read_text())
    except (OSError, ValueError):
        raw = {}
    return Config(raw)


def data_dir(config: Config) -> Path:
    override = config.get("data_dir")
    if override:
        return Path(override).expanduser()
    base = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share")))
    return base / "ytwatch"


def save_user_config(values: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    existing: dict = {}
    if CONFIG_FILE.exists():
        try:
            existing = json.loads(CONFIG_FILE.read_text())
        except ValueError:
            existing = {}
    existing.update(values)
    CONFIG_FILE.write_text(json.dumps(existing, indent=2) + "\n")