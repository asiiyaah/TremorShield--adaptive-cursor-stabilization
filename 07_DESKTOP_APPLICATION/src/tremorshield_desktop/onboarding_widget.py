"""One-time first-launch welcome and ML availability information."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QDialog, QLabel, QPushButton, QVBoxLayout


class FirstLaunchDialog(QDialog):
    continueRequested = Signal()
    modelSetupRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("firstLaunchSetup")
        self.setWindowTitle("Welcome to TREMORSHIELD")
        self.setMinimumWidth(500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 28, 30, 26)
        layout.setSpacing(14)

        title = QLabel("Welcome to TREMORSHIELD", self)
        title.setObjectName("brandTitle")
        subtitle = QLabel("Context-aware cursor stabilization for Windows.", self)
        subtitle.setObjectName("brandSubtitle")
        explanation = QLabel(
            "Basic stabilization is available now. Model setup is optional.",
            self,
        )
        explanation.setWordWrap(True)
        explanation.setObjectName("mutedText")

        self.model_status = QLabel("Model not configured", self)
        self.model_status.setObjectName("modelLifecycleStatus")
        self.model_message = QLabel(
            "Model setup is available from the dashboard.",
            self,
        )
        self.model_message.setWordWrap(True)
        self.model_message.setObjectName("mutedText")
        self.error = QLabel("", self)
        self.error.setObjectName("settingsStatus")
        self.error.setWordWrap(True)

        self.model_button = QPushButton("Open model setup", self)
        self.model_button.setMinimumHeight(44)
        self.model_button.clicked.connect(self.modelSetupRequested.emit)
        self.continue_button = QPushButton("Continue to dashboard", self)
        self.continue_button.setObjectName("primaryAction")
        self.continue_button.setMinimumHeight(44)
        self.continue_button.clicked.connect(self.continueRequested.emit)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(5)
        layout.addWidget(explanation)
        layout.addSpacing(4)
        layout.addWidget(self.model_status)
        layout.addWidget(self.model_message)
        layout.addWidget(self.error)
        layout.addStretch(1)
        layout.addWidget(self.model_button)
        layout.addWidget(self.continue_button)

    def set_model_status(self, status: str, message: str | None = None) -> None:
        labels = {
            "not_configured": "Model not configured",
            "local_available": "Local experimental model available",
            "not_available": "Model unavailable",
            "downloading": "Model download in progress",
            "verifying": "Verifying model integrity",
            "loading": "Loading model",
            "ready": "Model ready",
            "verification_failed": "Model verification failed",
            "error": "Model setup error",
        }
        self.model_status.setText(labels.get(status, "Model unavailable"))
        if message:
            self.model_message.setText(message)

    def set_save_error(self, message: str) -> None:
        self.error.setText(message)

    def closeEvent(self, event):
        event.ignore()
        self.continueRequested.emit()

    def reject(self):
        self.continueRequested.emit()
