"""Command-line interface for ytwatch."""

import argparse
import sys
from pathlib import Path

from ytwatch import download, history, player
from ytwatch import config as _config
from ytwatch.search import search
from ytwatch.ui import PickItem, SelectionCancelled, choose


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ytwatch",
        description="Watch YouTube videos from your terminal.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    play = sub.add_parser("play", help="search YouTube and play a video")
    play.add_argument("query", nargs="+", help="YouTube URL or search terms")
    play.add_argument("-a", "--audio-only", action="store_true", help="audio only")
    play.add_argument("-n", "--count", type=int, help="number of search results")
    play.add_argument("-q", "--queue", action="store_true", help="pick several videos, play back-to-back")
    play.add_argument("--max-height", type=int, help="cap video resolution (e.g. 720)")

    history_cmd = sub.add_parser("history", help="list what you've watched recently")
    history_cmd.add_argument("num", nargs="?", type=int, help="play history entry #N")
    history_cmd.add_argument("--clear", action="store_true", help="wipe history")

    dl = sub.add_parser("download", help="download a video (or audio) to disk")
    dl.add_argument("query", nargs="+", help="YouTube URL or search terms")
    dl.add_argument("-a", "--audio-only", action="store_true", help="extract audio as mp3")
    dl.add_argument("-o", "--outdir", help="download folder (default: ./downloads)")
    dl.add_argument("-q", "--queue", action="store_true", help="pick several videos")
    dl.add_argument("-n", "--count", type=int, help="number of search results")
    dl.add_argument("--max-height", type=int, help="cap video resolution")

    cfg = sub.add_parser("config", help="view or set persistent defaults")
    cfg.add_argument("--set", metavar="KEY=VALUE", nargs="+")
    cfg.add_argument("--show", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv if argv is not None else sys.argv[1:])
    try:
        cfg = _config.load()
        if args.command == "play":
            return _cmd_play(args, cfg)
        if args.command == "download":
            return _cmd_download(args, cfg)
        if args.command == "history":
            return _cmd_history(args, cfg)
        if args.command == "config":
            return _cmd_config(args)
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    return 0


def _cmd_play(args, cfg) -> int:
    audio_only = args.audio_only or bool(cfg.get("audio_only"))
    max_height = args.max_height or cfg.get("quality")
    player_bin = cfg.get("player")

    try:
        sources = _sources(args.query, args.count or cfg.get("results"), allow_multi=args.queue)
    except SelectionCancelled:
        return 0

    rc = 0
    for url, duration, channel in sources:
        rc = _play_url(
            url,
            audio_only=audio_only,
            max_height=max_height,
            player_bin=player_bin,
            duration=duration,
            channel=channel,
        )
    return rc


def _cmd_download(args, cfg) -> int:
    audio_only = args.audio_only or bool(cfg.get("audio_only"))
    max_height = args.max_height or cfg.get("quality")
    outdir = Path(args.outdir or cfg.get("download_dir", "downloads"))

    try:
        sources = _sources(args.query, args.count or cfg.get("results"), allow_multi=args.queue)
    except SelectionCancelled:
        return 0

    rc = 0
    for url, duration, channel in sources:
        try:
            rc = download.download(url, outdir=outdir, audio_only=audio_only, max_height=max_height)
        except Exception as exc:
            print(f"Could not download {url}: {exc}", file=sys.stderr)
            rc = 1
    return rc


def _cmd_history(args, cfg) -> int:
    if args.clear:
        history.clear()
        print("History cleared.")
        return 0

    entries = history.entries()
    if not entries:
        print("No history yet. Play something first.")
        return 0

    if args.num is not None:
        if not 1 <= args.num <= len(entries):
            print(f"Only {len(entries)} history entries.", file=sys.stderr)
            return 1
        entry = entries[args.num - 1]
        return _play_url(
            entry.url,
            audio_only=bool(cfg.get("audio_only")),
            max_height=cfg.get("quality"),
            player_bin=cfg.get("player"),
            duration=entry.duration,
            channel=entry.channel,
        )

    for i, entry in enumerate(entries, 1):
        suffix = []
        if entry.duration:
            suffix.append(_fmt_duration(entry.duration))
        if entry.channel:
            suffix.append(entry.channel)
        print(f"{i:>3}. {entry.title}" + (f"  [{' · '.join(suffix)}]" if suffix else ""))
    return 0


def _cmd_config(args) -> int:
    from ytwatch import config

    pairs = _config_pairs(args.set if args.set else [])
    if pairs is None:
        print("Expected KEY=VALUE, e.g. --set quality=720 or --set quality 720", file=sys.stderr)
        return 2

    if pairs:
        values: dict = {}
        for key, value in pairs:
            if key not in config.DEFAULTS:
                print(f"Unknown setting: {key}", file=sys.stderr)
                print(f"Known: {', '.join(sorted(config.DEFAULTS))}", file=sys.stderr)
                return 2
            values[key] = _coerce(value)
        config.save_user_config(values)
        print(f"Saved: {values}")

    if args.show or not pairs:
        cfg = config.load()
        for key in sorted(config.DEFAULTS):
            print(f"{key} = {cfg.get(key)!r}")
    return 0


def _config_pairs(tokens: list[str]) -> list[tuple[str, str]] | None:
    """Accept 'key=value' tokens or plain 'key value' pairs."""
    pairs: list[tuple[str, str]] = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if "=" in token:
            key, _, value = token.partition("=")
            pairs.append((key, value))
            i += 1
        elif i + 1 < len(tokens):
            pairs.append((token, tokens[i + 1]))
            i += 2
        else:
            return None
    return pairs


def _play_url(url, *, audio_only, max_height, player_bin, duration=None, channel=None) -> int:
    try:
        stream = player.resolve_stream(url, max_height=max_height)
        history.record(url, stream.title, duration=duration, channel=channel)
        return player.play(stream, audio_only=audio_only, player=player_bin)
    except player.NoPlayerFound as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except player.NoFfmpeg as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Could not play {url}: {exc}", file=sys.stderr)
        return 1


def _sources(query_tokens, count: int, *, allow_multi: bool):
    """Return [(url, duration, channel), ...] from a query or direct URL."""
    query = " ".join(query_tokens)

    if _looks_like_url(query):
        return [(query, None, None)]

    try:
        results = search(query, limit=max(1, count))
    except Exception as exc:
        print(f"Search failed: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    if not results:
        print("No results found.", file=sys.stderr)
        raise SystemExit(1)

    picked = choose(
        f"Search results ({len(results)})",
        [
            PickItem(
                label=r.title,
                subtitle=f"{r.duration_str}  ·  {r.channel or 'unknown'}",
                detail=_fmt_views(r.view_count),
                data=(r.url, r.duration, r.channel),
            )
            for r in results
        ],
        allow_multi=allow_multi,
    )
    return [item.data for item in picked]


def _fmt_views(count: int | None) -> str:
    if count is None:
        return ""
    if count >= 1_000_000:
        return f"{count / 1_000_000:.1f}M views"
    if count >= 1_000:
        return f"{count / 1_000:.0f}K views"
    return f"{count} views"


def _fmt_duration(seconds: int) -> str:
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _coerce(value: str):
    low = value.strip().lower()
    if low in ("true", "false"):
        return low == "true"
    if low in ("none", "null", ""):
        return None
    try:
        return int(value)
    except ValueError:
        return value


def _looks_like_url(text: str) -> bool:
    return text.startswith(("http://", "https://")) and " " not in text