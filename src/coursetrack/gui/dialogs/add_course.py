
from PySide6.QtCore import QThreadPool, Slot, Qt
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QCheckBox,
    QPushButton,
    QProgressBar,
    QVBoxLayout,
    QHBoxLayout,
)

from ..services import CourseService
from ..workers import Worker


class AddCourseDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Add course")
        self.setMinimumWidth(480)

        self.busy = False
        self.worker = None
        self.imported_course = None

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Add a new course")
        title.setObjectName("sectionTitle")

        subtitle = QLabel(
            "Start learning something new."
        )
        subtitle.setObjectName("mutedLabel")

        layout.addWidget(title)
        layout.addWidget(subtitle)

        layout.addWidget(QLabel("YouTube URL"))

        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText(
            "https://www.youtube.com/..."
        )
        self.url_input.setClearButtonEnabled(True)

        layout.addWidget(self.url_input)

        self.single_video = QCheckBox(
            "Import only the individual video"
        )

        layout.addWidget(self.single_video)

        info = QLabel(
            "CourseTrack retrieves lesson titles and "
            "durations. No videos are downloaded."
        )
        info.setObjectName("mutedLabel")
        info.setWordWrap(True)

        layout.addWidget(info)

        # Loading indicator
        self.loading = QProgressBar()
        self.loading.setRange(0, 0)
        self.loading.setTextVisible(False)
        self.loading.setFixedHeight(6)
        self.loading.hide()

        layout.addWidget(self.loading)

        # Status and errors
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.hide()

        layout.addWidget(self.status)

        # Buttons
        buttons = QHBoxLayout()
        buttons.addStretch()

        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setObjectName("secondaryButton")
        self.cancel_button.clicked.connect(self.reject)

        self.import_button = QPushButton("Import course")
        self.import_button.setObjectName("primaryButton")
        self.import_button.setEnabled(False)
        self.import_button.clicked.connect(self.start_import)

        buttons.addWidget(self.cancel_button)
        buttons.addWidget(self.import_button)

        layout.addLayout(buttons)

        self.url_input.textChanged.connect(
            self.update_import_button
        )

        self.url_input.setFocus()

    def update_import_button(self, text):
        self.import_button.setEnabled(
            bool(text.strip()) and not self.busy
        )

    def set_busy(self, busy):
        self.busy = busy

        self.url_input.setEnabled(not busy)
        self.single_video.setEnabled(not busy)
        self.cancel_button.setEnabled(not busy)

        self.import_button.setEnabled(
            not busy and bool(self.url_input.text().strip())
        )

        self.loading.setVisible(busy)

        self.import_button.setText(
            "Importing..." if busy else "Import course"
        )

    def start_import(self):
        if self.busy:
            return

        url = self.url_input.text().strip()

        if not url:
            return

        self.set_busy(True)

        self.status.setText("Fetching course from YouTube...")
        self.status.setStyleSheet("color: #60A5FA;")
        self.status.show()

        self.worker = Worker(
            CourseService.add_course,
            url,
            self.single_video.isChecked(),
        )

        self.worker.signals.result.connect(self.on_success)
        self.worker.signals.error.connect(self.on_error)
        self.worker.signals.finished.connect(self.on_finished)

        QThreadPool.globalInstance().start(self.worker)

    @Slot(object)
    def on_success(self, playlist):
        self.imported_course = playlist

    @Slot(str)
    def on_error(self, error):
        self.status.setText(error)
        self.status.setStyleSheet("color: #F87171;")
        self.status.show()

    @Slot()
    def on_finished(self):
        self.set_busy(False)
        self.worker = None

        if self.imported_course is not None:
            self.accept()

    def reject(self):
        if not self.busy:
            super().reject()

    def closeEvent(self, event):
        if self.busy:
            event.ignore()
        else:
            super().closeEvent(event)
