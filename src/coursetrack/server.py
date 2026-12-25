import time

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from . import db, youtube
from .models import Playlist
from .progress import summarize

app = FastAPI(title="coursetrack")

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"(chrome-extension|moz-extension)://.*",
    allow_origins=["http://127.0.0.1:8765", "http://localhost:8765"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def health():
    return {"status": "ok", "service": "coursetrack"}

class PlaybackEvent(BaseModel):
    video_id: str
    playlist_id: str | None = None
    title: str = ""
    current_time: float = Field(default=0, ge=0, lt=2**63, allow_inf_nan=False)
    duration: float = 0
    watched_seconds: int = 0
    is_finished: bool = False
    preserve_resume: bool = False
    session_id: str | None = None
    source: str = "legacy"
    is_playing: bool = False
    event_seq: int = Field(default=0, ge=0, lt=2**63)
    event_timestamp: float | None = Field(
        default=None, ge=0, allow_inf_nan=False
    )

@app.post("/api/playback")
def playback(event: PlaybackEvent):
    conn = db.connect()

    try:
        conn.execute("BEGIN IMMEDIATE")

        if event.playlist_id:
            row = conn.execute(
                "SELECT * FROM videos WHERE id = ? AND playlist_id = ?",
                (event.video_id, event.playlist_id),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT * FROM videos WHERE id = ? ORDER BY position LIMIT 1",
                (event.video_id,),
            ).fetchone()

        if row is None:
            return {
                "status": "ignored",
                "reason": "video not tracked",
            }

        playlist_id = row["playlist_id"]

        now = time.time()
        event_at = (
            event.event_timestamp
            if event.event_timestamp is not None
            else now
        )

        if (
            event_at > now + 5
            or event_at < row["last_event_at"]
        ):
            return {
                "status": "ignored",
                "reason": "stale or invalid event",
                "watched_seconds": row["watched_seconds"],
                "resume_seconds": row["resume_seconds"],
            }

        # Preserve watched time
        old_watched = row["watched_seconds"] or 0
        new_watched = max(old_watched, event.watched_seconds)

        if event.session_id:
            now = time.time()
            key = (event.video_id, playlist_id)
            session_key = (event.session_id, *key)

            session = conn.execute(
                """
                SELECT watched_seconds, last_event_seq
                FROM playback_sessions
                WHERE session_id = ?
                AND video_id = ? AND playlist_id = ?
                """,
                session_key,
            ).fetchone()

            if (
                session
                and event.event_seq
                and event.event_seq <= session["last_event_seq"]
            ):
                return {
                    "status": "ignored",
                    "reason": "duplicate or out-of-order event",
                    "watched_seconds": old_watched,
                    "resume_seconds": row["resume_seconds"],
                }

            previous = session["watched_seconds"] if session else 0
            current = max(previous, event.watched_seconds, 0)
            delta = current - previous

            active = conn.execute(
                """
                SELECT session_id, updated_at FROM playback_active
                WHERE video_id = ? AND playlist_id = ?
                """,
                key,
            ).fetchone()

            conflict = (
                active is not None
                and active["session_id"] != event.session_id
                and now - active["updated_at"] < 25
            )

            conn.execute(
                """
                INSERT INTO playback_sessions
                    (session_id, source, video_id, playlist_id,
                     watched_seconds, updated_at, last_event_seq)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id, video_id, playlist_id)
                DO UPDATE SET
                    watched_seconds = excluded.watched_seconds,
                    updated_at = excluded.updated_at,
                    last_event_seq = MAX(
                        last_event_seq, excluded.last_event_seq
                    )
                """,
                (
                    event.session_id, event.source,
                    *key, current, now, event.event_seq
                ),
            )

            if conflict:
                conn.commit()
                return {
                    "status": "ignored",
                    "reason": "another player is active",
                    "watched_seconds": old_watched,
                    "resume_seconds": row["resume_seconds"],
                }

            new_watched = old_watched + delta

            if event.is_playing and now - event_at < 25:
                conn.execute(
                    """
                    INSERT INTO playback_active
                        (video_id, playlist_id, session_id, updated_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(video_id, playlist_id)
                    DO UPDATE SET
                        session_id = excluded.session_id,
                        updated_at = excluded.updated_at
                    """,
                    (*key, event.session_id, event_at),
                )
            else:
                conn.execute(
                    """
                    DELETE FROM playback_active
                    WHERE video_id = ? AND playlist_id = ?
                    AND session_id = ?
                    """,
                    (*key, event.session_id),
                )

        # Check whether the video is completed
        finished = event.is_finished

        if event.duration > 0:
            if event.current_time / event.duration >= 0.9:
                finished = True

            if new_watched / event.duration >= 0.9:
                finished = True

        completed = bool(finished or row["is_watched"])

        # Save the latest playback position
        if completed:
            resume = 0
        elif event.preserve_resume:
            resume = row["resume_seconds"] or 0
        else:
            resume = int(event.current_time)

        conn.execute(
            "UPDATE videos SET watched_seconds = ?, "
            "is_watched = ?, resume_seconds = ?, "
            "last_event_at = ? "
            "WHERE playlist_id = ? AND id = ?",
            (
                new_watched,
                int(completed),
                resume,
                event_at,
                playlist_id,
                event.video_id,
            ),
        )

        conn.commit()

        return {
            "status": "updated",
            "video_id": event.video_id,
            "watched_seconds": new_watched,
            "is_watched": completed,
            "resume_seconds": resume,
        }

    finally:
        conn.close()

class AddRequest(BaseModel):
    url: str

@app.post("/api/playlists")
def app_playlist(req: AddRequest):
    playlist_id = youtube.parse_playlist_id(req.url)
    if not playlist_id:
        return {"status": "error", "reason": "no playlist ID in URL"}
    meta, videos = youtube.fetch_playlist_data(req.url)
    playlist = Playlist(
        id=playlist_id,
        title=meta["title"],
        url=req.url,
        channel_title=meta["channel_title"],
        kind="playlist",
    )
    conn = db.connect()
    try:
        db.upsert_playlist(conn, playlist, videos)
    finally:
        conn.close()
    return {
        "status": "added",
        "title": playlist.title,
        "total_videos": len(videos),
        "total_seconds": sum(v["duration_seconds"] for v in videos),
    }

@app.post("/api/videos")
def add_video(req: AddRequest):
    video = youtube.fetch_single_video(req.url)
    if not video["id"]:
        return {"status": "error", "reason": "could not fetch video"}
    playlist = Playlist(
        id=f"single-{video['id']}",
        title=video["title"],
        url=req.url,
        channel_title=video["channel_title"],
        kind="single",
    )
    videos = [
        {
            "id": video["id"],
            "title": video["title"],
            "position": 1,
            "duration_seconds": video["duration_seconds"],
        }
    ]
    conn = db.connect()
    try:
        db.upsert_playlist(conn, playlist, videos)
    finally:
        conn.close()
    return {
        "status": "added",
        "kind": "single",
        "title": playlist.title,
        "total_seconds": video["duration_seconds"],
    }

@app.get("/api/status")
def status(video_id: str | None = None, playlist_id: str | None = None):
    conn = db.connect()
    try:
        if video_id:
            if playlist_id:
                row = conn.execute(
                    "SELECT * FROM videos WHERE id = ? AND playlist_id = ?",
                    (video_id, playlist_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM videos WHERE id = ? ORDER BY position LIMIT 1",
                    (video_id,),
                ).fetchone()
            if row is None:
                return {"tracked": False, "video_id": video_id}
            playlist = db.get_playlist(conn, row["playlist_id"])

            if playlist is None:
                return {"tracked": False, "video_id": video_id}

            videos = db.get_videos(conn, row["playlist_id"])
            p = summarize(videos)
            current = next((v for v in videos if not v.is_watched), None)
            return {
                "tracked": True,
                "video_id": row["id"],
                "video_title": row["title"],
                "position": row["position"],
                "duration_seconds": row["duration_seconds"],
                "watched_seconds": row["watched_seconds"] or 0,
                "resume_seconds": row["resume_seconds"] or 0,
                "is_watched": bool(row["is_watched"]),
                "playlist_id": playlist.id,
                "playlist_title": playlist.title,
                "playlist_kind": playlist.kind,
                "watched_count": p.watched_count,
                "total_count": p.total_count,
                "count_percent": round(p.count_percent, 1),
                "time_percent": round(p.time_percent, 1),
                "remaining_seconds": p.remaining_seconds,
                "current_video_id": current.id if current else None,
                "current_video_title": current.title if current else None,
            }
        playlists = db.list_playlists(conn)
        result = []
        for playlist in playlists:
            videos = db.get_videos(conn, playlist.id)
            p = summarize(videos)
            result.append(
                {
                    "playlist_id": playlist.id,
                    "playlist_title": playlist.title,
                    "playlist_kind": playlist.kind,
                    "watched_count": p.watched_count,
                    "total_count": p.total_count,
                    "count_percent": round(p.count_percent, 1),
                    "time_percent": round(p.time_percent, 1),
                    "remaining_seconds": p.remaining_seconds,
                }
            )
        return {"tracked": False, "playlists": result}
    finally:
        conn.close()
