
import re
from pathlib import Path

from PySide6.QtWidgets import QApplication


THEMES = {
    "midnight": {
        "name": "Midnight Purple",
        "background": "#10121A",
        "sidebar": "#171A25",
        "surface": "#1C2030",
        "surface_hover": "#292E40",
        "border": "#34394B",
        "text": "#F4F4FF",
        "muted": "#B0B6CA",
        "accent": "#8B5CF6",
        "accent_light": "#A78BFA",
        "accent_surface": "#30244D",
    },
    "ocean": {
        "name": "Ocean Blue",
        "background": "#0B1220",
        "sidebar": "#111C2E",
        "surface": "#1E293B",
        "surface_hover": "#28384D",
        "border": "#334155",
        "text": "#F1F5F9",
        "muted": "#A9B8CC",
        "accent": "#0369A1",
        "accent_light": "#38BDF8",
        "accent_surface": "#173A54",
    },
    "forest": {
        "name": "Forest Green",
        "background": "#101C18",
        "sidebar": "#14241D",
        "surface": "#1C2D26",
        "surface_hover": "#293F35",
        "border": "#385347",
        "text": "#ECFDF5",
        "muted": "#A7C4B6",
        "accent": "#047857",
        "accent_light": "#34D399",
        "accent_surface": "#204536",
    },
    "light": {
        "name": "Minimal Light",
        "background": "#F1F5F9",
        "sidebar": "#E2E8F0",
        "surface": "#FFFFFF",
        "surface_hover": "#E2E8F0",
        "border": "#CBD5E1",
        "text": "#1E293B",
        "muted": "#64748B",
        "accent": "#7C3AED",
        "accent_light": "#6D28D9",
        "accent_surface": "#EDE9FE",
    },
}


class ThemeManager:

    @staticmethod
    def apply(theme_name="midnight"):
        theme = THEMES.get(
            theme_name,
            THEMES["midnight"],
        )

        path = (
            Path(__file__).parent
            / "styles"
            / "dark.qss"
        )

        stylesheet = path.read_text(
            encoding="utf-8"
        )

        original = THEMES["midnight"]

        replacements = {
            original[key].lower(): theme[key]
            for key in original
            if key != "name"
        }

        pattern = re.compile(
            "|".join(
                re.escape(color)
                for color in replacements
            ),
            re.IGNORECASE,
        )

        stylesheet = pattern.sub(
            lambda match: replacements[
                match.group().lower()
            ],
            stylesheet,
        )

        app = QApplication.instance()

        if app is not None:
            app.setStyleSheet(stylesheet)

        return theme
