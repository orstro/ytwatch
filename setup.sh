#!/usr/bin/env bash
# One-command setup for ytwatch.
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$(pwd)"

echo "→ Installing Python dependencies (user site)..."
python3 -m pip install --user --break-system-packages -r requirements.txt

echo "→ Checking media player..."
if command -v mpv >/dev/null 2>&1; then
    PLAYER=mpv
elif command -v ffplay >/dev/null 2>&1; then
    PLAYER=ffplay
else
    echo "⚠ No player found. Install one with: sudo apt install mpv"
fi

if ! grep -qs "alias yt=" ~/.bashrc; then
    printf "alias yt='python3 %s/main.py play'\n" "$ROOT" >> ~/.bashrc
    echo "→ Added alias: yt (reload your shell: source ~/.bashrc)"
fi

echo "✓ Done. Try:"
echo "    yt \"some song\" -a          # audio-only playback"
echo "    python3 main.py --help      # all commands"