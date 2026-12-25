"""Optional, explicit model installation. This view never enables inference."""
from __future__ import annotations

from threading import Event

from PySide6.QtCore import QThread, QTimer, Signal
from PySide6.QtWidgets import QLabel, QProgressBar, QPushButton, QScrollArea, QVBoxLayout, QWidget


class ModelInstallWorker(QThread):
    def __init__(self, manager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.cancel_event = Event()
        self.error = None

    def run(self):
        try:
            self.manager.prepare(allow_download=True, cancel_event=self.cancel_event)
        except Exception as exc:
            self.error = f"{type(exc).__name__}: {exc}"


class ModelWidget(QWidget):
    statusChanged = Signal(str)
    idle = Signal()

    def __init__(self, manager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.worker = None
        self.last_message = None
        outer = QVBoxLayout(self)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        content = QWidget(scroll)
        scroll.setWidget(content)
        outer.addWidget(scroll)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(26, 20, 26, 20)
        layout.setSpacing(14)
        title = QLabel("ML Model", self)
        title.setObjectName("brandTitle")
        self.status = QLabel(self)
        self.status.setWordWrap(True)
        self.detail = QLabel(self)
        self.detail.setWordWrap(True)
        self.progress = QProgressBar(self)
        self.progress.setAccessibleName("Model download progress")
        self.install = QPushButton("Install or retry", self)
        self.cancel = QPushButton("Cancel download", self)
        for button in (self.install, self.cancel):
            button.setMinimumHeight(44)
            layout.addWidget(button)
        self.install.clicked.connect(self.start_install)
        self.cancel.clicked.connect(self.cancel_install)
        layout.insertWidget(0, title)
        layout.insertWidget(1, self.status)
        layout.insertWidget(2, self.detail)
        layout.insertWidget(3, self.progress)
        fallback = QLabel("Basic stabilization remains available without a model. "
                          "Installing a model does not enable ML-assisted stabilization.", self)
        fallback.setWordWrap(True)
        fallback.setObjectName("mutedText")
        layout.addWidget(fallback)
        layout.addStretch(1)
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.refresh)
        self.refresh()

    def refresh(self):
        snap = self.manager.snapshot
        labels = {"not_configured": "No approved model configured",
                  "not_available": "Model unavailable",
                  "downloading": "Downloading model", "verifying": "Verifying model",
                  "ready": "Model files verified", "verification_failed": "Verification failed",
                  "error": "Installation failed", "loading": "Preparing model"}
        label = labels.get(snap.status.value, "Model unavailable")
        if self.last_message == "Installation canceled.":
            label = "Installation canceled"
        self.status.setText(label)
        self.detail.setText(self.last_message or snap.error or
            ("Installation is unavailable until an approved deployment is configured."
             if self.manager.deployment is None else "Model installation is optional."))
        busy = self.worker is not None
        self.install.setEnabled(self.manager.deployment is not None and not busy and snap.status.value != "ready")
        self.cancel.setEnabled(busy and not self.worker.cancel_event.is_set())
        if snap.bytes_total:
            self.progress.setRange(0, snap.bytes_total)
            self.progress.setValue(snap.bytes_received)
        elif busy:
            self.progress.setRange(0, 0)
        else:
            self.progress.setRange(0, 100)
            self.progress.setValue(100 if snap.status.value == "ready" else 0)
        self.progress.setVisible(busy or snap.status.value == "ready")
        self.statusChanged.emit(snap.status.value)

    def start_install(self):
        if self.worker is not None or self.manager.deployment is None:
            return
        self.last_message = None
        self.worker = ModelInstallWorker(self.manager, self)
        self.worker.finished.connect(self._finished)
        self.worker.start()
        self.timer.start()
        self.refresh()

    def cancel_install(self):
        if self.worker is not None:
            self.worker.cancel_event.set()
            self.last_message = "Cancellation requested."
            self.refresh()

    def _finished(self):
        worker = self.worker
        if worker is None:
            return
        self.last_message = ("Installation canceled." if worker.cancel_event.is_set() and worker.error
                             else worker.error)
        self.worker = None
        worker.deleteLater()
        self.timer.stop()
        self.refresh()
        self.idle.emit()
