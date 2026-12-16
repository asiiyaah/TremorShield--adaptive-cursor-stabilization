"""Small, accessible Qt windows used by the tray host."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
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
    profilesRequested = Signal()
    diagnosticsRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("TREMORSHIELD Dashboard")
        self.setObjectName("dashboardWindow")
        self.setMinimumSize(760, 520)
        self._snapshot = RuntimeSnapshot(RuntimeStatus.OFF)

        body = QWidget(self)
        body_layout = QVBoxLayout(body)
        self.tabs = QTabWidget(body)
        self.tabs.setObjectName("dashboardNavigation")
        overview = QWidget(self.tabs)
        layout = QVBoxLayout(overview)
        layout.setContentsMargins(26, 20, 26, 20)
        layout.setSpacing(12)
        title = QLabel("TREMORSHIELD", overview)
        title.setObjectName("brandTitle")
        subtitle = QLabel("Context-aware cursor stabilization", overview)
        subtitle.setObjectName("brandSubtitle")

        header = QVBoxLayout()
        brand = QVBoxLayout()
        brand.setSpacing(2)
        brand.addWidget(title)
        brand.addWidget(subtitle)
        header.addLayout(brand)
        self.scope_badge = QLabel("ACROSS SUPPORTED WINDOWS APPS", overview)
        self.scope_badge.setObjectName("scopeBadge")
        self.scope_badge.setAccessibleName("Works across supported Windows desktop applications")
        header.addWidget(self.scope_badge, 0, Qt.AlignmentFlag.AlignLeft)

        status_card = QFrame(overview)
        status_card.setObjectName("stabilizationCard")
        self.status_card = status_card
        status_card.setProperty("runtimeState", "off")
        status_layout = QHBoxLayout(status_card)
        status_layout.setContentsMargins(22, 18, 22, 18)
        status_layout.setSpacing(16)
        status_copy = QVBoxLayout()
        status_copy.setSpacing(4)
        self.status_value = QLabel("OFF", status_card)
        self.status_value.setObjectName("runtimeStatus")
        self.status_value.setAccessibleName("Runtime status")
        self.status_detail = QLabel(_StatusView._status_description(RuntimeStatus.OFF), status_card)
        self.status_detail.setWordWrap(True)
        status_copy.addWidget(self.status_value)
        status_copy.addWidget(self.status_detail)
        status_layout.addLayout(status_copy, 1)
        self.toggle_button = QPushButton("Turn stabilization ON", overview)
        self.toggle_button.setObjectName("stabilizationToggle")
        self.toggle_button.setMinimumSize(214, 48)
        self.toggle_button.setAccessibleName("Turn cursor stabilization on or off")
        self.toggle_button.clicked.connect(self._toggle)
        status_layout.addWidget(self.toggle_button, 0, Qt.AlignmentFlag.AlignVCenter)

        system_status = QWidget(overview)
        self.system_status = system_status
        system_layout = QHBoxLayout(system_status)
        system_layout.setContentsMargins(2, 0, 2, 0)
        system_layout.setSpacing(0)
        self.mouse_input_value = self._make_status_indicator(system_layout, "Mouse input")
        self.kalman_value = self._make_status_indicator(system_layout, "Adaptive Kalman filter")
        self.context_value = self._make_status_indicator(system_layout, "Interaction context")
        self.ml_summary = QLabel("ML model: Not configured · Context source: motion-feature fallback", overview)
        self.ml_summary.setObjectName("mlAvailabilitySummary")
        self.ml_summary.setWordWrap(True)

        profile_section = QWidget(overview)
        self.profile_section = profile_section
        profile_row = QHBoxLayout(profile_section)
        profile_row.setContentsMargins(2, 4, 2, 4)
        profile_copy = QVBoxLayout()
        profile_copy.setSpacing(2)
        profile_heading = QLabel("PROFILE", profile_section)
        profile_heading.setObjectName("eyebrow")
        self.profile_value = QLabel("No profile selected", profile_section)
        self.profile_value.setObjectName("profileName")
        profile_copy.addWidget(profile_heading)
        profile_copy.addWidget(self.profile_value)
        profile_row.addLayout(profile_copy)
        profile_row.addStretch(1)
        self.profiles_button = QPushButton("View profiles", overview)
        self.profiles_button.setObjectName("secondaryAction")
        self.profiles_button.clicked.connect(self.profilesRequested.emit)
        profile_row.addWidget(self.profiles_button)

        actions = QHBoxLayout()
        self.diagnostics_button = QPushButton("Diagnostics", overview)
        self.diagnostics_button.setObjectName("textAction")
        self.diagnostics_button.clicked.connect(self.diagnosticsRequested.emit)
        actions.addWidget(self.diagnostics_button)
        actions.addStretch(1)
        self.bypass_button = QPushButton("Emergency bypass", overview)
        self.bypass_button.setObjectName("emergencyBypass")
        self.bypass_button.setAccessibleName("Immediately stop filtering and pass through raw mouse input")
        self.bypass_button.clicked.connect(self.bypassRequested.emit)
        actions.addWidget(self.bypass_button)

        layout.addLayout(header)
        layout.addWidget(status_card)
        layout.addWidget(system_status)
        layout.addWidget(self.ml_summary)
        separator = QFrame(overview)
        separator.setObjectName("overviewSeparator")
        separator.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(separator)
        layout.addWidget(profile_section)
        layout.addLayout(actions)
        layout.addStretch(1)

        self.overview_scroll = QScrollArea(self.tabs)
        self.overview_scroll.setObjectName("overviewScroll")
        self.overview_scroll.setWidgetResizable(True)
        self.overview_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.overview_scroll.setWidget(overview)
        self.overview_content = overview
        self.tabs.addTab(self.overview_scroll, "Overview")
        body_layout.addWidget(self.tabs)
        self.setCentralWidget(body)
        self.set_runtime_snapshot(self._snapshot)

    @staticmethod
    def _make_status_indicator(layout: QHBoxLayout, title: str) -> QLabel:
        item = QWidget()
        item.setObjectName("systemStatusItem")
        item_layout = QVBoxLayout(item)
        item_layout.setContentsMargins(8, 6, 12, 6)
        item_layout.setSpacing(3)
        heading = QHBoxLayout()
        heading.setSpacing(7)
        dot = QLabel("●", item)
        dot.setObjectName("statusDot")
        dot.setProperty("indicatorState", "unavailable")
        label = QLabel(title, item)
        label.setObjectName("systemStatusLabel")
        label.setWordWrap(True)
        label.setMinimumWidth(0)
        value = QLabel("Unavailable", item)
        value.setObjectName("systemStatusValue")
        value.setAccessibleName(title)
        heading.addWidget(dot, 0, Qt.AlignmentFlag.AlignTop)
        heading.addWidget(label, 1)
        item_layout.addLayout(heading)
        item_layout.addWidget(value)
        layout.addWidget(item, 1)
        item.setMinimumWidth(0)
        value._indicator_dot = dot
        return value

    @staticmethod
    def _set_indicator(value: QLabel, text: str, state: str) -> None:
        value.setText(text)
        dot = value._indicator_dot
        dot.setProperty("indicatorState", state)
        dot.style().unpolish(dot)
        dot.style().polish(dot)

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
            self.profile_value.setText("Default profile")
        elif profile_id:
            self.profile_value.setText(profile_id)

    def set_runtime_diagnostics(self, diagnostics) -> None:
        if diagnostics is None:
            if self._snapshot.status == RuntimeStatus.OFF:
                self._set_indicator(self.mouse_input_value, "Off", "off")
                self._set_indicator(self.kalman_value, "Off", "off")
                self._set_indicator(self.context_value, "Off", "off")
            elif self._snapshot.status in {RuntimeStatus.BYPASS, RuntimeStatus.ERROR}:
                self._set_indicator(self.mouse_input_value, "Unavailable", "unavailable")
                self._set_indicator(self.kalman_value, "Paused", "error")
                self._set_indicator(self.context_value, "Unavailable", "unavailable")
            else:
                self._set_indicator(self.mouse_input_value, "Unavailable", "unavailable")
                self._set_indicator(self.kalman_value, "Unavailable", "unavailable")
                self._set_indicator(self.context_value, "Unavailable", "unavailable")
            return
        started = getattr(diagnostics, "started", None)
        hook = getattr(diagnostics, "input_alive", None)
        enabled = getattr(diagnostics, "enabled", None)
        pipeline = getattr(self, "_runtime_pipeline", None)
        context = getattr(pipeline, "last_context_status", None)
        if hook is True and started:
            self._set_indicator(self.mouse_input_value, "Ready", "ready")
        elif hook is False:
            self._set_indicator(self.mouse_input_value, "Stopped", "error")
        elif self._snapshot.status == RuntimeStatus.OFF:
            self._set_indicator(self.mouse_input_value, "Off", "off")
        else:
            self._set_indicator(self.mouse_input_value, "Unavailable", "unavailable")

        if enabled is True:
            self._set_indicator(self.kalman_value, "Active", "ready")
        elif self._snapshot.status in {RuntimeStatus.BYPASS, RuntimeStatus.ERROR}:
            self._set_indicator(self.kalman_value, "Paused", "error")
        elif enabled is False or self._snapshot.status == RuntimeStatus.OFF:
            self._set_indicator(self.kalman_value, "Off", "off")
        else:
            self._set_indicator(self.kalman_value, "Unavailable", "unavailable")
        if self._snapshot.status == RuntimeStatus.OFF:
            self._set_indicator(self.context_value, "Off", "off")
        elif pipeline is None or not hasattr(pipeline, "last_context_status"):
            self._set_indicator(self.context_value, "Unavailable", "unavailable")
        elif context in {"missing", "expired", "invalid", None}:
            self._set_indicator(self.context_value, "Motion fallback", "fallback")
        else:
            source = getattr(pipeline, "last_context_source", "unavailable")
            self._set_indicator(self.context_value, source.title(), "ready")

    def set_runtime_pipeline(self, pipeline) -> None:
        self._runtime_pipeline = pipeline

    def set_ml_status(self, status: str, context_source: str = "motion-feature fallback") -> None:
        display = {
            "not_configured": "Not configured",
            "not_available": "Unavailable",
            "downloading": "Downloading",
            "verifying": "Verifying",
            "loading": "Loading",
            "ready": "Ready",
            "verification_failed": "Verification failed",
            "error": "Setup error",
        }.get(status, "Unavailable")
        self.ml_summary.setText(f"ML model: {display} · Context source: {context_source}")

    def _toggle(self) -> None:
        if self._snapshot.status == RuntimeStatus.ON:
            self.deactivateRequested.emit()
        elif self._snapshot.status != RuntimeStatus.STARTING:
            self.activateRequested.emit()

    def set_runtime_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        _StatusView.set_runtime_snapshot(self, snapshot)
        if snapshot.status == RuntimeStatus.ERROR and snapshot.recovery_required:
            self.status_value.setText("RECOVERY REQUIRED")
            self.status_value.setProperty("runtimeState", "recovery")
            self.status_detail.setText("Review mouse and button state before acknowledging and retrying.")
        else:
            self.status_detail.setText({
                RuntimeStatus.OFF: "Cursor input passes through unchanged.",
                RuntimeStatus.STARTING: "Starting stabilization…",
                RuntimeStatus.ON: "Context-aware stabilization is active.",
                RuntimeStatus.BYPASS: "Filtering paused; raw cursor movement continues.",
                RuntimeStatus.ERROR: "A runtime error stopped stabilization. See Diagnostics.",
            }[snapshot.status])
        self.status_value.style().unpolish(self.status_value)
        self.status_value.style().polish(self.status_value)
        self.status_card.setProperty("runtimeState", "recovery" if snapshot.recovery_required else snapshot.status.value)
        self.status_card.style().unpolish(self.status_card)
        self.status_card.style().polish(self.status_card)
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
        self.toggle_button.setProperty("runtimeState", "recovery" if snapshot.recovery_required else snapshot.status.value)
        self.toggle_button.style().unpolish(self.toggle_button)
        self.toggle_button.style().polish(self.toggle_button)

    def closeEvent(self, event) -> None:
        if getattr(self, "minimize_to_tray", True):
            event.ignore()
            self.hide()
            return
        super().closeEvent(event)
