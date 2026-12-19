
from contextlib import closing
from dataclasses import dataclass

from .. import db
from ..models import Playlist, Video
from ..progress import Progress, summarize
from urllib.parse import urlencode, urlparse
from .. import youtube


@dataclass
class CourseSummary:
    playlist: Playlist
    progress: Progress
    next_video: Video | None

    @property
    def is_completed(self) -> bool:
        return (
            self.progress.total_count > 0
            and self.progress.watched_count
            == self.progress.total_count
        )


class CourseService:
    @staticmethod
    def video_url(playlist: Playlist, video: Video) -> str:
        params = {"v": video.id}

        if playlist.kind == "playlist":
            params["list"] = playlist.id

        with closing(db.connect()) as conn:
            row = conn.execute(
                "SELECT resume_seconds, is_watched FROM videos "
                "WHERE playlist_id = ? AND id = ?",
                (playlist.id, video.id),
            ).fetchone()

        if row and not row["is_watched"] and row["resume_seconds"] > 0:
            params["t"] = f"{row['resume_seconds']}s"

        return "https://www.youtube.com/watch?" + urlencode(params)
    
    @staticmethod
    def get_courses() -> list[CourseSummary]:
        courses = []

        with closing(db.connect()) as conn:
            playlists = db.list_playlists(conn)

            for playlist in playlists:
                videos = db.get_videos(conn, playlist.id)

                progress = summarize(videos)

                next_video = next(
                    (v for v in videos if not v.is_watched),
                    None,
                )

                courses.append(
                    CourseSummary(
                        playlist=playlist,
                        progress=progress,
                        next_video=next_video,
                    )
                )

        return courses


    @staticmethod
    def get_course_details(playlist_id: str):
        with closing(db.connect()) as conn:
            playlist = db.get_playlist(conn, playlist_id)

            if playlist is None:
                raise ValueError("Course not found.")

            videos = db.get_videos(conn, playlist.id)

        return playlist, videos

    @staticmethod
    def set_watched(
        playlist_id: str,
        position: int,
        watched: bool,
    ):
        with closing(db.connect()) as conn:
            updated = db.set_watched(
                conn,
                playlist_id,
                position,
                watched,
            )

            if not updated:
                raise ValueError("Video not found.")


    @staticmethod
    def add_course(url: str, single=False):
        url = url.strip()

        parsed = urlparse(url)

        allowed_hosts = {
            "youtube.com",
            "www.youtube.com",
            "m.youtube.com",
            "youtu.be",
        }

        if (
            parsed.scheme not in ("http", "https")
            or parsed.hostname not in allowed_hosts
        ):
            raise ValueError("Enter a valid YouTube URL.")

        playlist_id = youtube.parse_playlist_id(url)

        if playlist_id and not single:
            url = (
                "https://www.youtube.com/playlist?list="
                + playlist_id
            )

            meta, videos = youtube.fetch_playlist_data(url)

            playlist = Playlist(
                id=playlist_id,
                title=meta["title"],
                url=url,
                channel_title=meta["channel_title"],
                kind="playlist",
            )

        else:
            video_id = youtube.parse_video_id(url)

            if parsed.hostname == "youtu.be":
                video_id = parsed.path.strip("/")

            if not video_id:
                raise ValueError("Could not find a video ID.")

            url = (
                "https://www.youtube.com/watch?v="
                + video_id
            )

            video = youtube.fetch_single_video(url)

            if not video["id"]:
                raise ValueError("Could not fetch video.")

            playlist = Playlist(
                id=f"single-{video['id']}",
                title=video["title"],
                url=url,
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

        if not videos:
            raise ValueError("No available lessons found.")

        with closing(db.connect()) as conn:
            if db.get_playlist(conn, playlist.id) is not None:
                raise ValueError("This course is already tracked.")

            db.upsert_playlist(conn, playlist, videos)

        return playlist


    @staticmethod
    def sync_course(playlist_id: str):
        playlist, _ = CourseService.get_course_details(
            playlist_id
        )

        if playlist.kind == "playlist":
            meta, videos = youtube.fetch_playlist_data(
                playlist.url
            )

            playlist.title = meta["title"]
            playlist.channel_title = meta["channel_title"]

        else:
            video = youtube.fetch_single_video(
                playlist.url
            )

            if not video["id"]:
                raise ValueError("Could not fetch video.")

            playlist.title = video["title"]
            playlist.channel_title = video["channel_title"]

            videos = [
                {
                    "id": video["id"],
                    "title": video["title"],
                    "position": 1,
                    "duration_seconds": video["duration_seconds"],
                }
            ]

        if not videos:
            raise ValueError("No available lessons found.")

        with closing(db.connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")

            if db.get_playlist(conn, playlist_id) is None:
                raise ValueError("Course no longer exists.")

            db.upsert_playlist(conn, playlist, videos)

        return playlist

    @staticmethod
    def remove_course(playlist_id: str):
        with closing(db.connect()) as conn:
            db.delete_playlist(conn, playlist_id)


    @staticmethod
    def signature(courses):
        return tuple(
            (
                c.playlist.id,
                c.playlist.title,
                c.playlist.channel_title,
                c.playlist.url,
                c.playlist.kind,

                c.progress.total_count,
                c.progress.watched_count,
                c.progress.total_seconds,
                c.progress.watched_seconds,

                (
                    c.next_video.id,
                    c.next_video.position,
                    c.next_video.title,
                    c.next_video.duration_seconds,
                ) if c.next_video else None,
            )
            for c in courses
        )

