
from PySide6.QtCore import QSettings


class Preferences:

    def __init__(self):
        self.settings = QSettings(
            "CourseTrack",
            "CourseTrack",
        )

    @property
    def theme(self):
        return self.settings.value(
            "appearance/theme",
            "midnight",
            type=str,
        )

    @theme.setter
    def theme(self, value):
        self.settings.setValue(
            "appearance/theme", value
        )

    @property
    def refresh_interval(self):
        return self.settings.value(
            "tracking/refresh_interval",
            2000,
            type=int,
        )

    @refresh_interval.setter
    def refresh_interval(self, value):
        self.settings.setValue(
            "tracking/refresh_interval",
            max(1000, int(value)),
        )

    @property
    def auto_refresh(self):
        return self.settings.value(
            "tracking/auto_refresh",
            True,
            type=bool,
        )

    @auto_refresh.setter
    def auto_refresh(self, value):
        self.settings.setValue(
            "tracking/auto_refresh", value
        )

    @property
    def compact_mode(self):
        return self.settings.value(
            "appearance/compact_mode",
            False,
            type=bool,
        )

    @compact_mode.setter
    def compact_mode(self, value):
        self.settings.setValue(
            "appearance/compact_mode", value
        )

    def save(self):
        self.settings.sync()

    def reset(self):
        self.settings.clear()
        self.settings.sync()
