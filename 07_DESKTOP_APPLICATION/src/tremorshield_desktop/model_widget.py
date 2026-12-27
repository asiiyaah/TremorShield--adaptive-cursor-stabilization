"""Model installation and explicit experimental assistance controls."""
from __future__ import annotations

from threading import Event

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtWidgets import QCheckBox, QFrame, QLabel, QProgressBar, QPushButton, QScrollArea, QVBoxLayout, QWidget
from .services.local_model import LocalRFManager
from .services.experimental_inference import PassiveObservation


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
    drivenRequested = Signal(bool)
    idle = Signal()

    def __init__(self, manager, parent=None):
        super().__init__(parent)
        self.manager = manager
        self.worker = None
        self.last_message = None
        self.observation = PassiveObservation(manager) if isinstance(manager, LocalRFManager) else None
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
        title = QLabel("ML Assistance", content)
        title.setObjectName("pageTitle")
        intro = QLabel("Optional interaction-aware stabilization and model observation.", content)
        intro.setObjectName("mutedText")
        intro.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(intro)
        card = QFrame(content)
        card.setObjectName("surfaceCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(18, 14, 18, 16)
        card_layout.setSpacing(10)
        heading = QLabel("Model status", card)
        heading.setObjectName("cardTitle")
        card_layout.addWidget(heading)
        self.status = QLabel(card)
        self.status.setObjectName("settingsFieldLabel")
        self.status.setWordWrap(True)
        self.detail = QLabel(card)
        self.detail.setObjectName("mutedText")
        self.detail.setWordWrap(True)
        self.progress = QProgressBar(card)
        self.progress.setAccessibleName("Model download progress")
        self.install = QPushButton("Install Model", card)
        self.install.setObjectName("primaryAction")
        self.cancel = QPushButton("Cancel Download", card)
        card_layout.addWidget(self.status)
        card_layout.addWidget(self.detail)
        card_layout.addWidget(self.progress)
        card_layout.addWidget(self.install, 0, Qt.AlignmentFlag.AlignLeft)
        card_layout.addWidget(self.cancel, 0, Qt.AlignmentFlag.AlignLeft)
        self.install.clicked.connect(self.start_install)
        self.cancel.clicked.connect(self.cancel_install)
        layout.addWidget(card)
        fallback = QLabel("Basic stabilization remains available without a model. "
                          "Installing a model does not enable ML-assisted stabilization.", content)
        fallback.setWordWrap(True)
        fallback.setObjectName("mutedText")
        layout.addWidget(fallback)
        self.driven = QCheckBox("Enable experimental ML driven stabilization", content)
        self.driven.setToolTip("Applies on the next stabilization start. Turning it off restores fallback immediately.")
        self.driven.toggled.connect(self.drivenRequested.emit)
        self.driven_status = QLabel("ML assistance disabled. Fallback stabilization is available.", content)
        self.driven_status.setWordWrap(True)
        self.driven_status.setObjectName("mutedText")
        layout.addWidget(self.driven)
        layout.addWidget(self.driven_status)
        self.observation_detail = QLabel("Experimental observation is off. Stabilization does not use these predictions.", content)
        self.observation_detail.setObjectName("mutedText")
        self.observation_detail.setWordWrap(True)
        self.observe_button = QPushButton("Start experimental observation", content)
        self.observe_button.clicked.connect(self.toggle_observation)
        layout.addWidget(self.observation_detail)
        layout.addWidget(self.observe_button, 0, Qt.AlignmentFlag.AlignLeft)
        layout.addStretch(1)
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self.refresh)
        self.observation_timer = QTimer(self)
        self.observation_timer.setInterval(250)
        self.observation_timer.timeout.connect(self.poll_observation)
        self.observation_detail.setVisible(self.observation is not None)
        self.observe_button.setVisible(self.observation is not None and manager.path.is_file())
        self.refresh()

    def set_driven_status(self, text):
        self.driven_status.setText(text)
        self.observe_button.setEnabled(not self.driven.isChecked())

    def refresh(self):
        snap = self.manager.snapshot
        labels = {"not_configured": "No approved model configured",
                  "not_available": "Available for installation",
                  "downloading": "Downloading model", "verifying": "Verifying model",
                  "ready": "Model files verified", "verification_failed": "Verification failed",
                  "error": "Installation failed", "loading": "Preparing model"}
        label = labels.get(snap.status.value, "Model unavailable")
        if isinstance(self.manager, LocalRFManager) and snap.status.value == "not_available":
            label = "Local model available, verification pending" if self.manager.path.is_file() else "Local model missing"
        if self.last_message == "Installation canceled.":
            label = "Installation canceled"
        self.status.setText(label)
        self.detail.setText(self.last_message or snap.error or
            ("The authorized local model supports experimental ML-assisted stabilization and observation."
             if isinstance(self.manager, LocalRFManager) else
             "Installation is unavailable until an approved deployment is configured."
             if self.manager.deployment is None else "Model installation is optional."))
        busy = self.worker is not None
        can_install = not isinstance(self.manager, LocalRFManager) and self.manager.deployment is not None and not busy and snap.status.value in {
            "not_available", "error", "verification_failed"
        }
        self.install.setText("Retry" if snap.status.value in {"error", "verification_failed"} else "Install Model")
        self.install.setEnabled(can_install)
        self.install.setVisible(can_install)
        can_cancel = busy and snap.status.value == "downloading" and not self.worker.cancel_event.is_set()
        self.cancel.setEnabled(can_cancel)
        self.cancel.setVisible(can_cancel)
        if snap.bytes_total:
            self.progress.setRange(0, snap.bytes_total)
            self.progress.setValue(snap.bytes_received)
        elif busy:
            self.progress.setRange(0, 0)
        else:
            self.progress.setRange(0, 100)
            self.progress.setValue(100 if snap.status.value == "ready" else 0)
        self.progress.setVisible(busy or snap.status.value == "ready")
        status = ("local_available" if isinstance(self.manager, LocalRFManager)
                  and snap.status.value == "not_available" and self.manager.path.is_file()
                  else snap.status.value)
        self.statusChanged.emit(status)

    @property
    def observation_active(self):
        return self.observation is not None and self.observation.active

    def toggle_observation(self):
        if self.observation is None:
            return
        if self.observation_active:
            self.observation.stop()
            self.observe_button.setEnabled(False)
        elif self.observation.start():
            self.observe_button.setText("Stop experimental observation")
            self.observation_timer.start()

    def stop_observation(self):
        if self.observation is not None:
            self.observation.stop()
            self.observe_button.setEnabled(False)

    def poll_observation(self):
        state, prediction, confidence, latency, error = self.observation.snapshot()
        label = prediction.label if prediction else "No fresh prediction"
        if prediction and getattr(prediction, "source", None) == "inactivity":
            label = "Idle (inactivity)"
        score = f"{confidence:.1%}" if prediction and confidence is not None else "—"
        delay = f"{latency * 1000:.0f} ms" if latency is not None else "—"
        self.observation_detail.setText(f"Experimental observation: {state} · {label} · Confidence {score} · {delay}"
                                        + (f" · {error}" if error else ""))
        self.refresh()
        if not self.observation_active:
            self.observation_timer.stop()
            self.observe_button.setText("Start experimental observation")
            self.observe_button.setEnabled(not self.driven.isChecked())
            self.idle.emit()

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
