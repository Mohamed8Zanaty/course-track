import json
import math
import subprocess
import time
import signal
import os
import fcntl
from pathlib import Path
from .config import DATA_DIR
from uuid import uuid4

from dataclasses import dataclass
from urllib.parse import urlparse, parse_qs, urlencode
from urllib.request import Request, urlopen
from urllib.error import URLError


@dataclass
class Playback:
    video_id: str
    playlist_id: str | None
    title: str
    duration: float
    position: float
    status: str


class PlayerTracker:
    def __init__(
        self,
        player="streamtube",
        server="http://127.0.0.1:8765",
        verbose=False,
    ):
        self.player = player
        self.server = server.rstrip("/")
        self.verbose = verbose

        self.current = None
        self.watched = 0.0
        self.last_sample = 0.0
        self.last_sent = 0.0
        self.queue_path = DATA_DIR / "player-queue.json"
        self.pending = {}
        self.resume_known = False
        self.last_checkpoint = 0.0
        self.session_id = None
        self.event_seq = 0
        self.running = True
        self.saved_resume = 0
        self.resume_unlocked = False
        self.has_played = False

    def log(self, message):
        if self.verbose:
            print(f"[tracker] {message}", flush=True)

    def playerctl(self, *args):
        try:
            result = subprocess.run(
                ["playerctl", "-p", self.player, *args],
                capture_output=True,
                text=True,
                timeout=3,
            )
            if result.returncode == 0:
                return result.stdout.strip()
        except (OSError, subprocess.TimeoutExpired):
            pass

        return None

    def get_playback(self):
        url = self.playerctl("metadata", "xesam:url")

        if not url:
            return None

        parsed = urlparse(url)
        params = parse_qs(parsed.query)

        if parsed.hostname in (
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
        ):
            video_id = params.get("v", [None])[0]
        elif parsed.hostname == "youtu.be":
            video_id = parsed.path.strip("/")
        else:
            return None

        if not video_id:
            return None

        title = self.playerctl("metadata", "xesam:title")
        length = self.playerctl("metadata", "mpris:length")
        position = self.playerctl("position")
        status = self.playerctl("status")

        if url != self.playerctl("metadata", "xesam:url"):
            return None

        try:
            duration = float(length or 0) / 1_000_000
            position = float(position)

            if not all(map(math.isfinite, (duration, position))):
                return None

            if duration <= 0 or position < 0:
                return None

            if status not in ("Playing", "Paused", "Stopped"):
                return None

            return Playback(
                video_id=video_id,
                playlist_id=params.get("list", [None])[0],
                title=title or "",
                duration=duration,
                position=position,
                status=status,
            )
        except (ValueError, TypeError):
            return None

    def api(self, path, data=None):
        request = Request(
            self.server + path,
            data=json.dumps(data).encode() if data is not None else None,
            headers={"Content-Type": "application/json"},
        )

        try:
            with urlopen(request, timeout=3) as response:
                return json.load(response)
        except (URLError, OSError, ValueError):
            self.log("Server unavailable")
            return None

    def get_status(self, playback):
        params = {"video_id": playback.video_id}

        if playback.playlist_id:
            params["playlist_id"] = playback.playlist_id

        return self.api("/api/status?" + urlencode(params))

    def load_queue(self):
        if self.queue_path.exists():
            events = json.loads(self.queue_path.read_text())
            self.pending = {
                (e["session_id"], e["video_id"], e.get("playlist_id")): e
                for e in events
            }

    def save_queue(self):
        self.queue_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.queue_path.with_suffix(".tmp")
        with temp.open("w") as f:
            json.dump(list(self.pending.values()), f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, self.queue_path)
        fd = os.open(self.queue_path.parent, os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)

    def flush(self):
        for key, event in list(self.pending.items()):
            result = self.api("/api/playback", event)

            if result is None:
                break

            self.log(str(result))
            del self.pending[key]
            self.save_queue()

    def send(self, transmit=True):
        if self.current is None:
            return

        playback = self.current

        self.event_seq += 1

        event = {
            "event_seq": self.event_seq,
            "event_timestamp": time.time(),
            "session_id": self.session_id,
            "source": self.player,
            "is_playing": playback.status == "Playing",
            "video_id": playback.video_id,
            "playlist_id": playback.playlist_id,
            "title": playback.title,
            "current_time": round(playback.position),
            "duration": round(playback.duration),
            "watched_seconds": round(self.watched),
            "preserve_resume": not self.resume_unlocked,
            "is_finished": (
                playback.position / playback.duration >= 0.9
                or self.watched / playback.duration >= 0.9
            ),
        }

        key = (
            self.session_id,
            playback.video_id,
            playback.playlist_id,
        )
        self.pending[key] = event

        self.save_queue()
        self.last_checkpoint = time.monotonic()
        if transmit:
            self.flush()
            self.last_sent = time.monotonic()

    def update(self):
        playback = self.get_playback()
        now = time.monotonic()

        if playback is None:
            if self.current is not None:
                self.current.status = "Stopped"
                self.send()
                self.current = None

            if self.pending and now - self.last_sent >= 10:
                self.flush()
                self.last_sent = now

            return

        changed = (
            self.current is None
            or self.current.video_id != playback.video_id
            or self.current.playlist_id != playback.playlist_id
        )

        if changed:
            if self.current is not None:
                self.current.status = "Stopped"
                self.send()

            self.current = playback
            self.session_id = uuid4().hex
            self.event_seq = 0
            self.watched = 0.0
            self.saved_resume = 0
            self.resume_known = False
            self.resume_unlocked = False
            self.has_played = False
            self.last_sample = now

            self.flush()
            status = self.get_status(playback)

            self.log(f"Video: {playback.title}")

            if status:
                self.log(f"Tracked: {status.get('tracked', False)}")

                if status.get("tracked"):
                    self.resume_known = True
                    self.saved_resume = int(
                        status.get("resume_seconds", 0) or 0
                    )
                    self.resume_unlocked = (
                        self.saved_resume == 0
                        or playback.position >= self.saved_resume
                    )
                    self.log(
                        f"Saved resume: {self.saved_resume}s"
                    )
                    saved_watched = status.get("watched_seconds", 0) or 0
                    self.log(f"Saved watch time: {saved_watched}s")
                    self.log(f"Session: {self.session_id}")

            self.send()
            return

        elapsed = now - self.last_sample
        delta = playback.position - self.current.position

        if (
            self.current.status == "Playing"
            and playback.status == "Playing"
            and 0 < delta <= elapsed * 2.1 + 0.5
        ):
            self.watched += delta
            self.has_played = True

        if self.resume_known and self.has_played and playback.position >= self.saved_resume:
            self.resume_unlocked = True

        if self.has_played and (
            delta < -2 or delta > elapsed * 2.1 + 0.5
        ):
            self.resume_unlocked = True

        status_changed = playback.status != self.current.status

        self.current = playback
        self.last_sample = now

        if status_changed or now - self.last_sent >= 10:
            if not self.resume_known:
                status = self.get_status(playback)
                if status and status.get("tracked"):
                    self.resume_known = True
                    self.saved_resume = int(status.get("resume_seconds") or 0)
                    self.resume_unlocked |= playback.position >= self.saved_resume
            self.send()
        elif now - self.last_checkpoint >= 2:
            self.send(transmit=False)

    def stop(self, signum=None, frame=None):
        self.running = False

    def run(self):
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        with (DATA_DIR / "player-tracker.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print("CourseTrack tracker already running.")
                return
            self.load_queue()
            self.flush()
            self._run_locked()

    def _run_locked(self):
        print(f"Tracking {self.player}...", flush=True)

        signal.signal(signal.SIGTERM, self.stop)
        signal.signal(signal.SIGINT, self.stop)

        try:
            while self.running:
                self.update()
                time.sleep(1)
        finally:
            if self.current is not None:
                self.current.status = "Stopped"
                self.send()

            self.flush()
            print("\nTracker stopped.", flush=True)
