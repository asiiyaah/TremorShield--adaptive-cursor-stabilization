"""Editable, validated preferences for the desktop application."""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .settings import AppSettings, FILTER_MODES


_MODE_LABELS = {
    "context_aware": "Context-aware adaptive Kalman",
    "adaptive_kalman": "Adaptive Kalman",
    "kalman": "Standard Kalman",
    "ema": "EMA smoothing",
}


class SettingsWidget(QWidget):
    saveRequested = Signal(object)

    def __init__(self, settings: AppSettings, parent=None, *, windows_startup_available: bool | None = None):
        super().__init__(parent)
        self.setObjectName("settingsPage")
        self.windows_startup_available = (
            sys.platform == "win32" if windows_startup_available is None else windows_startup_available
        )
        self._settings = settings

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(12)
        title = QLabel("Settings", self)
        title.setObjectName("brandTitle")
        intro = QLabel("Changes are validated and saved per user. Runtime filter choices take effect on its next activation.", self)
        intro.setWordWrap(True)

        form = QFormLayout()
        self.start_with_windows = QCheckBox("Run TREMORSHIELD when I sign in", self)
        self.start_with_windows.setEnabled(self.windows_startup_available)
        self.start_with_windows.setAccessibleName("Start TREMORSHIELD with Windows")
        form.addRow("Windows sign-in", self.start_with_windows)
        self.startup_note = QLabel(
            "Uses this user's Windows Run key; no administrator rights are requested."
            if self.windows_startup_available
            else "Available only in the Windows desktop build.", self,
        )
        self.startup_note.setWordWrap(True)
        form.addRow("", self.startup_note)

        self.minimize_to_tray = QCheckBox("Hide the dashboard to the tray when closed", self)
        form.addRow("Window behavior", self.minimize_to_tray)
        self.notifications_enabled = QCheckBox("Show runtime error notifications", self)
        form.addRow("Notifications", self.notifications_enabled)

        self.filter_mode = QComboBox(self)
        self.filter_mode.setAccessibleName("Filtering mode")
        for mode in sorted(FILTER_MODES, key=lambda key: list(_MODE_LABELS).index(key)):
            self.filter_mode.addItem(_MODE_LABELS[mode], mode)
        form.addRow("Filter mode", self.filter_mode)

        strength_container = QWidget(self)
        strength_layout = QHBoxLayout(strength_container)
        strength_layout.setContentsMargins(0, 0, 0, 0)
        self.filter_strength = QSlider(self)
        self.filter_strength.setOrientation(Qt.Orientation.Horizontal)
        self.filter_strength.setRange(0, 100)
        self.filter_strength.setAccessibleName("Filtering strength")
        self.strength_value = QLabel("50", strength_container)
        self.filter_strength.valueChanged.connect(lambda value: self.strength_value.setText(str(value)))
        strength_layout.addWidget(self.filter_strength, 1)
        strength_layout.addWidget(self.strength_value)
        form.addRow("Filtering strength", strength_container)

        self.profile_directory = QLineEdit(self)
        self.profile_directory.setAccessibleName("Calibration profile directory")
        browse = QPushButton("Browse…", self)
        browse.clicked.connect(self._browse_profile_directory)
        path_row = QWidget(self)
        path_layout = QHBoxLayout(path_row)
        path_layout.setContentsMargins(0, 0, 0, 0)
        path_layout.addWidget(self.profile_directory, 1)
        path_layout.addWidget(browse)
        form.addRow("Profile storage folder", path_row)

        self.log_level = QComboBox(self)
        self.log_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        form.addRow("Log level", self.log_level)

        actions = QHBoxLayout()
        self.save_button = QPushButton("Save settings", self)
        self.save_button.setObjectName("saveSettings")
        self.save_button.clicked.connect(self.save)
        self.defaults_button = QPushButton("Restore defaults", self)
        self.defaults_button.clicked.connect(self.restore_defaults)
        actions.addWidget(self.save_button)
        actions.addWidget(self.defaults_button)
        self.status = QLabel("", self)
        self.status.setObjectName("settingsStatus")
        self.status.setWordWrap(True)

        root.addWidget(title)
        root.addWidget(intro)
        root.addLayout(form)
        root.addLayout(actions)
        root.addWidget(self.status)
        root.addStretch(1)
        self.set_settings(settings)

    def set_settings(self, settings: AppSettings) -> None:
        if not isinstance(settings, AppSettings):
            raise TypeError("settings must be AppSettings.")
        self._settings = settings
        self.start_with_windows.setChecked(settings.start_with_windows)
        self.minimize_to_tray.setChecked(settings.minimize_to_tray)
        self.notifications_enabled.setChecked(settings.notifications_enabled)
        index = self.filter_mode.findData(settings.filter_mode)
        self.filter_mode.setCurrentIndex(index if index >= 0 else 0)
        self.filter_strength.setValue(settings.filter_strength)
        self.profile_directory.setText(settings.profile_directory or "")
        self.log_level.setCurrentText(settings.log_level)

    def candidate(self) -> AppSettings:
        profile_directory = self.profile_directory.text().strip() or None
        return AppSettings(
            start_with_windows=self.start_with_windows.isChecked() if self.windows_startup_available else self._settings.start_with_windows,
            minimize_to_tray=self.minimize_to_tray.isChecked(),
            notifications_enabled=self.notifications_enabled.isChecked(),
            filter_mode=self.filter_mode.currentData(),
            filter_strength=self.filter_strength.value(),
            profile_directory=profile_directory,
            log_level=self.log_level.currentText(),
        )

    def save(self) -> None:
        try:
            settings = self.candidate()
        except (TypeError, ValueError) as exc:
            self.status.setText(f"Settings are invalid: {exc}")
            return
        self.save_button.setEnabled(False)
        self.status.setText("Saving…")
        self.saveRequested.emit(settings)

    def save_completed(self, settings: AppSettings, error: str | None = None) -> None:
        self.save_button.setEnabled(True)
        if error:
            self.status.setText(f"Settings were not saved: {error}")
            return
        self.set_settings(settings)
        self.status.setText("Settings saved. Filter mode and strength apply the next time stabilization starts.")

    def restore_defaults(self) -> None:
        answer = QMessageBox.question(
            self,
            "Restore default settings?",
            "Replace the current settings with safe defaults?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer == QMessageBox.StandardButton.Yes:
            defaults = AppSettings()
            if not self.windows_startup_available:
                defaults = AppSettings(start_with_windows=self._settings.start_with_windows)
            self.set_settings(defaults)

    def _browse_profile_directory(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self, "Choose calibration profile folder", self.profile_directory.text().strip()
        )
        if selected:
            self.profile_directory.setText(selected)

