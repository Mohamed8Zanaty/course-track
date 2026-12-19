
from urllib.parse import urlencode
from functools import partial

from PySide6.QtCore import Signal, Qt, QUrl, QSignalBlocker
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QCheckBox,
    QProgressBar,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QMessageBox,
)

from ..services import CourseService
from ..widgets.resume import position_bar, resume_label, update_position
from ...progress import summarize, format_duration
from PySide6.QtCore import QSize
from ..icons import get_icon

class CourseDetailsPage(QWidget):

    back_requested = Signal()
    progress_changed = Signal()

    def __init__(self):
        super().__init__()

        self.playlist = None
        self.videos = []
        self.next_video = None
        self.lesson_rows = {}

        self.setup_ui()

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 20)
        root.setSpacing(16)

        # Back button
        back = QPushButton("Back")
        back.setIcon(get_icon("back"))
        back.setIconSize(QSize(18, 18))
        back.setObjectName("secondaryButton")
        back.setFixedWidth(100)
        back.clicked.connect(self.back_requested.emit)

        root.addWidget(back)

        # Course information
        self.title = QLabel()
        self.title.setObjectName("pageTitle")
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        self.title.setWordWrap(True)

        self.subtitle = QLabel()
        self.subtitle.setObjectName("mutedLabel")
        self.subtitle.setTextFormat(Qt.TextFormat.PlainText)

        root.addWidget(self.title)
        root.addWidget(self.subtitle)

        # Progress section
        root.addWidget(self.create_progress_card())

        # Lessons header
        header = QHBoxLayout()

        heading = QLabel("Course lessons")
        heading.setObjectName("sectionTitle")

        self.lesson_count = QLabel()
        self.lesson_count.setObjectName("mutedLabel")

        header.addWidget(heading)
        header.addStretch()
        header.addWidget(self.lesson_count)

        root.addLayout(header)

        # Scrollable lesson list
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()

        self.lessons_layout = QVBoxLayout(content)
        self.lessons_layout.setContentsMargins(0, 0, 4, 0)
        self.lessons_layout.setSpacing(6)

        self.scroll.setWidget(content)

        root.addWidget(self.scroll, 1)

    def create_progress_card(self):
        card = QFrame()
        card.setObjectName("statCard")

        layout = QHBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(20)

        info = QVBoxLayout()
        info.setSpacing(8)

        self.count_label = QLabel()
        self.count_label.setObjectName("cardLabel")

        self.count_bar = self.create_bar("#A78BFA")

        self.time_label = QLabel()
        self.time_label.setObjectName("cardLabel")

        self.time_bar = self.create_bar("#60A5FA")

        self.remaining = QLabel()
        self.remaining.setObjectName("cardLabel")

        info.addWidget(self.count_label)
        info.addWidget(self.count_bar)
        info.addWidget(self.time_label)
        info.addWidget(self.time_bar)
        info.addWidget(self.remaining)

        self.continue_button = QPushButton("Continue")
        self.continue_button.setIcon(
            get_icon("play", "#FFFFFF")
        )
        self.continue_button.setIconSize(QSize(18, 18))
        self.continue_button.setObjectName("primaryButton")
        self.continue_button.clicked.connect(
            self.continue_learning
        )

        layout.addLayout(info, 1)
        layout.addWidget(self.continue_button)

        return card

    def create_bar(self, color):
        bar = QProgressBar()
        bar.setRange(0, 1000)
        bar.setTextVisible(False)
        bar.setFixedHeight(7)

        bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: #34394B;
                border: none;
                border-radius: 3px;
            }}

            QProgressBar::chunk {{
                background-color: {color};
                border-radius: 3px;
            }}
        """)

        return bar

    def load_course(self, playlist_id):
        playlist, videos = CourseService.get_course_details(
            playlist_id
        )

        self.playlist = playlist
        self.videos = videos

        self.title.setText(playlist.title)

        self.subtitle.setText(
            f"{playlist.channel_title} · "
            f"{len(videos)} lessons"
        )

        self.render_lessons()
        self.update_progress()

        self.scroll.verticalScrollBar().setValue(0)

    def render_lessons(self):
        self.lesson_rows.clear()

        while self.lessons_layout.count():
            item = self.lessons_layout.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.hide()
                widget.deleteLater()

        for video in self.videos:
            row = self.create_lesson_row(video)
            self.lessons_layout.addWidget(row)

        self.lessons_layout.addStretch()

    
    def create_lesson_row(self, video):
        row = QFrame()
        row.setObjectName("lessonRow")
        row.setMinimumHeight(54)

        layout = QHBoxLayout(row)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)

        checkbox = QCheckBox()
        checkbox.setChecked(video.is_watched)
        checkbox.setToolTip("Mark lesson as watched")
        checkbox.setAccessibleName(
            f"Mark lesson {video.position} as watched"
        )

        number = QLabel(f"{video.position:02d}")
        number.setObjectName("mutedLabel")
        number.setFixedWidth(28)

        title = QLabel(video.title)
        title.setObjectName("lessonTitle")
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)

        duration = QLabel(
            format_duration(video.duration_seconds)
        )
        duration.setObjectName("mutedLabel")

        play = QPushButton()
        play.setIcon(get_icon("play", "#A78BFA"))
        play.setIconSize(QSize(18, 18))
        play.setObjectName("playButton")
        play.setFixedSize(36, 34)
        play.setToolTip("Open video in browser")
        play.setAccessibleName("Watch " + video.title)

        checkbox.toggled.connect(
            partial(self.toggle_watched, video, checkbox)
        )

        play.clicked.connect(
            lambda checked=False, v=video: self.open_video(v)
        )

        layout.addWidget(checkbox)
        layout.addWidget(number)
        bar = position_bar()
        details = QVBoxLayout()
        details.setSpacing(5)
        details.addWidget(title)
        details.addWidget(bar)
        layout.addLayout(details, 1)
        layout.addWidget(duration)
        layout.addWidget(play)

        self.lesson_rows[video.position] = (
            row,
            title,
            checkbox,
            duration,
            bar,
        )

        return row


    def update_progress(self):
        p = summarize(self.videos)

        self.count_label.setText(
            f"Video progress: {p.watched_count}/"
            f"{p.total_count} · {p.count_percent:.1f}%"
        )

        self.time_label.setText(
            f"Time progress: {p.time_percent:.1f}%"
        )

        self.count_bar.setValue(
            round(p.count_percent * 10)
        )

        self.time_bar.setValue(
            round(p.time_percent * 10)
        )

        self.remaining.setText(
            f"{format_duration(p.remaining_seconds)} remaining"
        )

        self.lesson_count.setText(
            f"{p.watched_count} of {p.total_count} completed"
        )

        self.next_video = next(
            (v for v in self.videos if not v.is_watched),
            None,
        )

        self.continue_button.setEnabled(
            self.next_video is not None
        )

        if self.next_video:
            self.continue_button.setText(resume_label(self.next_video))
            self.continue_button.setIcon(
                get_icon("play", "#FFFFFF")
            )

        elif self.videos:
            self.continue_button.setText("Completed")
            self.continue_button.setIcon(
                get_icon("completed", "#34D399")
            )

        else:
            self.continue_button.setText("No lessons")
            self.continue_button.setIcon(
                get_icon("library")
            )

        self.update_lesson_styles()

    def update_lesson_styles(self):
        for video in self.videos:
            row, title, _, duration, bar = self.lesson_rows[video.position]
            update_position(video, duration, bar)

            is_next = (
                self.next_video is not None
                and video.position == self.next_video.position
            )

            row.setProperty("current", is_next)

            row.style().unpolish(row)
            row.style().polish(row)

            title.setStyleSheet(
                "color: #959BB0;"
                if video.is_watched
                else "color: #F4F4FF;"
            )

    def toggle_watched(self, video, checkbox, watched):
        try:
            CourseService.set_watched(
                self.playlist.id,
                video.position,
                               watched,
            )

        except Exception as error:
            with QSignalBlocker(checkbox):
                checkbox.setChecked(video.is_watched)

            QMessageBox.warning(
                self,
                "Update failed",
                str(error),
            )

            return

        video.is_watched = watched
        video.resume_seconds = 0

        self.update_progress()
        self.progress_changed.emit()

    def continue_learning(self):
        if self.next_video is not None:
            self.open_video(self.next_video)

    def open_video(self, video):
        params = {"v": video.id}

        if self.playlist.kind == "playlist":
            params["list"] = self.playlist.id

        url = (
            "https://www.youtube.com/watch?"
            + urlencode(params)
        )

        if not QDesktopServices.openUrl(QUrl(url)):
            QMessageBox.warning(
                self,
                "CourseTrack",
                "Could not open the browser.",
            )


    def refresh(self):
        if self.playlist is None:
            return

        playlist, videos = CourseService.get_course_details(
            self.playlist.id
        )

        old_structure = [
            (
                v.id,
                v.position,
                v.title,
                v.duration_seconds,
            )
            for v in self.videos
        ]

        new_structure = [
            (
                v.id,
                v.position,
                v.title,
                v.duration_seconds,
            )
            for v in videos
        ]

        self.playlist = playlist

        self.title.setText(playlist.title)
        self.subtitle.setText(
            f"{playlist.channel_title} · "
            f"{len(videos)} lessons"
        )

        # Rebuild only if lesson metadata changed.
        if old_structure != new_structure:
            scroll_position = (
                self.scroll.verticalScrollBar().value()
            )

            self.videos = videos
            self.render_lessons()
            self.update_progress()

            self.scroll.verticalScrollBar().setValue(
                scroll_position
            )

            return

        changed = False

        for old, new in zip(self.videos, videos):

            if old.is_watched != new.is_watched:
                old.is_watched = new.is_watched

                _, _, checkbox, _, _ = self.lesson_rows[
                    old.position
                ]

                with QSignalBlocker(checkbox):
                    checkbox.setChecked(new.is_watched)

                changed = True

            if old.resume_seconds != new.resume_seconds:
                old.resume_seconds = new.resume_seconds
                _, _, _, duration, bar = self.lesson_rows[old.position]
                update_position(old, duration, bar)
                if old is self.next_video:
                    self.continue_button.setText(resume_label(old))

            old.watched_at = new.watched_at

        if changed:
            self.update_progress()
