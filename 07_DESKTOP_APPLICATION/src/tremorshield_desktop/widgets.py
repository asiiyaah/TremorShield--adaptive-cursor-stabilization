"""Small, accessible Qt windows used by the tray host."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .runtime_controller import RuntimeSnapshot, RuntimeStatus


class _StatusView:
    def set_runtime_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        self._snapshot = snapshot
        status = snapshot.status
        self.status_value.setText(status.value.upper())
        self.status_detail.setText(snapshot.detail or self._status_description(status))
        self.status_value.setProperty("runtimeState", status.value)
        self.status_value.style().unpolish(self.status_value)
        self.status_value.style().polish(self.status_value)

    @staticmethod
    def _status_description(status: RuntimeStatus) -> str:
        return {
            RuntimeStatus.OFF: "Stabilization is off. Raw cursor movement is passing through.",
            RuntimeStatus.STARTING: "Preparing cursor stabilization…",
            RuntimeStatus.ON: "The backend confirmed stabilization is active.",
            RuntimeStatus.BYPASS: "Filtering is bypassed. Native input is passed through.",
            RuntimeStatus.ERROR: "The backend reported an error. Stabilization is not confirmed active.",
        }[status]


class CompactControlPanel(QWidget, _StatusView):
    activateRequested = Signal()
    deactivateRequested = Signal()
    bypassRequested = Signal()
    dashboardRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self.setObjectName("compactControlPanel")
        self.setWindowTitle("TREMORSHIELD")
        self.setMinimumWidth(340)
        self.setAccessibleName("TREMORSHIELD quick controls")
        self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)

        frame = QFrame(self)
        frame.setObjectName("panelCard")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        title = QLabel("TREMORSHIELD", frame)
        title.setObjectName("brandTitle")
        subtitle = QLabel("Cursor stabilization", frame)
        subtitle.setObjectName("brandSubtitle")
        self.status_value = QLabel("OFF", frame)
        self.status_value.setObjectName("runtimeStatus")
        self.status_value.setAccessibleName("Runtime status")
        self.status_detail = QLabel(self._status_description(RuntimeStatus.OFF), frame)
        self.status_detail.setWordWrap(True)
        self.status_detail.setObjectName("statusDetail")

        self.toggle_button = QPushButton("Turn stabilization ON", frame)
        self.toggle_button.setObjectName("stabilizationToggle")
        self.toggle_button.setMinimumHeight(48)
        self.toggle_button.setAccessibleName("Turn cursor stabilization on or off")
        self.toggle_button.clicked.connect(self._toggle)

        self.bypass_button = QPushButton("Emergency bypass", frame)
        self.bypass_button.setObjectName("emergencyBypass")
        self.bypass_button.setAccessibleName("Immediately bypass filtering")
        self.bypass_button.clicked.connect(self.bypassRequested.emit)

        shortcuts = QHBoxLayout()
        self.dashboard_button = QPushButton("Dashboard", frame)
        self.dashboard_button.setObjectName("openDashboard")
        self.dashboard_button.clicked.connect(self.dashboardRequested.emit)
        self.close_button = QPushButton("Close", frame)
        self.close_button.setObjectName("closePanel")
        self.close_button.clicked.connect(self.hide)
        shortcuts.addWidget(self.dashboard_button)
        shortcuts.addWidget(self.close_button)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(4)
        layout.addWidget(self.status_value)
        layout.addWidget(self.status_detail)
        layout.addSpacing(6)
        layout.addWidget(self.toggle_button)
        layout.addWidget(self.bypass_button)
        layout.addLayout(shortcuts)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.addWidget(frame)
        self.set_runtime_snapshot(self._snapshot)

    def _toggle(self) -> None:
        if self._snapshot.status == RuntimeStatus.ON:
            self.deactivateRequested.emit()
        elif self._snapshot.status != RuntimeStatus.STARTING:
            self.activateRequested.emit()

    def set_runtime_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        _StatusView.set_runtime_snapshot(self, snapshot)
        if snapshot.status == RuntimeStatus.ON:
            self.toggle_button.setText("Turn stabilization OFF")
            self.toggle_button.setEnabled(True)
        elif snapshot.status == RuntimeStatus.STARTING:
            self.toggle_button.setText("Starting…")
            self.toggle_button.setEnabled(False)
        else:
            self.toggle_button.setText("Turn stabilization ON")
            self.toggle_button.setEnabled(snapshot.status != RuntimeStatus.ERROR)
            if snapshot.status == RuntimeStatus.ERROR:
                self.toggle_button.setText(
                    "Acknowledge recovery & retry" if snapshot.recovery_required else "Restart stabilization"
                )
                self.toggle_button.setEnabled(True)


class DashboardWindow(QMainWindow, _StatusView):
    activateRequested = Signal()
    deactivateRequested = Signal()
    bypassRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("TREMORSHIELD Dashboard")
        self.setObjectName("dashboardWindow")
        self.setMinimumSize(900, 620)
        self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)

        body = QWidget(self)
        body_layout = QVBoxLayout(body)
        self.tabs = QTabWidget(body)
        self.tabs.setObjectName("dashboardNavigation")
        overview = QWidget(self.tabs)
        layout = QVBoxLayout(overview)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(14)
        title = QLabel("TREMORSHIELD", overview)
        title.setObjectName("brandTitle")
        subtitle = QLabel("Cursor stabilization overview", overview)
        subtitle.setObjectName("brandSubtitle")
        status_card = QFrame(overview)
        status_card.setObjectName("surfaceCard")
        status_layout = QVBoxLayout(status_card)
        status_layout.setContentsMargins(22, 18, 22, 18)
        status_layout.setSpacing(8)
        self.status_value = QLabel("OFF", status_card)
        self.status_value.setObjectName("runtimeStatus")
        self.status_value.setAccessibleName("Runtime status")
        self.status_detail = QLabel(_StatusView._status_description(RuntimeStatus.OFF), status_card)
        self.status_detail.setWordWrap(True)
        self.profile_value = QLabel("Profile: not loaded", status_card)
        self.profile_value.setObjectName("statusDetail")
        self.hook_health = QLabel("Global input hook: inactive", status_card)
        self.worker_health = QLabel("Processing worker: inactive", status_card)
        self.filter_health = QLabel("Filter: OFF", status_card)
        self.context_health = QLabel("Context: unavailable while stabilization is off", status_card)
        status_layout.addWidget(self.status_value)
        status_layout.addWidget(self.status_detail)
        status_layout.addWidget(self.profile_value)
        status_layout.addWidget(self.hook_health)
        status_layout.addWidget(self.worker_health)
        status_layout.addWidget(self.filter_health)
        status_layout.addWidget(self.context_health)
        filtering_card = QFrame(overview)
        filtering_card.setObjectName("surfaceCard")
        filtering_layout = QVBoxLayout(filtering_card)
        filtering_layout.setContentsMargins(22, 16, 22, 16)
        filtering_layout.addWidget(QLabel("Automatic stabilization", filtering_card))
        self.filtering_info = QLabel("Filtering adjusts automatically to movement and available context.", filtering_card)
        self.filtering_info.setObjectName("automaticFilteringInfo")
        self.filtering_info.setWordWrap(True)

        filtering_layout.addWidget(self.filtering_info)
        self.desktop_scope_info = QLabel(
            "When enabled, the native mouse hook processes movement across the Windows desktop, including other ordinary apps. The dashboard is only for controls and status; keyboard input is not processed. See Diagnostics for hook, worker, filter and available context status.",
            filtering_card,
        )
        self.desktop_scope_info.setWordWrap(True)
        self.desktop_scope_info.setObjectName("statusDetail")
        filtering_layout.addWidget(self.desktop_scope_info)
        actions = QHBoxLayout()
        self.toggle_button = QPushButton("Turn stabilization ON", overview)
        self.toggle_button.setObjectName("stabilizationToggle")
        self.toggle_button.setMinimumHeight(44)
        self.toggle_button.clicked.connect(self._toggle)
        self.bypass_button = QPushButton("Emergency bypass", overview)
        self.bypass_button.setObjectName("emergencyBypass")
        self.bypass_button.clicked.connect(self.bypassRequested.emit)
        actions.addWidget(self.toggle_button)
        actions.addWidget(self.bypass_button)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(10)
        layout.addWidget(status_card)
        layout.addWidget(filtering_card)
        layout.addLayout(actions)
        layout.addStretch(1)
        self.tabs.addTab(overview, "Overview")
        body_layout.addWidget(self.tabs)
        self.setCentralWidget(body)
        self.set_runtime_snapshot(self._snapshot)

    def set_calibration_widget(self, widget: QWidget) -> None:
        if self.tabs.indexOf(widget) < 0:
            self.tabs.addTab(widget, "Calibration")

    def set_profiles_widget(self, widget: QWidget) -> None:
        if self.tabs.indexOf(widget) < 0:
            self.tabs.addTab(widget, "Profiles")

    def set_settings_widget(self, widget: QWidget) -> None:
        if self.tabs.indexOf(widget) < 0:
            self.tabs.addTab(widget, "Settings")

    def set_diagnostics_widget(self, widget: QWidget) -> None:
        if self.tabs.indexOf(widget) < 0:
            self.tabs.addTab(widget, "Diagnostics")

    def set_about_widget(self, widget: QWidget) -> None:
        if self.tabs.indexOf(widget) < 0:
            self.tabs.addTab(widget, "About")

    def open_calibration(self) -> None:
        for index in range(self.tabs.count()):
            if self.tabs.tabText(index) == "Calibration":
                self.tabs.setCurrentIndex(index)
                break

    def open_profiles(self) -> None:
        for index in range(self.tabs.count()):
            if self.tabs.tabText(index) == "Profiles":
                self.tabs.setCurrentIndex(index)
                break

    def open_settings(self) -> None:
        self._open_tab("Settings")

    def open_diagnostics(self) -> None:
        self._open_tab("Diagnostics")

    def open_about(self) -> None:
        self._open_tab("About")

    def _open_tab(self, title: str) -> None:
        for index in range(self.tabs.count()):
            if self.tabs.tabText(index) == title:
                self.tabs.setCurrentIndex(index)
                break

    def set_profile_summary(self, profile_id: str, status: str) -> None:
        if status == "reset":
            self.profile_value.setText("Profile: personalization reset to defaults")
        elif profile_id:
            self.profile_value.setText(f"Profile: {profile_id} ({status})")

    def set_runtime_diagnostics(self, diagnostics) -> None:
        if diagnostics is None:
            self.hook_health.setText("Global input hook: unavailable")
            self.worker_health.setText("Processing worker: unavailable")
            self.filter_health.setText("Filter: unavailable")
            self.context_health.setText("Context: unavailable")
            return
        started = getattr(diagnostics, "started", None)
        hook = getattr(diagnostics, "input_alive", None)
        worker = getattr(diagnostics, "worker_alive", None)
        enabled = getattr(diagnostics, "enabled", None)
        reason = getattr(diagnostics, "bypass_reason", None)
        context = getattr(getattr(self, "_runtime_pipeline", None), "last_context_status", None)
        self.hook_health.setText(
            "Global input hook: active" if started and hook is True
            else "Global input hook: stopped" if hook is False
            else "Global input hook: inactive"
        )
        self.worker_health.setText(
            "Processing worker: healthy" if worker is True
            else "Processing worker: stopped" if worker is False
            else "Processing worker: unavailable"
        )
        if enabled is True:
            self.filter_health.setText("Filter: operating")
        elif reason and self._snapshot.status in {RuntimeStatus.BYPASS, RuntimeStatus.ERROR}:
            self.filter_health.setText(f"Filter: safety bypass ({reason})")
        else:
            self.filter_health.setText("Filter: OFF")
        if self._snapshot.status == RuntimeStatus.OFF:
            self.context_health.setText("Context: unavailable while stabilization is off")
        elif context in {"missing", "expired", "invalid", None}:
            self.context_health.setText("Context: motion-feature fallback; live semantic/ML context is unavailable")
        else:
            self.context_health.setText(f"Context: {context}")

    def set_runtime_pipeline(self, pipeline) -> None:
        self._runtime_pipeline = pipeline

    def _toggle(self) -> None:
        if self._snapshot.status == RuntimeStatus.ON:
            self.deactivateRequested.emit()
        elif self._snapshot.status != RuntimeStatus.STARTING:
            self.activateRequested.emit()

    def set_runtime_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        _StatusView.set_runtime_snapshot(self, snapshot)
        if snapshot.status == RuntimeStatus.ON:
            self.toggle_button.setText("Turn stabilization OFF")
            self.toggle_button.setEnabled(True)
        elif snapshot.status == RuntimeStatus.STARTING:
            self.toggle_button.setText("Starting…")
            self.toggle_button.setEnabled(False)
        else:
            self.toggle_button.setText(
                "Acknowledge recovery & retry"
                if snapshot.status == RuntimeStatus.ERROR and snapshot.recovery_required
                else "Turn stabilization ON"
            )
            self.toggle_button.setEnabled(True)

    def closeEvent(self, event) -> None:
        if getattr(self, "minimize_to_tray", True):
            event.ignore()
            self.hide()
            return
        super().closeEvent(event)
