"""About page for the TREMORSHIELD desktop application."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from . import __version__


class AboutWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("aboutPage")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(14)
        root = Path(__file__).resolve().parents[2]
        icon = QLabel(self)
        icon.setObjectName("aboutIcon")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pixmap = QPixmap(str(root / "assets" / "tremorshield.svg"))
        if not pixmap.isNull():
            icon.setPixmap(pixmap.scaled(112, 112))
        else:
            icon.setText("TREMORSHIELD")
        title = QLabel("TREMORSHIELD", self)
        title.setObjectName("brandTitle")
        version = QLabel(f"Version {__version__}", self)
        version.setObjectName("applicationVersion")
        purpose = QLabel(
            "A desktop cursor stabilization research application. Calibration and filtering behavior are experimental.",
            self,
        )
        purpose.setWordWrap(True)
        state = QLabel(
            "The application starts with stabilization OFF. Native Windows tray and cursor behavior must be verified on the target system.",
            self,
        )
        state.setWordWrap(True)
        layout.addWidget(icon)
        layout.addWidget(title)
        layout.addWidget(version)
        layout.addWidget(purpose)
        layout.addWidget(state)
        layout.addStretch(1)
