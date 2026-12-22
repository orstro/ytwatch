"""Resolve playable streams and dispatch playback to a media player.

Modern YouTube serves video and audio as two separate streams. When that
happens we mux them on the fly with ffmpeg (copy-only, no re-encode) and pipe
the result into the player over stdin.
"""

import os
import shutil
import subprocess
from dataclasses import dataclass

import yt_dlp

_BASE_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "noplaylist": True,
    "skip_download": True,
    "socket_timeout": 10,
    "retries": 0,
}


class NoPlayerFound(RuntimeError):
    """No usable player is installed."""


class NoFfmpeg(RuntimeError):
    """Split streams were resolved but ffmpeg is not installed."""


@dataclass(frozen=True)
class Stream:
    title: str
    video_url: str
    audio_url: str | None = None

    @property
    def is_split(self) -> bool:
        return self.audio_url is not None


def resolve_stream(url: str, max_height: int | None = None) -> Stream:
    """Resolve a watch URL to a playable stream description."""
    opts = dict(_BASE_OPTS)
    if max_height:
        opts["format"] = f"bv*[height<={max_height}]+ba/b"
    else:
        opts["format"] = "bv*[height<=1080]+ba/b"

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    title = info.get("title") or "Unknown title"

    if info.get("vcodec") != "none" and info.get("acodec") != "none":
        direct = info.get("url")
        if direct:
            return Stream(title=title, video_url=direct)

    video = audio = None
    for f in info.get("requested_formats") or []:
        if f.get("vcodec") != "none" and f.get("url"):
            video = f["url"]
        elif f.get("acodec") != "none" and f.get("url"):
            audio = f["url"]

    if video and audio:
        return Stream(title=title, video_url=video, audio_url=audio)

    direct = info.get("url")
    if direct:
        return Stream(title=title, video_url=direct)

    raise RuntimeError("No playable stream found.")


def play(stream: Stream, audio_only: bool = False, player: str | None = None) -> int:
    """Play `stream`. Uses `player` if given, else mpv, else ffplay."""
    player_cmd = _player_cmd(audio_only, player)

    if not stream.is_split:
        print(f"▶ {stream.title}")
        return subprocess.call([*player_cmd, stream.video_url])

    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise NoFfmpeg(
            "This video has separate video/audio streams; install ffmpeg to mux them via `sudo apt install ffmpeg`."
        )

    if audio_only:
        ff_cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "fatal",
                  "-i", stream.audio_url, "-c", "copy", "-f", "matroska", "-"]
    else:
        ff_cmd = [ffmpeg, "-nostdin", "-hide_banner", "-loglevel", "fatal",
                  "-i", stream.video_url, "-i", stream.audio_url,
                  "-c", "copy", "-f", "matroska", "-"]

    print(f"▶ {stream.title}")
    player_proc = subprocess.Popen([*player_cmd, "-"], stdin=subprocess.PIPE)
    ff_proc = subprocess.Popen(ff_cmd, stdin=subprocess.DEVNULL, stdout=player_proc.stdin)
    if player_proc.stdin is not None:
        player_proc.stdin.close()
    rc = player_proc.wait()
    ff_proc.wait()
    return rc


def _player_cmd(audio_only: bool, player: str | None = None) -> list[str]:
    binary = player or shutil.which("mpv") or shutil.which("ffplay")
    if not binary:
        raise NoPlayerFound("Install `mpv` (or ffplay) to play videos.")

    name = os.path.basename(binary)
    if name == "ffplay":
        cmd = [binary, "-autoexit"]
        if audio_only:
            cmd += ["-nodisp", "-loglevel", "quiet"]
        return cmd

    cmd = [binary, "--force-window=yes"]
    if audio_only:
        cmd.append("--no-video")
    return cmd