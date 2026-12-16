from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
    QStackedWidget,
    QButtonGroup,
)
from .pages.dashboard import DashboardPage
from .pages.library import LibraryPage
from PySide6.QtWidgets import QMessageBox
from .pages.course_details import CourseDetailsPage
from PySide6.QtWidgets import QDialog
from .dialogs.add_course import AddCourseDialog
from PySide6.QtCore import QThreadPool, Slot
from PySide6.QtWidgets import QProgressDialog

from .services import CourseService
from .workers import Worker
from PySide6.QtCore import QTimer
from .watcher import DatabaseWatcher
from .preferences import Preferences
from .theme import ThemeManager
from .pages.settings import SettingsPage
from PySide6.QtGui import QShortcut, QKeySequence
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("CourseTrack")
        self.resize(1100, 720)
        self.setMinimumSize(800, 500)
        self.preferences = Preferences()
        self.setup_ui()
    def setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.pages = QStackedWidget()

        layout.addWidget(self.create_sidebar())
        layout.addWidget(self.pages, 1)

        self.details = CourseDetailsPage()
        self.pages.addWidget(self.details)

        self.previous_page = 1
        self.dirty_pages = set()

        self.dashboard.course_requested.connect(
            self.open_course
        )

        self.library.course_requested.connect(
            self.open_course
        )

        self.completed.course_requested.connect(
            self.open_course
        )

        self.details.back_requested.connect(
            self.go_back
        )

        self.details.progress_changed.connect(
            self.mark_progress_dirty
        )
        self.library.add_requested.connect(
            self.add_course
        )

        self.sync_worker = None
        self.sync_dialog = None

        for page in (
            self.dashboard,
            self.library,
            self.completed,
        ):
            page.sync_requested.connect(
                self.sync_course
            )

            page.remove_requested.connect(
                self.remove_course
            )

        self.pages.setCurrentIndex(0)

        self.refresh_timer = QTimer(self)
        self.refresh_timer.setSingleShot(True)
        self.refresh_timer.setInterval(300)

        self.refresh_timer.timeout.connect(
            self.refresh_visible_page
        )

        self.watcher = DatabaseWatcher(
            self,
            interval=2000,
        )

        self.watcher.changed.connect(
            self.on_database_changed
        )

        self.watcher.error.connect(
            self.on_watcher_error
        )

        self.watcher.start()

        self.settings_page.settings_changed.connect(
            self.apply_preferences
        )

        self.apply_preferences()
        self.setup_shortcuts()

    def create_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 24, 16, 20)
        layout.setSpacing(8)

        logo = QLabel("CourseTrack")
        logo.setObjectName("logo")

        layout.addWidget(logo)
        layout.addSpacing(24)

        section = QLabel("WORKSPACE")
        section.setObjectName("sectionLabel")
        layout.addWidget(section)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        pages = [
            ("Overview", "Keep learning. One lesson at a time."),
            ("My courses", "Manage your learning journey."),
            ("Completed", "Celebrate your achievements."),
            ("Settings", "Make CourseTrack yours."),
        ]

        for index, (title, description) in enumerate(pages):
            button = QPushButton(title)
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setMinimumHeight(44)

            self.nav_group.addButton(button, index)
            layout.addWidget(button)

            if index == 0:
                self.dashboard = DashboardPage()
                self.pages.addWidget(self.dashboard)

            elif index == 1:
                self.library = LibraryPage()
                self.pages.addWidget(self.library)

            elif index == 2:
                self.completed = LibraryPage(completed_only=True)
                self.pages.addWidget(self.completed)
            elif index == 3:
                self.settings_page = SettingsPage(
                    self.preferences
                )

                self.pages.addWidget(self.settings_page)
            else:
                self.pages.addWidget(
                    self.create_page(title, description)
                )

        self.nav_group.idClicked.connect(
            self.navigate
        )

        self.nav_group.button(0).setChecked(True)

        layout.addStretch()

        footer = QLabel("One lesson at a time.")
        footer.setObjectName("mutedLabel")
        layout.addWidget(footer)

        return sidebar

    def create_page(self, title, description):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(8)

        heading = QLabel(title)
        heading.setObjectName("pageTitle")

        subtitle = QLabel(description)
        subtitle.setObjectName("mutedLabel")

        layout.addWidget(heading)
        layout.addWidget(subtitle)
        layout.addStretch()

        return page

    
    def open_course(self, playlist_id):
        try:
            self.details.load_course(playlist_id)

        except Exception as error:
            QMessageBox.warning(
                self,
                "Could not open course",
                str(error),
            )
            return

        self.previous_page = self.pages.currentIndex()
        self.pages.setCurrentWidget(self.details)

    def go_back(self):
        self.navigate(self.previous_page)

    
    def navigate(self, index):
        self.pages.setCurrentIndex(index)

        self.refresh_if_needed()

        button = self.nav_group.button(index)

        if button is not None:
            button.setChecked(True)

    def mark_progress_dirty(self):
        self.dirty_pages.update((0, 1, 2))

    def refresh_if_needed(self):
        index = self.pages.currentIndex()

        if index not in self.dirty_pages:
            return

        page = self.pages.currentWidget()

        page.refresh()

        self.dirty_pages.discard(index)


    def add_course(self):
        dialog = AddCourseDialog(self)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.mark_progress_dirty()
            self.refresh_if_needed()

    def sync_course(self, playlist_id):
        if self.sync_worker is not None:
            return

        self.sync_dialog = QProgressDialog(
            "Fetching course updates from YouTube...",
            "",
            0,
            0,
            self,
        )

        self.sync_dialog.setWindowTitle("Sync course")
        self.sync_dialog.setCancelButton(None)
        self.sync_dialog.setMinimumDuration(0)
        self.sync_dialog.setModal(True)
        self.sync_dialog.setAutoClose(False)

        self.sync_worker = Worker(
            CourseService.sync_course,
            playlist_id,
        )

        self.sync_worker.signals.result.connect(
            self.on_sync_success
        )

        self.sync_worker.signals.error.connect(
            self.on_sync_error
        )

        self.sync_worker.signals.finished.connect(
            self.on_sync_finished
        )

        self.sync_dialog.show()

        QThreadPool.globalInstance().start(
            self.sync_worker
        )

    @Slot(object)
    def on_sync_success(self, playlist):
        self.mark_progress_dirty()
        self.refresh_if_needed()

        self.statusBar().showMessage(
            f"Course synchronized: {playlist.title}",
            5000,
        )

    @Slot(str)
    def on_sync_error(self, error):
        self.sync_dialog.hide()

        QMessageBox.warning(
            self,
            "Synchronization failed",
            error,
        )

    @Slot()
    def on_sync_finished(self):
        if self.sync_dialog is not None:
            self.sync_dialog.close()
            self.sync_dialog.deleteLater()
            self.sync_dialog = None

        self.sync_worker = None

    def remove_course(self, playlist_id):
        try:
            playlist, _ = CourseService.get_course_details(
                playlist_id
            )

            answer = QMessageBox.question(
                self,
                "Remove course?",
                f"Remove '{playlist.title}'?\n\n"
                "All saved progress for this course "
                "will be permanently deleted.\n\n"
                "The original YouTube course will "
                "not be affected.",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel,
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

            CourseService.remove_course(playlist_id)

            self.mark_progress_dirty()
            self.refresh_if_needed()

            self.statusBar().showMessage(
                "Course removed successfully.",
                5000,
            )

        except Exception as error:
            QMessageBox.warning(
                self,
                "Could not remove course",
                str(error),
            )


    def on_database_changed(self):
        self.mark_progress_dirty()
        self.refresh_timer.start()

    
    def refresh_visible_page(self):
        if self.sync_worker is not None:
            self.refresh_timer.start()
            return

        current = self.pages.currentWidget()

        try:
            if current is self.details:
                self.details.refresh()
            else:
                self.refresh_if_needed()

        except ValueError:
            if current is self.details:
                self.navigate(1)

        except Exception as error:
            self.statusBar().showMessage(
                f"Refresh failed: {error}",
                5000,
            )

    def on_watcher_error(self, error):
        self.statusBar().showMessage(
            f"Database watcher: {error}",
            5000,
        )
    def closeEvent(self, event):
        self.refresh_timer.stop()
        self.watcher.stop()

        super().closeEvent(event)

    
    def apply_preferences(self):
        p = self.preferences

        ThemeManager.apply(p.theme)

        self.watcher.timer.setInterval(
            p.refresh_interval
        )

        if p.auto_refresh:
            was_stopped = (
                self.watcher.connection is None
            )

            self.watcher.start()

            if was_stopped:
                self.mark_progress_dirty()
                self.refresh_if_needed()

        else:
            self.watcher.stop()
            self.refresh_timer.stop()

        spacing = 12 if p.compact_mode else 20
        margin = 18 if p.compact_mode else 28

        self.dashboard.layout.setSpacing(
            spacing
        )

        self.dashboard.layout.setContentsMargins(
            margin, margin, margin, margin
        )

        for page in (
            self.library,
            self.completed,
            self.details,
        ):
            page.layout().setContentsMargins(
                margin, margin, margin, margin
            )

            page.layout().setSpacing(spacing)

    def setup_shortcuts(self):

        self.shortcuts = []

        actions = {
            "Ctrl+1": lambda: self.navigate(0),
            "Ctrl+2": lambda: self.navigate(1),
            "Ctrl+3": lambda: self.navigate(2),
            "Ctrl+,": lambda: self.navigate(3),
            "Ctrl+N": self.add_course,
            "Ctrl+R": self.manual_refresh,
            "Ctrl+Q": self.close,
        }

        for keys, callback in actions.items():

            shortcut = QShortcut(
                QKeySequence(keys),
                self,
            )

            shortcut.activated.connect(callback)

            self.shortcuts.append(shortcut)

    def manual_refresh(self):
        self.mark_progress_dirty()
        self.refresh_visible_page()

        self.statusBar().showMessage(
            "Refresh requested.",
            2000,
        )
