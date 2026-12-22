"""Terminal list picker.

Keyboard-driven with arrow keys / j-k and Enter, rendered via rich.
When stdin is not a TTY (e.g. piping input), falls back to a numbered
prompt so it stays scriptable.

`choose` always returns a list of picked items. In single-select mode that
list has exactly one element; in multi-select mode it may contain several.
"""

import os
import select
import sys
import termios
import tty
from dataclasses import dataclass

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text


class SelectionCancelled(Exception):
    """Raised when the user aborts the picker."""


@dataclass
class PickItem:
    label: str
    subtitle: str | None = None
    detail: str | None = None
    data: object = None


def choose(title: str, items: list[PickItem], *, allow_multi: bool = False) -> list[PickItem]:
    """Let the user pick one or more items. Raises SelectionCancelled."""
    if not items:
        raise SelectionCancelled()

    if len(items) == 1:
        return [items[0]]

    if not sys.stdin.isatty():
        return _prompt_choose(title, items, allow_multi=allow_multi)

    console = Console()
    selected = 0
    toggled: set[int] = set()
    live = Live(console=console, auto_refresh=False)
    old_attrs = None
    try:
        old_attrs = _cbreak_on()
        live.start()
        while True:
            live.update(_render(title, items, selected, toggled, allow_multi), refresh=True)
            key = _read_key()
            if key in ("UP", "k"):
                selected = (selected - 1) % len(items)
            elif key in ("DOWN", "j"):
                selected = (selected + 1) % len(items)
            elif key in ("PAGE_UP", "HOME"):
                selected = 0
            elif key in ("PAGE_DOWN", "END"):
                selected = len(items) - 1
            elif key in (" ", "ENTER") and allow_multi:
                if key == " ":
                    if selected in toggled:
                        toggled.discard(selected)
                    else:
                        toggled.add(selected)
                else:  # ENTER confirms selection
                    chosen = [items[i] for i in sorted(toggled)]
                    return chosen if chosen else [items[selected]]
            elif key == "ENTER":
                return [items[selected]]
            elif key in ("ESC", "q", "Q", "CTRL_C"):
                raise SelectionCancelled()
    finally:
        try:
            live.stop()
        finally:
            if old_attrs is not None:
                _cbreak_off(old_attrs)


def _render(
    title: str,
    items: list[PickItem],
    selected: int,
    toggled: set[int],
    allow_multi: bool,
) -> Panel:
    table = Table(show_header=False, box=None, pad_edge=False)
    if allow_multi:
        table.add_column(width=3, no_wrap=True)
    table.add_column(justify="right", width=6, no_wrap=True)
    table.add_column(width=8, justify="right", no_wrap=True)
    table.add_column()
    table.add_column(justify="right", style="dim", no_wrap=True)

    for i, item in enumerate(items):
        sel = i == selected
        marker = "> " if sel else "  "

        if allow_multi:
            box = Text("× ", style="bold cyan") if i in toggled else Text("  ")
            rows = [box]
        else:
            rows = []

        num = Text(f"{marker}{i + 1:>3}")
        num.stylize("cyan bold reverse" if sel else "dim")

        duration, channel = _split_subtitle(item.subtitle)
        dur = Text(duration, style="dim")

        label = Text(item.label, no_wrap=True, overflow="ellipsis")
        right = Text(item.detail or "", style="dim")

        if sel:
            dur.stylize("reverse")
            right.stylize("reverse")
            label.stylize("reverse")

        table.add_row(*rows, num, dur, label, right)

    hint = (
        "[dim]↑/↓ or j/k move · space toggle · Enter play · q quit[/dim]"
        if allow_multi
        else "[dim]↑/↓ or j/k move · Enter play · q quit[/dim]"
    )
    table.caption = hint
    return Panel(table, title=title, border_style="cyan")


def _split_subtitle(subtitle: str | None) -> tuple[str, str]:
    if not subtitle:
        return "", ""
    if "  ·  " in subtitle:
        left, _, right = subtitle.partition("  ·  ")
        return left, right
    return subtitle, ""


def _read_key() -> str:
    def _read(timeout: float | None = None) -> bytes | None:
        if timeout is not None and not select.select([sys.stdin], [], [], timeout)[0]:
            return None
        return os.read(sys.stdin.fileno(), 1)

    ch = _read()
    if ch is None:
        return ""
    if ch == b"\x03":
        return "CTRL_C"
    if ch in (b"\r", b"\n"):
        return "ENTER"
    if ch == b" ":
        return " "

    if ch != b"\x1b":
        try:
            return ch.decode("utf-8", errors="ignore")
        except Exception:
            return ""

    seq = b""
    while len(seq) < 6:
        part = _read(0.05)
        if part is None:
            break
        seq += part

    return {
        b"[A": "UP",
        b"[B": "DOWN",
        b"[C": "RIGHT",
        b"[D": "LEFT",
        b"[5~": "PAGE_UP",
        b"[6~": "PAGE_DOWN",
        b"[H": "HOME",
        b"[F": "END",
    }.get(seq, "ESC")


def _cbreak_on():
    fd = sys.stdin.fileno()
    attrs = termios.tcgetattr(fd)
    tty.setcbreak(fd)
    return attrs


def _cbreak_off(attrs) -> None:
    termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, attrs)


def _parse_choice(raw: str, size: int) -> tuple[int, ...] | None:
    """Parse '3', '1,4,7', '1-3' style input into 0-based indices."""
    if not raw:
        return None
    result: list[int] = []
    for token in raw.replace(" ", "").split(","):
        if not token:
            continue
        if "-" in token:
            lo_s, _, hi_s = token.partition("-")
            try:
                lo, hi = int(lo_s), int(hi_s)
            except ValueError:
                return None
            for n in range(lo, hi + 1):
                if 1 <= n <= size:
                    result.append(n - 1)
        else:
            try:
                n = int(token)
            except ValueError:
                return None
            if not 1 <= n <= size:
                return None
            result.append(n - 1)
    return tuple(dict.fromkeys(result)) if result else None


def _prompt_choose(title: str, items: list[PickItem], *, allow_multi: bool) -> list[PickItem]:
    """Numbered fallback for non-interactive stdin."""
    print(title)
    for i, item in enumerate(items):
        subtitle = f" [{item.subtitle}]" if item.subtitle else ""
        detail = f"  ({item.detail})" if item.detail else ""
        print(f"  {i + 1:>2}. {item.label}{subtitle}{detail}")

    prompt = f"[1-{len(items)} comma/range for multi] pick: " if allow_multi else f"[1-{len(items)}] pick: "

    while True:
        try:
            raw = input(prompt).strip()
        except (EOFError, KeyboardInterrupt):
            raise SelectionCancelled()
        parsed = _parse_choice(raw, len(items)) if raw else None
        if parsed is None:
            continue
        return [items[i] for i in parsed]