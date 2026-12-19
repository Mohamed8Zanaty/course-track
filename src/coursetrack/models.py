from dataclasses import dataclass

@dataclass
class Playlist:
    id: str
    title: str
    url: str
    channel_title: str = ""
    total_videos: int = 0
    total_seconds: int = 0
    kind: str = "playlist"

@dataclass
class Video:
    id: str
    playlist_id: str
    position: int # 1-based
    title: str
    duration_seconds: int = 0
    is_watched: bool = False
    watched_at: str | None = None
    resume_seconds: int = 0