"""Download videos or audio-only tracks with yt-dlp."""

from pathlib import Path

import yt_dlp


def download(url: str, outdir: Path, audio_only: bool = False, max_height: int | None = None) -> int:
    opts: dict = {
        "outtmpl": str((outdir / "%(title).200B [%(id)s].%(ext)s")),
        "noplaylist": True,
        "no_warnings": False,
        "socket_timeout": 10,
        "retries": 3,
    }

    if audio_only:
        opts["format"] = "bestaudio/best"
        opts["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ]
    else:
        if max_height:
            opts["format"] = f"bv*[height<={max_height}]+ba/b"
        else:
            opts["format"] = "bv*[height<=1080]+ba/b"
        opts["merge_output_format"] = "mp4"

    outdir.mkdir(parents=True, exist_ok=True)
    print(f"▶ Downloading to {outdir}")
    with yt_dlp.YoutubeDL(opts) as ydl:
        return ydl.download([url])