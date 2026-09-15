"""YouTube search via yt-dlp."""

from dataclasses import dataclass

import yt_dlp


@dataclass(frozen=True)
class SearchResult:
    id: str
    title: str
    url: str
    duration: int | None
    channel: str | None
    view_count: int | None

    @property
    def duration_str(self) -> str:
        if self.duration is None:
            return "?:??"
        m, s = divmod(int(self.duration), 60)
        h, m = divmod(m, 60)
        return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _ydl() -> yt_dlp.YoutubeDL:
    return yt_dlp.YoutubeDL(
        {
            "quiet": True,
            "no_warnings": True,
            "noplaylist": True,
            "skip_download": True,
            # One cheap request: yt-dlp otherwise re-resolves every result
            # serially (slow, and one dead video aborts the whole search).
            "extract_flat": "in_playlist",
            "socket_timeout": 10,
            "retries": 0,
        }
    )


def search(query: str, limit: int = 10) -> list[SearchResult]:
    """Search YouTube and return up to `limit` results."""
    with _ydl() as ydl:
        info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)

    results: list[SearchResult] = []
    for entry in info.get("entries") or []:
        if not entry or not isinstance(entry, dict):
            continue
        url = entry.get("webpage_url") or entry.get("url") or ""
        if not url.startswith("http"):
            continue
        results.append(
            SearchResult(
                id=entry.get("id"),
                title=entry.get("title") or "Untitled",
                url=url,
                duration=entry.get("duration"),
                channel=entry.get("channel") or entry.get("uploader"),
                view_count=entry.get("view_count"),
            )
        )
    return results