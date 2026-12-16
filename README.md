# CourseTrack

**Track your learning. Stay consistent. Finish your courses.**

CourseTrack is a free, open-source learning progress tracker for YouTube courses, featuring a modern desktop application, a powerful command-line interface, and automatic progress tracking through a Firefox extension.

No accounts. No API keys. No cloud storage.

![Version](https://img.shields.io/badge/version-0.3.0-8B5CF6)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/platform-Linux-orange)
![License](https://img.shields.io/badge/license-MIT-green)
![Qt](https://img.shields.io/badge/GUI-PySide6-41CD52)

---

## Screenshots

### Dashboard

![Dashboard](docs/screenshots/overview.png)

### Course Library

![Course Library](docs/screenshots/library.png)

### Course Details

![Course Details](docs/screenshots/details.png)

### Settings

![Settings](docs/screenshots/settings.png)

---

## Features

### Desktop Application

- Clean and modern user interface.
- Dashboard with learning statistics.
- Continue learning from your next unwatched lesson.
- Course library with search, filtering, and sorting.
- Import YouTube playlists and individual videos.
- Mark lessons as watched or unwatched.
- Synchronize courses with YouTube.
- Separate completed courses.
- Automatic progress updates.
- Multiple color themes.
- Compact mode.
- Keyboard shortcuts.
- Persistent application preferences.

### Command-Line Interface

- Add and manage YouTube playlists.
- Display course progress.
- Mark individual lessons or ranges as watched.
- Synchronize and remove courses.
- Start the automatic tracking server.
- Access your learning progress from any terminal.

### Automatic Tracking

- Firefox browser integration.
- Automatically detect tracked YouTube videos.
- Track watched time.
- Mark videos as completed automatically.
- Queue playback events when the local server is unavailable.
- Add playlists and individual videos directly from the extension.

### Privacy

- Local SQLite database.
- No Google API key required.
- No OAuth or account registration.
- No external analytics or cloud storage.
- Local communication between the browser extension and tracking server.

---

## Progress Tracking

CourseTrack provides four important learning metrics:

| Metric | Description |
|---|---|
| Count % | Watched lessons divided by total lessons |
| Time % | Completed lesson duration divided by total course duration |
| Remaining time | Total duration of unfinished lessons |
| Next lesson | The first unwatched lesson in course order |

Progress is shared between the desktop application, CLI, and browser extension.

---

## Installation

### Requirements

- Python 3.10 or newer.
- A Python version supported by PySide6 for the desktop application.
- pipx.
- Git.
- Linux desktop environment for the desktop launcher.
- systemd for automatic server startup.
- Firefox for automatic browser tracking.

### Quick Installation — Recommended

Install pipx for your distribution.

**Fedora:**

```bash
sudo dnf install pipx git
```

**Arch Linux:**

```bash
sudo pacman -S python-pipx git
```

Clone the repository and run the installer:

```bash
git clone https://github.com/Mohamed8Zanaty/course-track.git
cd course-track
chmod +x install.sh
./install.sh
```

The installer configures:

- CourseTrack desktop application.
- Command-line interface.
- Desktop application launcher.
- Automatic tracking service, when systemd is available.

Launch CourseTrack from your application menu or run:

```bash
coursetrack
```

If the command is not found, run `pipx ensurepath` and restart your terminal session.

### Manual Installation

Install the CLI and GUI:

```bash
pipx install 'course-track[gui] @ git+https://github.com/Mohamed8Zanaty/course-track.git'
```

Launch the application:

```bash
coursetrack
```

### CLI-Only Installation

If you prefer the terminal and do not need the graphical interface:

```bash
pipx install git+https://github.com/Mohamed8Zanaty/course-track.git
```

Verify the installation:

```bash
ct --help
```

---

## Getting Started

### Desktop Application

1. Launch CourseTrack.
2. Open **My courses**.
3. Click **Add course**.
4. Paste a YouTube playlist or video URL.
5. Import the course.
6. Select a course and start learning.

You can manually mark lessons as completed or install the Firefox extension to track progress automatically.

### Command-Line Interface

Add a playlist:

```bash
ct add "https://www.youtube.com/playlist?list=PL..."
```

List your courses:

```bash
ct list
```

View course details:

```bash
ct show 1
```

Mark a lesson as completed:

```bash
ct done 5
```

---

## CLI Reference

| Command | Description |
|---|---|
| `ct --help` | Show available commands |
| `ct add URL` | Add a YouTube playlist |
| `ct list` | List tracked courses |
| `ct show 1` | Show course details |
| `ct done 5` | Mark lesson 5 as watched |
| `ct done 1 2 3` | Mark multiple lessons |
| `ct done 1-5` | Mark a range of lessons |
| `ct done 5 --ref 2` | Mark lesson 5 in course 2 |
| `ct undone 5` | Mark lesson 5 as unwatched |
| `ct sync 1` | Synchronize course metadata |
| `ct remove 1` | Remove a course |
| `ct serve` | Start the local tracking server |

---

## Keyboard Shortcuts

| Shortcut | Action |
|---|---|
| Ctrl + 1 | Overview |
| Ctrl + 2 | My courses |
| Ctrl + 3 | Completed courses |
| Ctrl + , | Settings |
| Ctrl + N | Add a course |
| Ctrl + R | Refresh |
| Ctrl + Q | Quit |

---

## Firefox Extension

The CourseTrack Firefox extension automatically tracks your learning progress while you watch YouTube.

### 1. Start the Local Server

If you used the automated installer on a systemd-based distribution, the server should already be configured.

Otherwise, start it manually:

```bash
ct serve
```

The server listens locally at:

```text
http://127.0.0.1:8765
```

Verify that it is running:

```bash
curl http://127.0.0.1:8765/
```

Expected response:

```json
{"status":"ok","service":"coursetrack"}
```

### 2. Install the Extension

Download the signed Firefox extension:

**[Download CourseTrack for Firefox](https://addons.mozilla.org/firefox/downloads/file/5378434/665294eb6cf84606924d-0.2.1.xpi)**

To install from a downloaded file:

1. Open Firefox.
2. Navigate to `about:addons`.
3. Click the gear icon.
4. Select **Install Add-on From File...**
5. Select the downloaded `.xpi` file.
6. Click **Add**.

The signed extension remains installed after restarting Firefox.

The extension is currently distributed as an unlisted Mozilla add-on.

### 3. Start Learning

Open a tracked YouTube video and watch it normally.

The extension:

- Reports playback progress to the local server.
- Tracks watched seconds.
- Excludes detected advertisements and paused playback.
- Marks videos as completed when the server's completion conditions are met.
- Handles YouTube navigation without a full page reload.
- Queues playback events when the server is unavailable.

The server marks a video as completed when its reported playback position or watched time reaches 90%, or when playback finishes.

Progress updates automatically in the desktop application when automatic refresh is enabled.

### Automatic Server Startup

To manually configure automatic startup on Linux:

```bash
mkdir -p ~/.config/systemd/user
cp systemd/coursetrack.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now coursetrack
```

Check the service:

```bash
systemctl --user status coursetrack
```

Restart the service:

```bash
systemctl --user restart coursetrack
```

Stop the service:

```bash
systemctl --user stop coursetrack
```

### Browser Compatibility

The extension is currently designed for Firefox. Chromium-based browsers require a compatible extension manifest.

---

## Architecture

CourseTrack uses a shared Python backend for all interfaces.

```mermaid
flowchart TD
    GUI[Desktop GUI - PySide6]
    CLI[CLI - Typer and Rich]
    EXT[Firefox Extension]
    SERVER[Local FastAPI Server]
    CORE[CourseTrack Python Backend]
    DB[(SQLite Database)]
    YT[YouTube Metadata - yt-dlp]

    GUI --> CORE
    CLI --> CORE
    EXT --> SERVER
    SERVER --> CORE
    CORE --> DB
    CORE --> YT
```

The desktop application and CLI reuse the same backend modules for database access, metadata retrieval, and progress calculations.

The Firefox extension communicates with the local FastAPI server rather than accessing the database directly.

---

## Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Desktop GUI | PySide6 / Qt |
| CLI | Typer |
| Terminal formatting | Rich |
| Database | SQLite |
| Local API | FastAPI |
| API server | Uvicorn |
| YouTube metadata | yt-dlp |
| Browser extension | JavaScript / Manifest V3 |
| Data directories | platformdirs |
| Automatic startup | systemd |
| Package installation | pipx |
| Testing | pytest |

---

## Project Structure

```text
course-track/
├── src/
│   └── coursetrack/
│       ├── cli.py
│       ├── config.py
│       ├── db.py
│       ├── models.py
│       ├── progress.py
│       ├── server.py
│       ├── youtube.py
│       └── gui/
│           ├── app.py
│           ├── main_window.py
│           ├── services.py
│           ├── preferences.py
│           ├── theme.py
│           ├── icons.py
│           ├── watcher.py
│           ├── workers.py
│           ├── dialogs/
│           ├── pages/
│           ├── widgets/
│           └── styles/
├── extension/
├── systemd/
├── tests/
├── docs/
│   └── screenshots/
├── install.sh
├── uninstall.sh
├── pyproject.toml
├── README.md
└── LICENSE
```

---

## Use CourseTrack as a Python Library

CourseTrack can also be integrated into other Python applications without using its CLI or desktop interface.

Install the package inside your Python environment:

```bash
pip install git+https://github.com/Mohamed8Zanaty/course-track.git
```

Example:

```python
from contextlib import closing

from coursetrack import db
from coursetrack.models import Playlist
from coursetrack.progress import summarize
from coursetrack.youtube import (
    fetch_playlist_data,
    parse_playlist_id,
)

url = "https://www.youtube.com/playlist?list=PL..."

meta, videos = fetch_playlist_data(url)

playlist = Playlist(
    id=parse_playlist_id(url),
    title=meta["title"],
    url=url,
    channel_title=meta["channel_title"],
)

with closing(db.connect()) as conn:
    db.upsert_playlist(conn, playlist, videos)
    db.set_watched(conn, playlist.id, 1, True)

    saved = db.get_videos(conn, playlist.id)
    progress = summarize(saved)

    print(f"{progress.watched_count}/{progress.total_count}")
    print(f"Count: {progress.count_percent:.1f}%")
    print(f"Time: {progress.time_percent:.1f}%")
```

Replace the example URL with a valid YouTube playlist URL.

Importing the package does not create a database, launch a browser, or retrieve YouTube metadata until the corresponding functions are called.

---

## Data Storage

CourseTrack stores learning progress locally in SQLite.

Default database location on Linux:

```text
~/.local/share/course-track/tracker.db
```

The data directory is independent of the installation directory, so updating or uninstalling the application does not normally delete your learning progress.

### Custom Database Location

Override the database path:

```bash
COURSETRACK_DB_PATH=/data/myapp.db ct list
```

Override the data directory:

```bash
COURSETRACK_DATA_DIR=/data/course-track ct list
```

Or specify a database path directly from Python:

```python
conn = db.connect(path="/data/myapp.db")
```

When using a custom database, configure the same location for the GUI, CLI, and tracking service.

---

## Privacy and Security

CourseTrack does not require a Google account, Google Cloud project, OAuth credentials, or a YouTube API key.

- Learning progress is stored locally.
- The tracking server listens on the loopback interface only.
- The browser extension sends playback information to the local server.
- YouTube metadata is retrieved using yt-dlp.
- CourseTrack does not upload learning progress to an external analytics or cloud service.

The Firefox extension declares website activity and website content permissions because it needs to identify YouTube videos and observe playback.

---

## Development

Clone the repository:

```bash
git clone https://github.com/Mohamed8Zanaty/course-track.git
cd course-track
```

Create a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

Install development and GUI dependencies:

```bash
pip install -e ".[dev,gui]"
```

Run the desktop application:

```bash
python -m coursetrack.gui.app
```

Run the CLI:

```bash
ct --help
```

Start the tracking server:

```bash
ct serve
```

Run tests:

```bash
python -m pytest -q
```

Check Python syntax:

```bash
python -m compileall -q src/coursetrack
```

### Build the Package

```bash
pip install build
python -m build
```

The wheel and source distribution are generated in `dist/`.

---

## Uninstallation

From the cloned repository:

```bash
./uninstall.sh
```

The uninstaller removes:

- Desktop application.
- CLI commands.
- Pipx virtual environment.
- Desktop launcher.
- Automatic tracking service.

Your courses, progress, and application preferences are preserved.

The Firefox extension can be removed separately through Firefox's add-on manager.

---

## Known Limitations

- Automatic browser tracking currently targets Firefox.
- Automatic tracking requires the local server to be running.
- Untracked videos are ignored.
- YouTube metadata retrieval depends on yt-dlp and YouTube availability.
- The desktop installer currently targets Linux.
- Learning progress is stored locally and is not synchronized across devices.

---

## Contributing

Contributions, bug reports, and suggestions are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Implement and test your changes.
4. Submit a pull request.

Please keep the application simple, lightweight, and focused on learning progress.

---

## License

CourseTrack is released under the MIT License.

See [LICENSE](LICENSE) for details.

## Author

Developed by [Mohamed Zanaty](https://github.com/Mohamed8Zanaty).

---

**CourseTrack — One lesson at a time.**

If you find this project useful, consider giving it a star on GitHub.