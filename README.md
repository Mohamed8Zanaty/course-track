# course-track

Track your progress through YouTube course playlists from the CLI.

```bash
ct add "https://www.youtube.com/playlist?list=PL..."
ct list
ct show 1
ct done 5
ct show 1
```

## What it shows

For each playlist:

- **Count %** — watched videos / total videos
- **Time %** — watched duration / total duration
- **Remaining time** — total duration minus watched duration
- **Current video** — the first unwatched video, in playlist order

## No API key needed

`course-track` uses `yt-dlp` to read public playlists — the same
way a browser does. No Google Cloud project, no OAuth, no API key.
Just install and add a playlist.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Install system-wide

Use this if you just want to use `ct`, not develop it. `ct` will
work from any folder, and your data lives at
`~/.local/share/course-track/tracker.db`.

### Option A — pipx (recommended)

```bash
sudo dnf install pipx
pipx install git+https://github.com/Mohamed8Zanaty/course-track.git
ct --help
```

`pipx` installs the tool in its own isolated environment and puts
`ct` on your PATH. This is the cleanest way to install a CLI tool.

### Option B — pip, user install

```bash
pip install --user git+https://github.com/Mohamed8Zanaty/course-track.git
ct --help
```

Make sure `~/.local/bin` is in your PATH. If `ct: command not found`,
add this to your `~/.bashrc` and restart the terminal:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

### Option C — from source (for development)

```bash
git clone https://github.com/Mohamed8Zanaty/course-track.git
cd course-track
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
ct --help
```

Options A and B need the repo pushed to GitHub first. Option C
works right now from your local folder.

## Use it as a package

You don't have to use the CLI. A larger system can import
`coursetrack` as a library — the CLI is just a thin layer on top
of these same functions.

Install it as a library:

```bash
pip install git+https://github.com/Mohamed8Zanaty/course-track.git
```

Then use it from Python:

```python
from coursetrack import db
from coursetrack.models import Playlist
from coursetrack.progress import summarize
from coursetrack.youtube import fetch_playlist_data

# 1. Fetch a playlist — no API key, no login needed
url = "https://www.youtube.com/playlist?list=PL..."
meta, videos = fetch_playlist_data(url)

# 2. Save it — uses ~/.local/share/course-track/tracker.db by default
playlist = Playlist(
    id="PL...",
    title=meta["title"],
    url=url,
    channel_title=meta["channel_title"],
)

conn = db.connect()
db.upsert_playlist(conn, playlist, videos)

# 3. Mark a video watched, then read progress
db.set_watched(conn, playlist.id, 1, True)
saved = db.get_videos(conn, playlist.id)
progress = summarize(saved)

print(f"{progress.watched_count}/{progress.total_count}")
print(f"count: {progress.count_percent:.0f}%")
print(f"time: {progress.time_percent:.0f}%")
```

### Point it at your own database

By default the database is `~/.local/share/course-track/tracker.db`.
A larger system can override that in two ways:

```bash
# 1. Environment variable — for the CLI and for library use
COURSETRACK_DB_PATH=/data/myapp.db ct list
COURSETRACK_DATA_DIR=/data/course-track ct add "https://..."
```

```python
# 2. Pass a path directly — library use only
conn = db.connect(path="/data/myapp.db")
```

Importing `coursetrack` has no side effects — it doesn't create
a database, doesn't open a browser, and doesn't touch YouTube
until you call one of the functions above. That makes it safe
to import from a web server, a background job, or another CLI.

## Use it

```bash
ct add "https://www.youtube.com/playlist?list=PL..."
ct list
ct show 1        # show playlist #1, with progress bars
ct done 5        # mark video #5 (by position) as watched
ct done 1 2 3    # mark videos 1, 2 and 3 as watched
ct done 1-5      # mark videos 1 to 5 as watched
ct done 5 --ref 2  # mark video #5 in playlist #2 as watched
ct undone 5
ct sync 1        # re-fetch playlist 1, pick up new videos
ct remove 1
ct serve         # start the local server for the browser extension
```

## Project layout

```
src/coursetrack/
  cli.py        # Typer commands only
  youtube.py    # parse URLs, fetch playlists with yt-dlp
  db.py         # SQLite: playlists, videos, watched status
  models.py     # Playlist and Video dataclasses
  progress.py   # count % and time % math
  config.py     # where the DB lives
  server.py     # FastAPI local server for the browser extension
extension/
  manifest.json # Firefox Manifest V3
  background.js # forwards playback to the local server, queues when offline
  content.js    # tracks real watched time on YouTube
  popup.html    # popup UI
  popup.js      # popup status and add buttons
  README.md     # manual install guide for the extension
systemd/
  coursetrack.service # autostart the local server on login (Linux)
tests/
  test_progress.py
  test_youtube.py
  test_cli.py
```

The CLI is thin on purpose: later a web / desktop / Android UI can
reuse `youtube.py`, `db.py` and `progress.py` without touching `cli.py`.

## Data

Everything is local in `tracker.db` (SQLite) at
`~/.local/share/course-track/tracker.db` on Linux
(`platformdirs` picks the proper per-OS folder on Windows).
No data leaves your machine except the yt-dlp requests you make
to fetch playlist metadata.

## Browser extension (Firefox)

Track videos automatically, without `ct done`. The extension watches what you
actually watch on YouTube and reports it to a local server.

### 1. Install `ct` first

The extension does nothing on its own — it needs the local server.
Install the CLI system-wide first (see Install system-wide above),
then start the server:

```bash
ct serve
```

This starts the server on `http://127.0.0.1:8765` only. It never listens on
`0.0.0.0`, and it only touches your local coursetrack database.

Keep this terminal running while you watch, or set up autostart
(see Autostart below). If the server is down, the extension queues
playback events and sends them when the server is back.

### 2. Install the extension (permanent, for any user)

1. Download the signed `.xpi` file:
   [coursetrack signed .xpi](https://addons.mozilla.org/firefox/downloads/file/5378434/665294eb6cf84606924d-0.2.1.xpi)
2. In Firefox, go to `about:addons`
3. Click the gear icon (top right) → **Install Add-on From File...**
4. Pick the downloaded `.xpi` file
5. Click **Add**

The extension stays installed after a restart. No temporary add-on,
no developer mode needed.

The extension is currently distributed as **unlisted** on AMO, so it
is not searchable on addons.mozilla.org — use the direct download link
above. To make it public and searchable, change the distribution in
AMO to listed.

### 4. What it does

- Marks a video done at 90% watched, or when it ends
- Tracks real watched seconds — ads, pauses, and seeks don't count
- Handles YouTube navigation without a page reload
- Popup (click the coursetrack icon on a YouTube page) shows the current
  video's status, and can add the current playlist or just this video

### Notes

- Firefox-first: the manifest uses `background.scripts` and
  `host_permissions` for Firefox (Manifest V3). Chrome / Brave need
  `background.service_worker` instead, so a separate Chrome manifest is
  needed for that browser.
- The server allows extension origins `chrome-extension://` and
  `moz-extension://`, plus `http://127.0.0.1:8765` and `http://localhost:8765`.
- The extension declares `websiteActivity` and `websiteContent` data
  collection, because it has to read which YouTube video you are watching
  and send that to your local server only. No data is sent to any
  external server.

### Autostart (systemd, Linux)

To start the server automatically on login, instead of running
`ct serve` in a terminal:

```bash
mkdir -p ~/.config/systemd/user
cp systemd/coursetrack.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now coursetrack
curl http://127.0.0.1:8765/
```