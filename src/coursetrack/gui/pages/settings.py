
from PySide6.QtCore import Signal, QSignalBlocker
from PySide6.QtWidgets import (
    QWidget,
    QFrame,
    QLabel,
    QComboBox,
    QCheckBox,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea,
    QMessageBox,
)

from ..preferences import Preferences
from ..theme import THEMES


class SettingsPage(QWidget):

    settings_changed = Signal()

    def __init__(self, preferences):
        super().__init__()

        self.preferences = preferences

        self.setup_ui()
        self.load_settings()

    def setup_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)

        content = QWidget()

        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 28, 28, 20)
        layout.setSpacing(18)

        heading = QLabel("Settings")
        heading.setObjectName("pageTitle")

        subtitle = QLabel("Make CourseTrack yours.")
        subtitle.setObjectName("mutedLabel")

        layout.addWidget(heading)
        layout.addWidget(subtitle)

        # Appearance
        card, section = self.create_section(
            "Appearance"
        )

        self.theme_select = QComboBox()

        for key, theme in THEMES.items():
            self.theme_select.addItem(
                theme["name"], key
            )

        self.compact_check = QCheckBox()

        section.addLayout(
            self.create_row(
                "Application theme",
                "Choose your preferred color palette.",
                self.theme_select,
            )
        )

        section.addLayout(
            self.create_row(
                "Compact mode",
                "Reduce spacing in the interface.",
                self.compact_check,
            )
        )

        layout.addWidget(card)

        # Progress tracking
        card, section = self.create_section(
            "Progress tracking"
        )

        self.auto_refresh_check = QCheckBox()

        self.interval_select = QComboBox()

        for seconds in (1, 2, 5, 10):
            self.interval_select.addItem(
                f"{seconds} seconds",
                seconds * 1000,
            )

        section.addLayout(
            self.create_row(
                "Automatic refresh",
                "Detect external database changes.",
                self.auto_refresh_check,
            )
        )

        section.addLayout(
            self.create_row(
                "Refresh interval",
                "How often to check for updates.",
                self.interval_select,
            )
        )

        layout.addWidget(card)

        # About
        card, section = self.create_section(
            "About CourseTrack"
        )

        about = QLabel(
            "Version 0.2.1\n"
            "Built with Python and PySide6.\n"
            "One lesson at a time."
        )

        about.setObjectName("mutedLabel")
        section.addWidget(about)

        layout.addWidget(card)

        # Restore defaults
        reset = QPushButton("Restore defaults")
        reset.setObjectName("secondaryButton")
        reset.clicked.connect(self.restore_defaults)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(reset)

        layout.addLayout(buttons)
        layout.addStretch()

        scroll.setWidget(content)
        root.addWidget(scroll)

        # Signals
        self.theme_select.currentIndexChanged.connect(
            self.save_settings
        )

        self.interval_select.currentIndexChanged.connect(
            self.save_settings
        )

        self.auto_refresh_check.toggled.connect(
            self.save_settings
        )

        self.compact_check.toggled.connect(
            self.save_settings
        )

    def create_section(self, title):
        card = QFrame()
        card.setObjectName("settingsCard")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(16)

        heading = QLabel(title)
        heading.setObjectName("sectionTitle")

        layout.addWidget(heading)

        return card, layout

    def create_row(self, title, description, control):
        row = QHBoxLayout()
        row.setSpacing(16)

        info = QVBoxLayout()
        info.setSpacing(4)

        label = QLabel(title)
        label.setObjectName("settingTitle")

        detail = QLabel(description)
        detail.setObjectName("mutedLabel")
        detail.setWordWrap(True)

        info.addWidget(label)
        info.addWidget(detail)

        row.addLayout(info, 1)
        row.addWidget(control)

        return row

    def load_settings(self):
        p = self.preferences

        with (
            QSignalBlocker(self.theme_select),
            QSignalBlocker(self.interval_select),
            QSignalBlocker(self.auto_refresh_check),
            QSignalBlocker(self.compact_check),
        ):
            index = self.theme_select.findData(
                p.theme
            )
            self.theme_select.setCurrentIndex(
                max(0, index)
            )

            index = self.interval_select.findData(
                p.refresh_interval
            )
            self.interval_select.setCurrentIndex(
                index if index >= 0 else 1
            )

            self.auto_refresh_check.setChecked(
                p.auto_refresh
            )

            self.compact_check.setChecked(
                p.compact_mode
            )

        self.interval_select.setEnabled(
            p.auto_refresh
        )

    def save_settings(self, *_):
        p = self.preferences

        p.theme = self.theme_select.currentData()
        p.refresh_interval = (
            self.interval_select.currentData()
        )

        p.auto_refresh = (
            self.auto_refresh_check.isChecked()
        )

        p.compact_mode = (
            self.compact_check.isChecked()
        )

        self.interval_select.setEnabled(
            p.auto_refresh
        )

        p.save()

        self.settings_changed.emit()

    def restore_defaults(self):
        answer = QMessageBox.question(
            self,
            "Restore defaults?",
            "Reset application preferences?\n\n"
            "Your courses and progress will not "
            "be affected.",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )

        if answer == QMessageBox.StandardButton.Yes:
            self.preferences.reset()
            self.load_settings()
            self.settings_changed.emit()
