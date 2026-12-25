from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...progress import format_duration
from ..services import CourseService
from ...player_launcher import open_streamtube
from ..widgets.course_card import CourseCard
from ..widgets.stat_card import StatCard
from ..widgets.resume import position_bar, resume_label, update_position


class DashboardPage(QWidget):
    course_requested = Signal(str)
    sync_requested = Signal(str)
    remove_requested = Signal(str)
    COLORS = [  # noqa: RUF012
        "#A78BFA",
        "#60A5FA",
        "#34D399",
        "#FBBF24",
        "#F472B6",
        "#22D3EE",
    ]

    def __init__(self):
        super().__init__()

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()

        self.layout = QVBoxLayout(content)
        self.layout.setContentsMargins(28, 28, 28, 28)
        self.layout.setSpacing(20)

        scroll.setWidget(content)
        root.addWidget(scroll)

        self.last_signature = None
        self.resume_widgets = None
        self.refresh()

    def build_dashboard(self, courses):
        # Header
        heading = QLabel("Overview")
        heading.setObjectName("pageTitle")

        subtitle = QLabel("Keep learning. One lesson at a time.")
        subtitle.setObjectName("mutedLabel")

        header = QVBoxLayout()
        header.setSpacing(5)
        header.addWidget(heading)
        header.addWidget(subtitle)

        self.layout.addLayout(header)

        active = [
            course for course in courses
            if not course.is_completed
        ]

        completed_videos = sum(
            course.progress.watched_count
            for course in courses
        )

        remaining_seconds = sum(
            course.progress.remaining_seconds
            for course in active
        )

        # Statistics
        stats = QHBoxLayout()
        stats.setSpacing(12)

        stats.addWidget(
            StatCard(
                "Active courses",
                len(active),
                "#A78BFA",
            )
        )

        stats.addWidget(
            StatCard(
                "Completed videos",
                completed_videos,
                "#34D399",
            )
        )

        stats.addWidget(
            StatCard(
                "Time remaining",
                format_duration(remaining_seconds),
                "#60A5FA",
            )
        )

        self.layout.addLayout(stats)

        # Continue learning
        next_course = next(
            (c for c in active if c.next_video is not None),
            None,
        )
        self.resume_widgets = None

        if next_course:
            section = QLabel("Continue learning")
            section.setObjectName("sectionTitle")

            self.layout.addWidget(section)
            self.layout.addWidget(
                self.create_continue_card(next_course)
            )

        # Active courses
        section = QLabel("My courses")
        section.setObjectName("sectionTitle")

        self.layout.addWidget(section)

        if not active:
            message = (
                "No courses yet. Add a course using ct add."
                if not courses
                else "All your courses are completed!"
            )

            empty = QLabel(message)
            empty.setObjectName("mutedLabel")
            empty.setWordWrap(True)

            self.layout.addWidget(empty)

        else:
            grid = QGridLayout()
            grid.setSpacing(12)

            columns = 2

            for index, course in enumerate(active):
                color = self.COLORS[
                    index % len(self.COLORS)
                ]

                card = CourseCard(course, color)
                card.open_requested.connect(
                    self.course_requested.emit
                )
                card.sync_requested.connect(
                    self.sync_requested.emit
                )

                card.remove_requested.connect(
                    self.remove_requested.emit
                )
                row, column = divmod(index, columns)

                grid.addWidget(card, row, column)

            for column in range(columns):
                grid.setColumnStretch(column, 1)

            self.layout.addLayout(grid)

        self.layout.addStretch()

    def create_continue_card(self, course):
        card = QFrame()
        card.setObjectName("continueCard")

        layout = QHBoxLayout(card)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        info = QVBoxLayout()

        label = QLabel("UP NEXT")
        label.setObjectName("accentLabel")

        title = QLabel(course.playlist.title)
        title.setObjectName("courseTitle")
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)

        video = course.next_video
        assert video is not None

        subtitle = QLabel(
            f"Lesson {video.position}: {video.title}"
        )
        subtitle.setObjectName("cardLabel")
        subtitle.setTextFormat(Qt.TextFormat.PlainText)
        subtitle.setWordWrap(True)

        duration = QLabel(
            format_duration(video.duration_seconds)
        )
        duration.setObjectName("cardLabel")

        info.addWidget(label)
        info.addWidget(title)
        info.addWidget(subtitle)
        info.addWidget(duration)

        bar = position_bar()
        info.addWidget(bar)
        button = QPushButton(resume_label(video))
        update_position(video, duration, bar)
        self.resume_widgets = (course.playlist.id, button, duration, bar)
        button.setObjectName("primaryButton")

        button.clicked.connect(
            lambda checked=False: self.open_video(course)
        )

        layout.addLayout(info, 1)
        layout.addWidget(button)

        return card

    def open_video(self, course):
        video = course.next_video

        if video is None:
            return

        url = CourseService.video_url(course.playlist, video)

        if not open_streamtube(url):
            QMessageBox.warning(
                self,
                "CourseTrack",
                "Could not launch StreamTube. Check its executable path.",
            )


    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)

            if item.widget() is not None:
                item.widget().hide()
                item.widget().deleteLater()

            elif item.layout() is not None:
                self.clear_layout(item.layout())
                item.layout().deleteLater()


    def refresh(self):
        try:
            courses = CourseService.get_courses()
            signature = CourseService.signature(courses)

        except Exception as error:
            self.last_signature = None
            self.clear_layout(self.layout)

            message = QLabel(
                f"Could not load courses:\n{error}"
            )

            message.setTextFormat(Qt.TextFormat.PlainText)
            message.setWordWrap(True)

            self.layout.addWidget(message)
            self.layout.addStretch()
            return

        if signature == self.last_signature:
            if self.resume_widgets:
                key, button, duration, bar = self.resume_widgets
                video = next((c.next_video for c in courses if c.playlist.id == key), None)
                if video is not None:
                    button.setText(resume_label(video))
                    update_position(video, duration, bar)
            return

        self.clear_layout(self.layout)
        self.build_dashboard(courses)
        self.last_signature = signature


