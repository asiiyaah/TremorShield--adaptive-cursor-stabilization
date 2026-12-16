"""Editable, validated preferences for the desktop application."""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QGroupBox,
    QScrollArea,
    QSizePolicy,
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
        root.setSpacing(10)

        title = QLabel("Settings", self)
        title.setObjectName("brandTitle")
        intro = QLabel(
            "Set application preferences. Cursor stabilization continues to use automatic, context-aware filtering.",
            self,
        )
        intro.setWordWrap(True)
        intro.setObjectName("mutedText")

        self.scroll_area = QScrollArea(self)
        self.scroll_area.setObjectName("settingsScrollArea")
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        content = QWidget()
        content.setObjectName("settingsSections")
        content.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        sections = QVBoxLayout(content)
        sections.setContentsMargins(2, 4, 12, 8)
        sections.setSpacing(14)

        behavior_group = QGroupBox("Application behavior", content)
        behavior_layout = self._section_layout(behavior_group)
        self.start_with_windows = QCheckBox("Run TREMORSHIELD when I sign in", behavior_group)
        self.start_with_windows.setEnabled(self.windows_startup_available)
        self.start_with_windows.setAccessibleName("Start TREMORSHIELD with Windows")
        self.start_with_windows.setToolTip("Starts the app for this Windows user. Stabilization itself remains OFF.")
        behavior_layout.addWidget(self.start_with_windows)
        self.startup_note = QLabel(
            "Uses this user's Windows Run key; no administrator rights are requested."
            if self.windows_startup_available
            else "Available only in the Windows desktop build.",
            behavior_group,
        )
        self.startup_note.setWordWrap(True)
        self.startup_note.setObjectName("mutedText")
        behavior_layout.addWidget(self.startup_note)

        self.minimize_to_tray = QCheckBox("Hide the dashboard to the tray when closed", behavior_group)
        self.minimize_to_tray.setToolTip("The app remains available from its system tray icon.")
        behavior_layout.addWidget(self.minimize_to_tray)

        stabilization_group = QGroupBox("Automatic stabilization preferences", content)
        stabilization_layout = self._section_layout(stabilization_group)
        filtering_info = QLabel(
            "TREMORSHIELD selects its context-aware adaptive filter automatically whenever stabilization is on.",
            stabilization_group,
        )
        filtering_info.setWordWrap(True)
        filtering_info.setObjectName("mutedText")
        stabilization_layout.addWidget(filtering_info)

        strength_label = QLabel("Smoothing preference", stabilization_group)
        strength_label.setObjectName("settingsFieldLabel")
        stabilization_layout.addWidget(strength_label)

        strength_container = QWidget(stabilization_group)
        strength_layout = QHBoxLayout(strength_container)
        strength_layout.setContentsMargins(0, 2, 0, 2)
        strength_layout.setSpacing(12)
        self.filter_strength = QSlider(Qt.Orientation.Horizontal, strength_container)
        self.filter_strength.setRange(0, 100)
        self.filter_strength.setAccessibleName("Smoothing preference")
        self.filter_strength.setToolTip(
            "Lower values favor responsiveness; higher values favor smoothing. "
            "This is not a percentage of tremor reduction."
        )
        self.filter_strength.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.strength_value = QLabel("Balanced", strength_container)
        self.strength_value.setMinimumWidth(112)
        self.strength_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.filter_strength.valueChanged.connect(self._update_strength_label)
        strength_layout.addWidget(self.filter_strength, 1)
        strength_layout.addWidget(self.strength_value)
        stabilization_layout.addWidget(strength_container)

        strength_note = QLabel(
            "Changes bounded process and measurement noise for the next stabilization session. "
            "It does not report a measured tremor-reduction percentage.",
            stabilization_group,
        )
        strength_note.setWordWrap(True)
        strength_note.setObjectName("mutedText")
        stabilization_layout.addWidget(strength_note)

        storage_group = QGroupBox("Storage and profile location", content)
        storage_layout = self._section_layout(storage_group)
        storage_label = QLabel("Calibration profile folder", storage_group)
        storage_label.setObjectName("settingsFieldLabel")
        storage_layout.addWidget(storage_label)
        self.profile_directory = QLineEdit(storage_group)
        self.profile_directory.setAccessibleName("Calibration profile directory")
        self.profile_directory.setToolTip("Folder used for saved calibration profiles.")
        browse = QPushButton("Browse…", storage_group)
        browse.setToolTip("Choose the folder where calibration profiles are stored.")
        browse.clicked.connect(self._browse_profile_directory)
        path_row = QWidget(storage_group)
        path_layout = QHBoxLayout(path_row)
        path_layout.setContentsMargins(0, 0, 0, 0)
        path_layout.setSpacing(8)
        path_layout.addWidget(self.profile_directory, 1)
        path_layout.addWidget(browse)
        storage_layout.addWidget(path_row)
        storage_note = QLabel(
            "Changing this location affects where future profile reads and saves occur.", storage_group
        )
        storage_note.setWordWrap(True)
        storage_note.setObjectName("mutedText")
        storage_layout.addWidget(storage_note)

        diagnostics_group = QGroupBox("Diagnostics and logging", content)
        diagnostics_layout = self._section_layout(diagnostics_group)
        self.notifications_enabled = QCheckBox("Show runtime error notifications", diagnostics_group)
        self.notifications_enabled.setToolTip("Shows a desktop notification when the runtime reports an error.")
        diagnostics_layout.addWidget(self.notifications_enabled)
        log_label = QLabel("Application log detail", diagnostics_group)
        log_label.setObjectName("settingsFieldLabel")
        diagnostics_layout.addWidget(log_label)
        self.log_level = QComboBox(diagnostics_group)
        self.log_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.log_level.setToolTip("Controls the detail recorded in the local application log.")
        self.log_level.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        diagnostics_layout.addWidget(self.log_level)
        logging_note = QLabel(
            "The Diagnostics page shows live input, worker, filter and queue health. "
            "Application logs do not record mouse coordinates.",
            diagnostics_group,
        )
        logging_note.setWordWrap(True)
        logging_note.setObjectName("mutedText")
        diagnostics_layout.addWidget(logging_note)

        ml_group = QGroupBox("Machine learning context setup", content)
        ml_layout = self._section_layout(ml_group)
        self.ml_status = QLabel("Model not configured", ml_group)
        self.ml_status.setObjectName("modelLifecycleStatus")
        self.ml_message = QLabel(
            "ML context detection is not active. Motion-feature context fallback remains in use.",
            ml_group,
        )
        self.ml_message.setWordWrap(True)
        self.ml_message.setObjectName("mutedText")
        self.ml_installation = QLabel(
            "Model installation will be available in a future update.", ml_group
        )
        self.ml_installation.setObjectName("mutedText")
        self.shortcut_info = QLabel(
            "Keyboard shortcuts\nCtrl + Alt + S: Turn stabilization ON\n"
            "Ctrl + Alt + D: Turn stabilization OFF",
            ml_group,
        )
        self.shortcut_info.setObjectName("mutedText")
        ml_layout.addWidget(self.ml_status)
        ml_layout.addWidget(self.ml_message)
        ml_layout.addWidget(self.ml_installation)
        ml_layout.addWidget(self.shortcut_info)

        for group in (behavior_group, stabilization_group, ml_group, storage_group, diagnostics_group):
            group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
            sections.addWidget(group)
        sections.addStretch(1)
        self.scroll_area.setWidget(content)

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 0, 0, 0)
        actions.addStretch(1)
        self.defaults_button = QPushButton("Restore defaults", self)
        self.defaults_button.setToolTip("Restore the safe default preferences; this does not turn stabilization on.")
        self.defaults_button.clicked.connect(self.restore_defaults)
        self.save_button = QPushButton("Save settings", self)
        self.save_button.setObjectName("saveSettings")
        self.save_button.setToolTip("Validate and save these preferences for this user.")
        self.save_button.clicked.connect(self.save)
        actions.addWidget(self.defaults_button)
        actions.addWidget(self.save_button)
        self.status = QLabel("", self)
        self.status.setObjectName("settingsStatus")
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(20)

        root.addWidget(title)
        root.addWidget(intro)
        root.addWidget(self.scroll_area, 1)
        root.addLayout(actions)
        root.addWidget(self.status)
        self.set_settings(settings)

    @staticmethod
    def _section_layout(group: QGroupBox) -> QVBoxLayout:
        layout = QVBoxLayout(group)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(8)
        return layout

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

    def set_ml_status(self, status: str, message: str | None = None) -> None:
        labels = {
            "not_configured": "Model not configured",
            "not_available": "Model unavailable",
            "downloading": "Model downloading",
            "verifying": "Verifying model integrity",
            "loading": "Loading model",
            "ready": "Model ready",
            "verification_failed": "Model verification failed",
            "error": "Model setup error",
        }
        self.ml_status.setText(labels.get(status, "Model unavailable"))
        if message:
            self.ml_message.setText(message)

    def candidate(self) -> AppSettings:
        profile_directory = self.profile_directory.text().strip() or None
        return AppSettings(
            start_with_windows=(
                self.start_with_windows.isChecked()
                if self.windows_startup_available
                else self._settings.start_with_windows
            ),
            minimize_to_tray=self.minimize_to_tray.isChecked(),
            notifications_enabled=self.notifications_enabled.isChecked(),
            filter_strength=self.filter_strength.value(),
            profile_directory=profile_directory,
            log_level=self.log_level.currentText(),
            onboarding_completed=self._settings.onboarding_completed,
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
        self.status.setText("Settings saved. The smoothing preference applies the next time stabilization starts.")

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
