"""YouTube URL parsing + playlist fetching with yt-dlp.

No API key, no OAuth, no Google Cloud project needed.
yt-dlp reads the playlist the same way a browser does, and
returns the title, videos and durations in seconds.
"""

from urllib.parse import parse_qs, urlparse

from yt_dlp import YoutubeDL

_YTDL_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "extract_flat": True,  # list videos only, don't open each video page
    "skip_download": True,  # never download a video
}


def parse_playlist_id(url: str) -> str | None:
    """Extract the `list=` value from any YouTube playlist URL."""
    try:
        query = parse_qs(urlparse(url).query)
    except Exception:
        return None
    values = query.get("list")
    if not values:
        return None
    playlist_id = values[0].strip()
    return playlist_id or None


def parse_video_id(url: str) -> str | None:
    """Extract the `v=` value, if the URL is a video URL."""
    try:
        query = parse_qs(urlparse(url).query)
    except Exception:
        return None
    values = query.get("v")
    return values[0].strip() if values else None


def _extract_info(url: str) -> dict:
    """Fetch the raw playlist info dict from yt-dlp."""
    with YoutubeDL(_YTDL_OPTS) as ydl:
        return ydl.extract_info(url, download=False)


def fetch_playlist_data(url: str) -> tuple[dict, list[dict]]:
    """Return (meta, videos) for a playlist URL in one fetch.

    meta: {title, channel_title}
    videos: [{id, title, position, duration_seconds}, ...] in order
    """
    info = _extract_info(url)
    meta = {
        "title": info.get("title", ""),
        "channel_title": info.get("uploader", "") or info.get("channel", ""),
    }
    videos: list[dict] = []
    for i, entry in enumerate(info.get("entries", []) or [], start=1):
        if not entry:
            continue
        videos.append(
            {
                "id": entry.get("id", ""),
                "title": entry.get("title", ""),
                "position": i,
                "duration_seconds": int(entry.get("duration") or 0),
            }
        )
    videos = [v for v in videos if v["id"]]
    return meta, videos


def fetch_playlist(url: str) -> dict:
    """Return {title, channel_title} for a playlist URL."""
    meta, _videos = fetch_playlist_data(url)
    return meta


def fetch_playlist_videos(url: str) -> list[dict]:
    _meta, videos = fetch_playlist_data(url)
    return videos

def fetch_single_video(url: str) -> dict:
    with YoutubeDL(_YTDL_OPTS) as ydl:
        info = ydl.extract_info(url, download=False)
    return {
        "id": info.get("id", ""),
        "title": info.get("title", ""),
        "duration_seconds": int(info.get("duration") or 0),
        "channel_title": info.get("uploader", "") or info.get("channel", ""),
    }