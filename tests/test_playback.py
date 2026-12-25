import pytest

from coursetrack import db, server
from coursetrack.models import Playlist
from coursetrack.server import PlaybackEvent


@pytest.fixture
def send(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    connect = db.connect

    conn = connect(path)

    db.upsert_playlist(
        conn,
        Playlist("course1", "Test Course", "https://example.com"),
        [
            {
                "id": "video1",
                "title": "Test Video",
                "position": 1,
                "duration_seconds": 1000,
            }
        ],
    )

    conn.close()

    monkeypatch.setattr(db, "connect", lambda: connect(path))

    def playback(session="a", watched=0, position=0,
                 source="streamtube", playing=True,
                 preserve=False, **extra):

        return server.playback(
            PlaybackEvent(
                video_id="video1",
                playlist_id="course1",
                session_id=session,
                source=source,
                watched_seconds=watched,
                current_time=position,
                duration=1000,
                is_playing=playing,
                preserve_resume=preserve,
                **extra,
            )
        )

    return playback


def test_watch_accumulation(send):
    assert send(watched=10)["watched_seconds"] == 10
    assert send(watched=20)["watched_seconds"] == 20
    assert send(watched=30)["watched_seconds"] == 30


def test_duplicate_event(send):
    send(watched=20)
    assert send(watched=20)["watched_seconds"] == 20


def test_new_session(send):
    send(watched=30, playing=False)

    result = send(session="b", watched=15)

    assert result["watched_seconds"] == 45


def test_player_conflict(send):
    send(watched=30)

    result = send(
        session="b",
        source="browser",
        watched=20,
    )

    assert result["status"] == "ignored"
    assert result["watched_seconds"] == 30


def test_player_switch(send):
    send(watched=30, playing=False)

    result = send(
        session="b",
        source="browser",
        watched=20,
    )

    assert result["watched_seconds"] == 50


def test_pause(send):
    send(watched=20, position=100)

    result = send(
        watched=20,
        position=100,
        playing=False,
    )

    assert result["watched_seconds"] == 20


def test_seek(send):
    send(watched=20, position=100)

    result = send(watched=20, position=300)

    assert result["watched_seconds"] == 20
    assert result["resume_seconds"] == 300


def test_resume_protection(send):
    send(watched=20, position=300, playing=False)

    result = send(
        session="b",
        watched=0,
        position=0,
        preserve=True,
    )

    assert result["resume_seconds"] == 300


def test_out_of_order_watch_time(send):
    send(watched=30)

    result = send(watched=10)

    assert result["watched_seconds"] == 30


def test_active_player_timeout(send, monkeypatch):
    clock = [1000.0]

    monkeypatch.setattr(
        server.time, "time", lambda: clock[0]
    )

    send(watched=30)

    clock[0] += 26

    result = send(
        session="b",
        source="browser",
        watched=10,
    )

    assert result["watched_seconds"] == 40


def test_stale_resume(send, monkeypatch):
    monkeypatch.setattr(server.time, "time", lambda: 1000.0)
    send(watched=20, position=200, event_seq=2, event_timestamp=999)
    result = send(watched=10, position=100, event_seq=1, event_timestamp=998)
    assert result["status"] == "ignored"
    assert result["resume_seconds"] == 200


def test_real_backward_seek(send, monkeypatch):
    monkeypatch.setattr(server.time, "time", lambda: 1000.0)
    send(watched=20, position=200, event_seq=1, event_timestamp=998)
    assert send(watched=20, position=50, event_seq=2, event_timestamp=999)["resume_seconds"] == 50


def test_future_event(send, monkeypatch):
    monkeypatch.setattr(server.time, "time", lambda: 1000.0)
    assert send(event_seq=1, event_timestamp=1010)["status"] == "ignored"


def test_queue_roundtrip(tmp_path, monkeypatch):
    from coursetrack import player_tracker as pt
    monkeypatch.setattr(pt, "DATA_DIR", tmp_path)
    tracker = pt.PlayerTracker()
    tracker.pending[("s", "v", None)] = {"session_id": "s", "video_id": "v"}
    tracker.save_queue()
    restored = pt.PlayerTracker()
    restored.load_queue()
    assert restored.pending == tracker.pending
    monkeypatch.setattr(restored, "api", lambda *a: None)
    restored.flush()
    assert restored.pending
    monkeypatch.setattr(restored, "api", lambda *a: {"status": "updated"})
    restored.flush()
    assert not restored.pending
    tracker.load_queue()
    assert not tracker.pending
