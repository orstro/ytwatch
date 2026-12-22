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
.venv/bin/python main.py play "rick astley never gonna"     # search → pick → play
.venv/bin/python main.py play "my playlist" -q -a           # pick many, audio-only queue
.venv/bin/python main.py play https://youtube.com/watch?v=...   # direct URL
.venv/bin/python main.py download "song" -a                 # grab audio as mp3
.venv/bin/python main.py history                            # what you watched
.venv/bin/python main.py history 2                          # play #2 again
.venv/bin/python main.py config --set quality 720           # persist defaults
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
bash setup.sh                    # creates .venv, installs deps, adds yt alias
source ~/.bashrc
yt "some song"
```

If Ubuntu/Debian cannot create the virtual environment, install the prerequisite:

```sh
sudo apt install python3-venv mpv ffmpeg
bash setup.sh
```

To install manually instead:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### Run the tests

```sh
.venv/bin/python -m unittest discover -s tests
```

### Troubleshooting

- **Python installation errors** on Debian/Ubuntu: setup now installs dependencies
  inside `.venv`, not system Python. Install `python3-venv` if needed.
- **Outdated yt-dlp**: youtube breaks old versions (symptom: "Requested
  format is not available"). Refresh with
  `.venv/bin/python -m pip install -U yt-dlp`.
- **No player**: `sudo apt install mpv ffmpeg` (ffplay ships with ffmpeg).