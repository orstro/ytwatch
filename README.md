# ytwatch

A Python terminal application for watching YouTube videos from the command
line. No browser, no GUI — search, select, and stream from your terminal.
Lightweight: ~1s startup + one HTTP request, versus a full browser tab.

## Features

- **Play** — `ytwatch play "song name"` search → arrow-key picker → stream
- **Queue mode** — `-q` toggles, pick several videos, play back-to-back
- **Audio only** — `-a` streams the audio track (great for music)
- **Download** — `ytwatch download` saves video (mp4) or audio (mp3) to disk
- **History** — everything you watched, replayable (`ytwatch history 3`)
- **Config** — persistent defaults via `ytwatch config --set quality 720`
- **Quality cap** — `--max-height 720` (default 1080)
- **URLs** — paste any YouTube link directly instead of searching

## Usage

```sh
python3 main.py play "rick astley never gonna"     # search → pick → play
python3 main.py play "my playlist" -q -a           # pick many, audio-only queue
python3 main.py play https://youtube.com/watch?v=...   # direct URL
python3 main.py download "song" -a                 # grab audio as mp3
python3 main.py history                            # what you watched
python3 main.py history 2                          # play #2 again
python3 main.py config --set quality 720           # persist defaults
```

Picker keys: `↑/↓` or `j/k` move · `space` toggle (queue) · `Enter` play ·
`q` quit. When stdin isn't a TTY it falls back to numbered input.

## Project layout

```
ytwatch/
├── main.py              # entry point
├── requirements.txt
├── setup.sh             # one-command setup (deps + yt alias)
├── ytwatch/
│   ├── cli.py           # commands + wiring
│   ├── search.py        # yt-dlp flat search
│   ├── player.py        # stream resolve + mpv/ffplay dispatch (ffmpeg mux)
│   ├── ui.py            # rich TUI list picker
│   ├── download.py      # yt-dlp downloads (mp4 / mp3)
│   ├── history.py       # playback history (XDG data dir)
│   └── config.py        # ~/.config/ytwatch/config.json
└── tests/               # stdlib unittest suite (no extra deps)
```

## Dependencies

- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — search, streams, downloads
- [rich](https://github.com/Textualize/rich) — terminal rendering
- System binaries: **mpv** (preferred player) or **ffplay** (from ffmpeg),
  plus **ffmpeg** to mux split streams and convert audio

### Install

```sh
./setup.sh                       # installs deps, checks player, adds `yt` alias
python3 -m pip install -r requirements.txt   # or manually
```

### Run the tests

```sh
python3 -m unittest discover -s tests
```

### Troubleshooting

- **PEP 668** on Debian/Ubuntu: pip may refuse system installs. Use the
  `--user --break-system-packages` route shown in setup.sh, or a venv.
- **Outdated yt-dlp**: youtube breaks old versions (symptom: "Requested
  format is not available"). Refresh with
  `python3 -m pip install -U --user --break-system-packages yt-dlp`.
- **No player**: `sudo apt install mpv ffmpeg` (ffplay ships with ffmpeg).