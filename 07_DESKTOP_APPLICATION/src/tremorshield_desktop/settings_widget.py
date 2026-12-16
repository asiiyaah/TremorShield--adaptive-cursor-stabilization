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
    QGroupBox,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from .settings import AppSettings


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
        intro = QLabel(
            "Filtering adjusts automatically to movement and available context. "
            "Changes are validated and saved per user.", self
        )
        intro.setWordWrap(True)

        behavior_group = QGroupBox("Application behavior", self)
        behavior_form = QFormLayout(behavior_group)
        self.start_with_windows = QCheckBox("Run TREMORSHIELD when I sign in", self)
        self.start_with_windows.setEnabled(self.windows_startup_available)
        self.start_with_windows.setAccessibleName("Start TREMORSHIELD with Windows")
        behavior_form.addRow("Windows sign-in", self.start_with_windows)
        self.startup_note = QLabel(
            "Uses this user's Windows Run key; no administrator rights are requested."
            if self.windows_startup_available
            else "Available only in the Windows desktop build.", self,
        )
        self.startup_note.setWordWrap(True)
        behavior_form.addRow("", self.startup_note)

        self.minimize_to_tray = QCheckBox("Hide the dashboard to the tray when closed", self)
        behavior_form.addRow("Window behavior", self.minimize_to_tray)
        self.notifications_enabled = QCheckBox("Show runtime error notifications", self)
        behavior_form.addRow("Notifications", self.notifications_enabled)

        stabilization_group = QGroupBox("Stabilization preferences", self)
        stabilization_form = QFormLayout(stabilization_group)

        filtering_info = QLabel(
            "Automatic context-aware adaptive filtering is used whenever stabilization is on.", self
        )
        filtering_info.setWordWrap(True)
        stabilization_form.addRow("Filtering mode", filtering_info)

        strength_container = QWidget(self)
        strength_layout = QHBoxLayout(strength_container)
        strength_layout.setContentsMargins(0, 0, 0, 0)
        self.filter_strength = QSlider(self)
        self.filter_strength.setOrientation(Qt.Orientation.Horizontal)
        self.filter_strength.setRange(0, 100)
        self.filter_strength.setAccessibleName("Smoothing preference")
        self.filter_strength.setToolTip(
            "Lower values favor responsiveness; higher values favor smoothing. "
            "This preference is not a percentage of tremor reduction."
        )
        self.strength_value = QLabel("Balanced", strength_container)
        self.filter_strength.valueChanged.connect(self._update_strength_label)
        strength_layout.addWidget(self.filter_strength, 1)
        strength_layout.addWidget(self.strength_value)
        stabilization_form.addRow("Smoothing preference", strength_container)
        strength_note = QLabel(
            "Adjusts the filter's bounded process and measurement noise. "
            "It is a preference, not a measured reduction percentage.", self
        )
        strength_note.setWordWrap(True)
        stabilization_form.addRow("About this control", strength_note)

        storage_group = QGroupBox("Storage", self)
        storage_form = QFormLayout(storage_group)
        self.profile_directory = QLineEdit(self)
        self.profile_directory.setAccessibleName("Calibration profile directory")
        browse = QPushButton("Browse…", self)
        browse.clicked.connect(self._browse_profile_directory)
        path_row = QWidget(self)
        path_layout = QHBoxLayout(path_row)
        path_layout.setContentsMargins(0, 0, 0, 0)
        path_layout.addWidget(self.profile_directory, 1)
        path_layout.addWidget(browse)
        storage_form.addRow("Profile storage folder", path_row)

        advanced_group = QGroupBox("Advanced", self)
        advanced_form = QFormLayout(advanced_group)
        self.log_level = QComboBox(self)
        self.log_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        advanced_form.addRow("Log level", self.log_level)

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
        root.addWidget(behavior_group)
        root.addWidget(stabilization_group)
        root.addWidget(storage_group)
        root.addWidget(advanced_group)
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
        self.filter_strength.setValue(settings.filter_strength)
        self.profile_directory.setText(settings.profile_directory or "")
        self.log_level.setCurrentText(settings.log_level)

    def candidate(self) -> AppSettings:
        profile_directory = self.profile_directory.text().strip() or None
        return AppSettings(
            start_with_windows=self.start_with_windows.isChecked() if self.windows_startup_available else self._settings.start_with_windows,
            minimize_to_tray=self.minimize_to_tray.isChecked(),
            notifications_enabled=self.notifications_enabled.isChecked(),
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
        self.status.setText("Settings saved. Smoothing preference applies the next time stabilization starts.")

    def _update_strength_label(self, value: int) -> None:
        self.strength_value.setText(
            "More responsive" if value < 34 else "Smoother" if value > 66 else "Balanced"
        )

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
