"""User-facing help and application identity."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget

from . import __version__
from .resources import resource_path


class AboutWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("aboutPage")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content = QWidget()
        content.setObjectName("pageContent")
        scroll.setWidget(content)
        outer.addWidget(scroll)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(12)
        title = QLabel("Help / About", content)
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        identity = QFrame(content)
        identity.setObjectName("surfaceCard")
        row = QHBoxLayout(identity)
        row.setContentsMargins(18, 14, 18, 14)
        icon = QLabel(identity)
        icon.setObjectName("aboutIcon")
        pixmap = QPixmap(str(resource_path("assets/tremorshield.svg")))
        icon.setPixmap(pixmap.scaled(48, 48, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        row.addWidget(icon)
        copy = QVBoxLayout()
        name = QLabel("TREMORSHIELD", identity)
        name.setObjectName("cardTitle")
        copy.addWidget(name)
        version = QLabel(f"Version {__version__}", identity)
        version.setObjectName("mutedText")
        version.setWordWrap(True)
        copy.addWidget(version)
        row.addLayout(copy, 1)
        layout.addWidget(identity)
        sections = (
            ("Getting started", "Stabilization starts OFF when the app opens. Use Overview to enable it and adjust smoothing to suit your movement."),
            ("Keyboard shortcuts", "Ctrl + Alt + S enables stabilization. Ctrl + Alt + D disables it."),
            ("Emergency bypass", "Use Emergency bypass to immediately return to raw cursor movement."),
            ("Basic troubleshooting", "If stabilization stops, check the status message. Restart the application if the problem continues."),
            ("About the application", "TREMORSHIELD helps reduce unwanted cursor movement across supported Windows applications."),
        )
        for heading, text in sections:
            card = QFrame(content)
            card.setObjectName("surfaceCard")
            box = QVBoxLayout(card)
            box.setContentsMargins(18, 12, 18, 12)
            box.setSpacing(5)
            label = QLabel(heading, card)
            label.setObjectName("cardTitle")
            body = QLabel(text, card)
            body.setObjectName("mutedText")
            body.setWordWrap(True)
            box.addWidget(label)
            box.addWidget(body)
            layout.addWidget(card)
        layout.addStretch(1)
