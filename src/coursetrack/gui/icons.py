
from functools import lru_cache

from PySide6.QtCore import QByteArray, Qt, QRectF
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer


ICONS = {
    "dashboard": """
        <rect x="3" y="3" width="7" height="9" rx="1"/>
        <rect x="14" y="3" width="7" height="5" rx="1"/>
        <rect x="14" y="12" width="7" height="9" rx="1"/>
        <rect x="3" y="16" width="7" height="5" rx="1"/>
    """,

    "library": """
        <path d="M4 4v16"/>
        <path d="M9 4v16"/>
        <path d="M14 4l6 16"/>
    """,

    "completed": """
        <circle cx="12" cy="12" r="9"/>
        <path d="m8 12 3 3 5-6"/>
    """,

    "settings": """
        <circle cx="12" cy="12" r="3"/>
        <path d="M12 2v3 M12 19v3
                 M2 12h3 M19 12h3
                 M5 5l2 2 M17 17l2 2
                 M5 19l2-2 M17 7l2-2"/>
        <circle cx="12" cy="12" r="7"/>
    """,

    "play": """
        <path d="m8 5 12 7-12 7z"/>
    """,

    "plus": """
        <path d="M12 5v14 M5 12h14"/>
    """,

    "clock": """
        <circle cx="12" cy="12" r="9"/>
        <path d="M12 7v5l3 2"/>
    """,

    "search": """
        <circle cx="10.5" cy="10.5" r="6.5"/>
        <path d="m16 16 5 5"/>
    """,

    "refresh": """
        <path d="M20 7v5h-5"/>
        <path d="M4 17v-5h5"/>
        <path d="M6 7a7 7 0 0 1 14 5"/>
        <path d="M18 17a7 7 0 0 1-14-5"/>
    """,

    "trash": """
        <path d="M4 7h16 M9 7V4h6v3"/>
        <path d="m6 7 1 13h10l1-13"/>
        <path d="M10 11v5 M14 11v5"/>
    """,

    "back": """
        <path d="m12 5-7 7 7 7"/>
        <path d="M5 12h15"/>
    """,

    "more": """
        <circle cx="5" cy="12" r="1"/>
        <circle cx="12" cy="12" r="1"/>
        <circle cx="19" cy="12" r="1"/>
    """,

    "external": """
        <path d="M14 3h7v7"/>
        <path d="m21 3-11 11"/>
        <path d="M10 3H5a2 2 0 0 0-2 2v14
                 a2 2 0 0 0 2 2h14
                 a2 2 0 0 0 2-2v-5"/>
    """,
}


@lru_cache(maxsize=256)
def get_icon(name, color="#B0B6CA", size=24):

    if name not in ICONS:
        raise ValueError(f"Unknown icon: {name}")

    svg = f"""
        <svg xmlns="http://www.w3.org/2000/svg"
             width="24"
             height="24"
             viewBox="0 0 24 24"
             fill="none"
             stroke="{color}"
             stroke-width="1.8"
             stroke-linecap="round"
             stroke-linejoin="round">

            {ICONS[name]}

        </svg>
    """

    renderer = QSvgRenderer(
        QByteArray(svg.encode("utf-8"))
    )

    pixmap = QPixmap(size * 2, size * 2)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(
        QPainter.RenderHint.Antialiasing
    )

    renderer.render(
        painter,
        QRectF(0, 0, size * 2, size * 2)
    )

    painter.end()

    pixmap.setDevicePixelRatio(2)

    return QIcon(pixmap)
