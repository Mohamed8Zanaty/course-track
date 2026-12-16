
from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
)
from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QMenu
from ..services import CourseSummary
from ...progress import format_duration
from PySide6.QtCore import QSize
from ..icons import get_icon

class CourseCard(QFrame):

    open_requested = Signal(str)
    sync_requested = Signal(str)
    remove_requested = Signal(str)
    def __init__(
        self,
        course: CourseSummary,
        color="#A78BFA",
    ):
        super().__init__()

        self.course = course
        self.color = color

        self.setObjectName("courseCard")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        p = course.progress

        # Course icon
        icon = QLabel("▶")
        icon.setObjectName("courseIcon")
        icon.setStyleSheet(f"color: {color};")

        # Course title
        title = QLabel(course.playlist.title)
        title.setObjectName("courseTitle")
        title.setTextFormat(Qt.TextFormat.PlainText)
        title.setWordWrap(True)

        # Channel name
        channel = QLabel(course.playlist.channel_title)
        channel.setObjectName("cardLabel")
        channel.setTextFormat(Qt.TextFormat.PlainText)
        channel.setWordWrap(True)

        # Remaining time
        remaining = QLabel(
            f"{format_duration(p.remaining_seconds)} remaining"
        )
        remaining.setObjectName("cardLabel")

        # View course button
        button = QPushButton("View course")
        button.setObjectName("secondaryButton")
        button.clicked.connect(self.request_open)

        header = QHBoxLayout()

        header.addWidget(icon)
        header.addStretch()
        header.addWidget(self.create_menu_button())

        layout.addLayout(header)
        layout.addWidget(title)

        if course.playlist.channel_title:
            layout.addWidget(channel)

        layout.addSpacing(6)

        layout.addLayout(
            self.create_progress(
                f"{p.watched_count} / {p.total_count} videos",
                p.count_percent,
                color,
            )
        )

        layout.addLayout(
            self.create_progress(
                "Time progress",
                p.time_percent,
                "#60A5FA",
            )
        )

        layout.addWidget(remaining)
        layout.addStretch()
        layout.addWidget(button)

    def request_open(self):
        self.open_requested.emit(self.course.playlist.id)

    def create_progress(self, title, percentage, color):
        layout = QVBoxLayout()
        layout.setSpacing(6)

        info = QHBoxLayout()

        label = QLabel(title)
        label.setObjectName("cardLabel")

        percent = QLabel(f"{percentage:.1f}%")
        percent.setStyleSheet(f"color: {color};")

        info.addWidget(label)
        info.addStretch()
        info.addWidget(percent)

        progress = QProgressBar()
        progress.setRange(0, 1000)
        progress.setValue(round(percentage * 10))
        progress.setTextVisible(False)
        progress.setFixedHeight(7)

        progress.setStyleSheet(f"""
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

        layout.addLayout(info)
        layout.addWidget(progress)

        return layout

    
    def create_menu_button(self):
        button = QPushButton()
        button.setIcon(get_icon("more"))
        button.setIconSize(QSize(20, 20))
        button.setObjectName("menuButton")
        button.setFixedSize(34, 34)
        button.setToolTip("Course options")

        menu = QMenu(button)

        sync = menu.addAction(
            get_icon("refresh", "#60A5FA"),
            "Sync course",
        )

        open_youtube = menu.addAction(
            get_icon("external"),
            "Open on YouTube",
        )

        menu.addSeparator()

        remove = menu.addAction(
            get_icon("trash", "#F87171"),
            "Remove course",
        )

        sync.triggered.connect(
            lambda: self.sync_requested.emit(
                self.course.playlist.id
            )
        )

        open_youtube.triggered.connect(
            self.open_youtube
        )

        remove.triggered.connect(
            lambda: self.remove_requested.emit(
                self.course.playlist.id
            )
        )

        button.setMenu(menu)

        return button

    def open_youtube(self):
        QDesktopServices.openUrl(
            QUrl(self.course.playlist.url)
        )

