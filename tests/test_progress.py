from coursetrack.models import Video
from coursetrack.progress import (
    format_duration,
    parse_iso8601_duration,
    summarize,
)


def _video(position, seconds, watched=False):
    return Video(
        id=f"v{position}",
        playlist_id="PLx",
        position=position,
        title=f"Video {position}",
        duration_seconds=seconds,
        is_watched=watched,
    )


def test_parse_iso8601_duration():
    assert parse_iso8601_duration("PT15M33S") == 933
    assert parse_iso8601_duration("PT1H2M3S") == 3723
    assert parse_iso8601_duration("PT45S") == 45
    assert parse_iso8601_duration("PT2H") == 7200
    assert parse_iso8601_duration("P0D") == 0
    assert parse_iso8601_duration("") == 0


def test_format_duration():
    assert format_duration(933) == "15:33"
    assert format_duration(3723) == "1:02:03"
    assert format_duration(45) == "0:45"
    assert format_duration(0) == "0:00"


def test_summarize_example_from_spec():
    # 4 of 12 videos watched, different lengths: time % != count %.
    videos = [_video(i, 600, watched=i <= 4) for i in range(1, 13)]
    videos[0].duration_seconds = 1200  # first video is longer
    p = summarize(videos)
    assert p.watched_count == 4
    assert p.total_count == 12
    assert p.count_percent == 4 / 12 * 100
    assert p.total_seconds == 1200 + 11 * 600
    assert p.watched_seconds == 1200 + 3 * 600
    assert p.time_percent == p.watched_seconds / p.total_seconds * 100
    assert p.remaining_seconds == p.total_seconds - p.watched_seconds


def test_summarize_empty():
    p = summarize([])
    assert p.count_percent == 0.0
    assert p.time_percent == 0.0
    assert p.remaining_seconds == 0