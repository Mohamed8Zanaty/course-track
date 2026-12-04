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

## Use it

```bash
ct add "https://www.youtube.com/playlist?list=PL..."
ct list
ct show 1        # show playlist #1, with progress bars
ct done 5        # mark video #5 (by position) as watched
ct done 5 2      # mark video #5 in playlist #2 as watched
ct undone 5
ct sync 1        # re-fetch playlist 1, pick up new videos
ct remove 1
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
```

The CLI is thin on purpose: later a web / desktop / Android UI can
reuse `youtube.py`, `db.py` and `progress.py` without touching `cli.py`.

## Data

Everything is local in `tracker.db` (SQLite) in this folder.
No data leaves your machine except the yt-dlp requests you make
to fetch playlist metadata.