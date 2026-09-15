"""Playback history: which videos were watched, most-recent first."""

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path

MAX_ENTRIES = 50


@dataclass(frozen=True)
class HistoryEntry:
    url: str
    title: str
    played_at: float = 0.0
    duration: int | None = None
    channel: str | None = None

    def to_dict(self) -> dict:
        return {
            "url": self.url,
            "title": self.title,
            "played_at": self.played_at,
            "duration": self.duration,
            "channel": self.channel,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "HistoryEntry":
        return cls(
            url=data.get("url", ""),
            title=data.get("title", ""),
            played_at=data.get("played_at", 0.0),
            duration=data.get("duration"),
            channel=data.get("channel"),
        )


def history_file() -> Path:
    basedir = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share")))
    path = basedir / "ytwatch" / "history.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _load() -> list[dict]:
    try:
        data = json.loads(history_file().read_text())
        if isinstance(data, list):
            return data
    except (OSError, ValueError):
        pass
    return []


def _save(records: list[dict]) -> None:
    history_file().write_text(json.dumps(records, indent=2) + "\n")


def record(url: str, title: str, *, duration: int | None = None, channel: str | None = None) -> None:
    if not url:
        return
    records = _load()
    records = [r for r in records if r.get("url") != url]
    records.insert(
        0,
        HistoryEntry(
            url=url,
            title=title,
            played_at=time.time(),
            duration=duration,
            channel=channel,
        ).to_dict(),
    )
    _save(records[:MAX_ENTRIES])


def entries() -> list[HistoryEntry]:
    return [HistoryEntry.from_dict(r) for r in _load()]


def clear() -> None:
    _save([])