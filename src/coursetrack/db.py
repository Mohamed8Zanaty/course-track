import sqlite3
from pathlib import Path
from datetime import datetime, timezone

from . import config
from .models import Playlist, Video

SCHEMA = """
CREATE TABLE IF NOT EXISTS playlists (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    url TEXT NOT NULL,
    channel_title TEXT NOT NULL DEFAULT '',
    kind TEXT NOT NULL DEFAULT 'playlist'
);
CREATE TABLE IF NOT EXISTS videos (
    id TEXT NOT NULL,
    playlist_id TEXT NOT NULL,
    position INTEGER NOT NULL,
    title TEXT NOT NULL,
    duration_seconds INTEGER NOT NULL DEFAULT 0,
    watched_seconds INTEGER NOT NULL DEFAULT 0,
    resume_seconds INTEGER NOT NULL DEFAULT 0,
    is_watched INTEGER NOT NULL DEFAULT 0,
    watched_at TEXT,
    PRIMARY KEY (id, playlist_id),
    FOREIGN KEY (playlist_id) REFERENCES playlists(id)
);
CREATE INDEX IF NOT EXISTS idx_videos_playlist
    ON videos (playlist_id, position);

CREATE TABLE IF NOT EXISTS playback_sessions (
    session_id TEXT NOT NULL,
    source TEXT NOT NULL,
    video_id TEXT NOT NULL,
    playlist_id TEXT NOT NULL,
    watched_seconds INTEGER NOT NULL DEFAULT 0,
    updated_at REAL NOT NULL,
    PRIMARY KEY (session_id, video_id, playlist_id),
    FOREIGN KEY (video_id, playlist_id)
        REFERENCES videos(id, playlist_id)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS playback_active (
    video_id TEXT NOT NULL,
    playlist_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    updated_at REAL NOT NULL,
    PRIMARY KEY (video_id, playlist_id),
    FOREIGN KEY (video_id, playlist_id)
        REFERENCES videos(id, playlist_id)
        ON DELETE CASCADE
);

"""

def connect(path=config.DB_PATH):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    columns = [r[1] for r in conn.execute("PRAGMA table_info(videos)")]
    if "resume_seconds" not in columns:
        conn.execute(
            "ALTER TABLE videos ADD COLUMN resume_seconds INTEGER NOT NULL DEFAULT 0"
        )
        conn.commit()
    if "watched_seconds" not in columns:
        conn.execute(
            "ALTER TABLE videos ADD COLUMN watched_seconds INTEGER NOT NULL DEFAULT 0"
        )
        conn.commit()
    columns = [r[1] for r in conn.execute("PRAGMA table_info(playlists)")]
    if "kind" not in columns:
        conn.execute(
            "ALTER TABLE playlists ADD COLUMN kind TEXT NOT NULL DEFAULT 'playlist'"
        )
        conn.commit()
    columns = [
        r[1] for r in conn.execute("PRAGMA table_info(videos)")
    ]

    if "last_event_at" not in columns:
        conn.execute(
            "ALTER TABLE videos ADD COLUMN "
            "last_event_at REAL NOT NULL DEFAULT 0"
        )

    columns = [
        r[1] for r in conn.execute(
            "PRAGMA table_info(playback_sessions)"
        )
    ]

    if "last_event_seq" not in columns:
        conn.execute(
            "ALTER TABLE playback_sessions ADD COLUMN "
            "last_event_seq INTEGER NOT NULL DEFAULT 0"
        )

    conn.commit()
    return conn

def _row_to_playlist(row) -> Playlist:
    return Playlist(
        id=row["id"],
        title=row["title"],
        url=row["url"],
        channel_title=row["channel_title"],
        kind=row["kind"],
    )

def _row_to_video(row) -> Video:
    return Video(
        id=row["id"],
        playlist_id=row["playlist_id"],
        position=row["position"],
        title=row["title"],
        duration_seconds=row["duration_seconds"],
        is_watched=bool(row["is_watched"]),
        watched_at=row["watched_at"],
        resume_seconds=row["resume_seconds"],
    )

def upsert_playlist(conn, playlist: Playlist, videos: list[dict]) -> None:
    conn.execute(
        """
        INSERT INTO playlists
            (id, title, url, channel_title, kind)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            title = excluded.title,
            url = excluded.url,
            channel_title = excluded.channel_title,
            kind = excluded.kind
        """,
        (
            playlist.id,
            playlist.title,
            playlist.url,
            playlist.channel_title,
            playlist.kind,
        ),
    )
    for video in videos:
        conn.execute(
            """
            INSERT INTO videos
                (id, playlist_id, position, title, duration_seconds)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(id, playlist_id) DO UPDATE SET
                position = excluded.position,
                title = excluded.title,
                duration_seconds = excluded.duration_seconds
            """,
            (
                video["id"],
                playlist.id,
                video["position"],
                video["title"],
                video["duration_seconds"],
            ),
        )
    conn.commit()

def list_playlists(conn) -> list[Playlist]:
    rows = conn.execute("SELECT * FROM playlists ORDER BY title").fetchall()
    return [_row_to_playlist(r) for r in rows]

def get_playlist(conn, ref: str) -> Playlist | None:
    row = conn.execute("SELECT * FROM playlists WHERE id = ?", (ref,)).fetchone()
    if row:
        return _row_to_playlist(row)
    if ref.isdigit():
        Playlists = list_playlists(conn)
        idx = int(ref) - 1
        if 0 <= idx < len(Playlists):
            return Playlists[idx]
        return None

def get_videos(conn, playlist_id: str) -> list[Video]:
    rows = conn.execute(
        "SELECT * FROM videos WHERE playlist_id = ? ORDER BY position",
        (playlist_id,),
    ).fetchall()
    return [_row_to_video(r) for r in rows]
def get_video_by_position(conn, playlist_id: str, position: int) -> Video | None:
    row = conn.execute(
        "SELECT * FROM videos WHERE playlist_id = ? AND position = ?",
        (playlist_id, position),
    ).fetchone()
    return _row_to_video(row) if row else None


def set_watched(conn, playlist_id: str, position: int, watched: bool) -> bool:
    watched_at = (
        datetime.now(timezone.utc).isoformat() if watched else None
    )
    cur = conn.execute(
        "UPDATE videos SET is_watched = ?, watched_at = ?, resume_seconds = 0"
        " WHERE playlist_id = ? AND position = ?",
        (1 if watched else 0, watched_at, playlist_id, position),
    )
    conn.commit()
    return cur.rowcount > 0

def delete_playlist(conn, playlist_id: str) -> None:
    conn.execute("DELETE FROM videos WHERE playlist_id = ?", (playlist_id,))
    conn.execute("DELETE FROM playlists WHERE id = ?", (playlist_id,))
    conn.commit()
