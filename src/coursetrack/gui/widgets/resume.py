"""Display playback position independently of course completion."""
from PySide6.QtWidgets import QProgressBar

from ...models import Video
from ...progress import format_duration


def resume_label(video: Video) -> str:
    if video.is_watched or video.resume_seconds <= 0:
        return "Continue"
    return f"Resume at {format_duration(video.resume_seconds).zfill(5)}"


def position_bar() -> QProgressBar:
    bar = QProgressBar()
    bar.setTextVisible(False)
    bar.setFixedHeight(4)
    bar.setAccessibleName("Playback position")
    bar.setStyleSheet("""
        QProgressBar { background: #34394B; border: none; border-radius: 2px; }
        QProgressBar::chunk { background: #A78BFA; border-radius: 2px; }
    """)
    return bar


def update_position(video: Video, duration, bar: QProgressBar) -> None:
    seconds = video.resume_seconds
    total = video.duration_seconds
    partial = not video.is_watched and seconds > 0
    text = format_duration(total) if total > 0 else "—"
    if partial:
        text = f"{format_duration(seconds).zfill(5)} / {text}"
    duration.setText(text)
    if partial and total > 0:
        bar.setRange(0, total)
        bar.setValue(min(seconds, total))
        bar.setToolTip(f"Playback position  {text}")
        bar.show()
    else:
        bar.hide()
