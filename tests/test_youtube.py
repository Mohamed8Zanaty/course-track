from coursetrack.youtube import parse_playlist_id, parse_video_id


def test_parse_playlist_id():
    assert (
        parse_playlist_id(
            "https://www.youtube.com/playlist?list=PL123abc&si=xyz"
        )
        == "PL123abc"
    )
    assert (
        parse_playlist_id(
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL123abc"
        )
        == "PL123abc"
    )
    assert parse_playlist_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") is None
    assert parse_playlist_id("not a url") is None


def test_parse_video_id():
    assert (
        parse_video_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PL1")
        == "dQw4w9WgXcQ"
    )
    assert parse_video_id("https://www.youtube.com/playlist?list=PL1") is None