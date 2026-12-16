
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from .main_window import MainWindow


def main():
    app = QApplication(sys.argv)

    app.setApplicationName("CourseTrack")
    app.setStyle("Fusion")

    theme_path = (
        Path(__file__).resolve().parent
        / "styles"
        / "dark.qss"
    )

    app.setStyleSheet(
        theme_path.read_text(encoding="utf-8")
    )

    window = MainWindow()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
