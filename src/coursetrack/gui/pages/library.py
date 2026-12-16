
from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QButtonGroup,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QScrollArea,
    QFrame,
)

from ..services import CourseService
from ..widgets.course_card import CourseCard
from PySide6.QtCore import QSize
from ..icons import get_icon
from PySide6.QtCore import QTimer

class LibraryPage(QWidget):

    course_requested = Signal(str)
    add_requested = Signal()
    sync_requested = Signal(str)
    remove_requested = Signal(str)

    COLORS = [
        "#A78BFA",
        "#60A5FA",
        "#34D399",
        "#FBBF24",
        "#F472B6",
        "#22D3EE",
    ]

    def __init__(self, completed_only=False):
        super().__init__()

        self.completed_only = completed_only
        self.courses = []
        self.current_filter = "All courses"
        self.last_signature = None
        self.setup_ui()
        self.refresh()

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 28, 28, 20)
        root.setSpacing(16)

        # Header
        title = (
            "Completed courses"
            if self.completed_only
            else "My courses"
        )

        heading = QLabel(title)
        heading.setObjectName("pageTitle")

        subtitle = QLabel(
            "Look how far you've come."
            if self.completed_only
            else "Your learning library."
        )
        subtitle.setObjectName("mutedLabel")


        header = QHBoxLayout()

        header_info = QVBoxLayout()
        header_info.setSpacing(5)
        header_info.addWidget(heading)
        header_info.addWidget(subtitle)

        header.addLayout(header_info, 1)

        if not self.completed_only:
            add_button = QPushButton("Add course")

            add_button.setIcon(
                get_icon("plus", "#FFFFFF")
            )

            add_button.setIconSize(QSize(18, 18))
            add_button.setObjectName("primaryButton")

            add_button.clicked.connect(
                self.add_requested.emit
            )

            header.addWidget(
                add_button,
                0,
                Qt.AlignmentFlag.AlignTop,
            )

        root.addLayout(header)


        # Search and sorting
        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search courses...")
        self.search.setClearButtonEnabled(True)

        self.sort = QComboBox()
        self.sort.addItems([
            "Name",
            "Most progress",
            "Least progress",
            "Shortest remaining",
            "Longest remaining",
        ])

        self.sort.setMinimumWidth(180)

        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(self.sort)

        root.addLayout(toolbar)

        # Filters
        if not self.completed_only:
            root.addLayout(self.create_filters())

        # Course counter
        self.counter = QLabel()
        self.counter.setObjectName("mutedLabel")
        root.addWidget(self.counter)

        # Scrollable course grid
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()

        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 4, 0)

        self.grid = QGridLayout()
        self.grid.setSpacing(12)
        self.grid.setColumnStretch(0, 1)
        self.grid.setColumnStretch(1, 1)

        content_layout.addLayout(self.grid)
        content_layout.addStretch()

        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        # Signals
        self.search_timer = QTimer(self)
        self.search_timer.setSingleShot(True)
        self.search_timer.setInterval(150)

        self.search_timer.timeout.connect(
            self.render_courses
        )

        self.search.textChanged.connect(
            lambda _: self.search_timer.start()
        )
        self.sort.currentIndexChanged.connect(self.render_courses)

    def create_filters(self):
        layout = QHBoxLayout()
        layout.setSpacing(8)

        self.filter_group = QButtonGroup(self)
        self.filter_group.setExclusive(True)

        filters = [
            "All courses",
            "In progress",
            "Not started",
        ]

        for name in filters:
            button = QPushButton(name)
            button.setObjectName("filterButton")
            button.setCheckable(True)

            self.filter_group.addButton(button)
            layout.addWidget(button)

            if name == self.current_filter:
                button.setChecked(True)

        self.filter_group.buttonClicked.connect(
            self.change_filter
        )

        layout.addStretch()

        return layout

    def change_filter(self, button):
        self.current_filter = button.text()
        self.render_courses()

    
    def refresh(self):
        try:
            courses = CourseService.get_courses()
            signature = CourseService.signature(courses)

        except Exception as error:
            self.last_signature = None
            self.courses = []

            self.clear_grid()
            self.counter.setText("Could not load courses")

            label = QLabel(str(error))
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setWordWrap(True)

            self.grid.addWidget(label, 0, 0, 1, 2)
            return

        if signature == self.last_signature:
            return

        self.courses = courses
        self.render_courses()
        self.last_signature = signature


    def get_filtered_courses(self):
        courses = [
            course for course in self.courses
            if course.is_completed == self.completed_only
        ]

        # Search
        query = self.search.text().strip().casefold()

        if query:
            courses = [
                course for course in courses
                if query in course.playlist.title.casefold()
                or query in course.playlist.channel_title.casefold()
            ]

        # Filter
        if self.current_filter == "In progress":
            courses = [
                c for c in courses
                if c.progress.watched_count > 0
            ]

        elif self.current_filter == "Not started":
            courses = [
                c for c in courses
                if c.progress.watched_count == 0
            ]

        # Sorting
        sort_by = self.sort.currentText()

        if sort_by == "Most progress":
            courses.sort(
                key=lambda c: c.progress.count_percent,
                reverse=True,
            )

        elif sort_by == "Least progress":
            courses.sort(
                key=lambda c: c.progress.count_percent
            )

        elif sort_by == "Shortest remaining":
            courses.sort(
                key=lambda c: c.progress.remaining_seconds
            )

        elif sort_by == "Longest remaining":
            courses.sort(
                key=lambda c: c.progress.remaining_seconds,
                reverse=True,
            )

        else:
            courses.sort(
                key=lambda c: c.playlist.title.casefold()
            )

        return courses

    def clear_grid(self):
        while self.grid.count():
            item = self.grid.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.hide()
                widget.deleteLater()

    def render_courses(self, *_):
        self.search_timer.stop()
        self.clear_grid()

        courses = self.get_filtered_courses()

        count = len(courses)
        self.counter.setText(
            f"{count} course{'s' if count != 1 else ''}"
        )

        if not courses:
            if self.search.text().strip():
                message = "No matching courses found."
            elif self.completed_only:
                message = "No completed courses yet. Keep learning!"
            else:
                message = "No courses in this category."

            label = QLabel(message)
            label.setObjectName("mutedLabel")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setMinimumHeight(120)
            label.setWordWrap(True)

            self.grid.addWidget(label, 0, 0, 1, 2)
            return

        color_map = {
            course.playlist.id: self.COLORS[
                index % len(self.COLORS)
            ]
            for index, course in enumerate(self.courses)
        }

        for index, course in enumerate(courses):
            card = CourseCard(
                course,
                color_map[course.playlist.id],
            )

            card.open_requested.connect(
                self.course_requested.emit
            )
            card.sync_requested.connect(
                self.sync_requested.emit
            )

            card.remove_requested.connect(
                self.remove_requested.emit
            )
            row, column = divmod(index, 2)

            self.grid.addWidget(card, row, column)
