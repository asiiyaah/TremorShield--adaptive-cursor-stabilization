"""Qt system-tray controller and state-aware quick panel."""

from __future__ import annotations

from PySide6.QtCore import QObject, QPoint, Qt, Signal
from PySide6.QtGui import QAction, QColor, QCursor, QIcon, QPainter, QPen
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from .runtime_controller import RuntimeSnapshot, RuntimeStatus
from .resources import resource_path
from .widgets import CompactControlPanel


_STATE_COLORS = {
    RuntimeStatus.OFF: QColor("#738094"),
    RuntimeStatus.STARTING: QColor("#e6a23c"),
    RuntimeStatus.ON: QColor("#2caf77"),
    RuntimeStatus.BYPASS: QColor("#e6a23c"),
    RuntimeStatus.ERROR: QColor("#d84c5a"),
}


def make_status_icon(status: RuntimeStatus) -> QIcon:
    """Use the approved cursor brand icon with a state-color badge."""
    brand_icon = QIcon(str(resource_path("assets/tremorshield.svg")))
    status_icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64):
        pixmap = brand_icon.pixmap(size, size)
        if pixmap.isNull():
            continue
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        badge_size = max(4, round(size * 0.30))
        border_size = max(1, round(size * 0.05))
        painter.setPen(QPen(QColor("#122034"), border_size))
        painter.setBrush(_STATE_COLORS[status])
        painter.drawEllipse(size - badge_size - 1, 1, badge_size, badge_size)
        painter.end()
        status_icon.addPixmap(pixmap)
    return status_icon


class SystemTrayController(QObject):
    activateRequested = Signal()
    deactivateRequested = Signal()
    bypassRequested = Signal()
    dashboardRequested = Signal()
    calibrationRequested = Signal()
    profilesRequested = Signal()
    settingsRequested = Signal()
    diagnosticsRequested = Signal()
    aboutRequested = Signal()
    exitRequested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tray_icon = QSystemTrayIcon(make_status_icon(RuntimeStatus.OFF), self)
        self.tray_icon.setObjectName("tremorshieldTrayIcon")
        self.tray_icon.activated.connect(self._on_activated)

        self.menu = QMenu()
        self.activate_action = QAction("Turn Stabilization On", self.menu)
        self.activate_action.setObjectName("trayActivate")
        self.deactivate_action = QAction("Turn Stabilization Off", self.menu)
        self.deactivate_action.setObjectName("trayDeactivate")
        self.bypass_action = QAction("Emergency Bypass", self.menu)
        self.bypass_action.setObjectName("trayBypass")
        self.dashboard_action = QAction("Open Dashboard", self.menu)
        self.dashboard_action.setObjectName("trayDashboard")
        self.calibration_action = QAction("Calibration", self.menu)
        self.calibration_action.setObjectName("trayCalibration")
        self.profiles_action = QAction("Manage Profiles", self.menu)
        self.profiles_action.setObjectName("trayProfiles")
        self.settings_action = QAction("Settings", self.menu)
        self.settings_action.setObjectName("traySettings")
        self.diagnostics_action = QAction("Diagnostics", self.menu)
        self.diagnostics_action.setObjectName("trayDiagnostics")
        self.about_action = QAction("About TREMORSHIELD", self.menu)
        self.about_action.setObjectName("trayAbout")
        self.exit_action = QAction("Exit TREMORSHIELD", self.menu)
        self.exit_action.setObjectName("trayExit")
        self.menu.addAction(self.activate_action)
        self.menu.addAction(self.deactivate_action)
        self.menu.addAction(self.bypass_action)
        self.menu.addSeparator()
        self.menu.addAction(self.dashboard_action)
        self.menu.addAction(self.calibration_action)
        self.menu.addAction(self.profiles_action)
        self.menu.addAction(self.settings_action)
        self.menu.addAction(self.diagnostics_action)
        self.menu.addAction(self.about_action)
        self.menu.addSeparator()
        self.menu.addAction(self.exit_action)
        self.tray_icon.setContextMenu(self.menu)

        self.panel = CompactControlPanel()
        self.panel.activateRequested.connect(self.activateRequested)
        self.panel.deactivateRequested.connect(self.deactivateRequested)
        self.panel.bypassRequested.connect(self.bypassRequested)
        self.panel.dashboardRequested.connect(self.dashboardRequested)
        self.activate_action.triggered.connect(self.activateRequested)
        self.deactivate_action.triggered.connect(self.deactivateRequested)
        self.bypass_action.triggered.connect(self.bypassRequested)
        self.dashboard_action.triggered.connect(self.dashboardRequested)
        self.calibration_action.triggered.connect(self.calibrationRequested)
        self.profiles_action.triggered.connect(self.profilesRequested)
        self.settings_action.triggered.connect(self.settingsRequested)
        self.diagnostics_action.triggered.connect(self.diagnosticsRequested)
        self.about_action.triggered.connect(self.aboutRequested)
        self.exit_action.triggered.connect(self.exitRequested)
        self.set_runtime_snapshot(RuntimeSnapshot(RuntimeStatus.OFF))

    @property
    def is_available(self) -> bool:
        return QSystemTrayIcon.isSystemTrayAvailable()

    def show(self) -> None:
        self.tray_icon.show()

    def hide(self) -> None:
        self.panel.hide()
        self.tray_icon.hide()

    def open_panel(self) -> None:
        point = QCursor.pos()
        self.panel.adjustSize()
        screen = self.panel.screenAt(point) or self.panel.screen()
        if screen is not None:
            rect = screen.availableGeometry()
            x = min(max(rect.left(), point.x() - self.panel.width()), rect.right() - self.panel.width())
            y = min(max(rect.top(), point.y() - self.panel.height()), rect.bottom() - self.panel.height())
            self.panel.move(QPoint(x, y))
        else:
            self.panel.move(point)
        self.panel.show()
        self.panel.raise_()
        self.panel.activateWindow()

    def set_runtime_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        label = snapshot.status.value.upper()
        detail = f" — {snapshot.detail}" if snapshot.detail else ""
        self.tray_icon.setToolTip(f"TREMORSHIELD — {label}{detail}"[:127])
        self.tray_icon.setIcon(make_status_icon(snapshot.status))
        self.activate_action.setText(
            "Acknowledge output recovery and retry"
            if snapshot.recovery_required
            else "Turn stabilization on"
        )
        self.activate_action.setEnabled(snapshot.status not in {RuntimeStatus.ON, RuntimeStatus.STARTING})
        self.deactivate_action.setEnabled(snapshot.status == RuntimeStatus.ON)
        # Bypass remains available while STARTING, ON and ERROR.
        self.bypass_action.setEnabled(True)
        self.panel.set_runtime_snapshot(snapshot)

    def _on_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.open_panel()
        elif reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.dashboardRequested.emit()
