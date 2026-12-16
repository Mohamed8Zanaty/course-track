
import sqlite3

from PySide6.QtCore import QObject, QTimer, Signal

from .. import db


class DatabaseWatcher(QObject):

    changed = Signal()
    error = Signal(str)

    def __init__(self, parent=None, interval=2000):
        super().__init__(parent)

        self.connection = None
        self.last_version = None

        self.timer = QTimer(self)
        self.timer.setInterval(interval)
        self.timer.timeout.connect(self.check)

    def start(self):
        if self.connection is not None:
            return

        self.connection = db.connect()

        self.connection.execute(
            "PRAGMA busy_timeout = 50"
        )

        self.last_version = self.get_version()

        self.timer.start()

    def get_version(self):
        return self.connection.execute(
            "PRAGMA data_version"
        ).fetchone()[0]

    def check(self):
        if self.connection is None:
            return

        try:
            version = self.get_version()

            if version != self.last_version:
                self.last_version = version
                self.changed.emit()

        except sqlite3.OperationalError:
            # Database may temporarily be busy.
            # Retry on the next timer tick.
            return

        except Exception as error:
            self.error.emit(str(error))

    def stop(self):
        self.timer.stop()

        if self.connection is not None:
            self.connection.close()
            self.connection = None

        self.last_version = None
