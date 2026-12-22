#!/usr/bin/env bash
# One-command setup for ytwatch.
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$(pwd)"
VENV="$ROOT/.venv"

echo "→ Creating Python virtual environment..."
if ! python3 -m venv "$VENV"; then
    echo "Could not create the virtual environment. On Ubuntu/Debian, install python3-venv:" >&2
    echo "    sudo apt install python3-venv" >&2
    echo "Then run bash setup.sh again." >&2
    exit 1
fi

echo "→ Installing Python dependencies in .venv..."
"$VENV/bin/python" -m pip install -r "$ROOT/requirements.txt"

echo "→ Checking media player..."
if ! command -v mpv >/dev/null 2>&1 && ! command -v ffplay >/dev/null 2>&1; then
    echo "⚠ No player found. Install one with: sudo apt install mpv ffmpeg"
fi
if ! command -v ffmpeg >/dev/null 2>&1; then
    echo "⚠ ffmpeg is needed to mux separate video and audio streams."
fi

printf -v ALIAS_COMMAND '%q %q play' "$VENV/bin/python" "$ROOT/main.py"
printf -v ALIAS_LINE 'alias yt=%q' "$ALIAS_COMMAND"
if ! grep -qsFx "$ALIAS_LINE" "$HOME/.bashrc"; then
    printf '\n%s\n' "$ALIAS_LINE" >> "$HOME/.bashrc"
    echo "→ Added alias: yt (reload your shell: source ~/.bashrc)"
fi

echo "✓ Done. Try:"
echo '    source ~/.bashrc'
echo '    yt "some song" -a'
echo '    .venv/bin/python main.py --help'
