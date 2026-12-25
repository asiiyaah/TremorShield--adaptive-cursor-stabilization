"""Editable, validated preferences for the desktop application."""

from __future__ import annotations

import sys

from PySide6.QtCore import Qt, Signal, QPointF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QStyle, QStyleOptionButton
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


class AccessibleCheckBox(QCheckBox):
    """Keep the checked state visible independently of its color."""

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.isChecked():
            return
        option = QStyleOptionButton()
        self.initStyleOption(option)
        rect = self.style().subElementRect(QStyle.SubElement.SE_CheckBoxIndicator, option, self)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#0D2024"), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        x, y = rect.center().x(), rect.center().y()
        painter.drawLine(QPointF(x - 5, y), QPointF(x - 1, y + 4))
        painter.drawLine(QPointF(x - 1, y + 4), QPointF(x + 6, y - 5))


class SettingsWidget(QWidget):
    saveRequested = Signal(object)

    def __init__(self, settings: AppSettings, parent=None, *, windows_startup_available: bool | None = None, developer_mode: bool = False):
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
        title.setObjectName("pageTitle")
        intro = QLabel(
            "Manage how TREMORSHIELD works for you.",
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

        behavior_group = self._section("General", content)
        behavior_layout = self._section_layout(behavior_group)
        self.start_with_windows = AccessibleCheckBox("Run TREMORSHIELD when I sign in", behavior_group)
        self.start_with_windows.setEnabled(self.windows_startup_available)
        self.start_with_windows.setAccessibleName("Start TREMORSHIELD with Windows")
        self.start_with_windows.setToolTip("Starts the app for this Windows user. Stabilization itself remains OFF.")
        behavior_layout.addWidget(self.start_with_windows)
        self.startup_note = QLabel("Available only on Windows.", behavior_group)
        self.startup_note.setObjectName("mutedText")
        self.startup_note.setVisible(not self.windows_startup_available)
        behavior_layout.addWidget(self.startup_note)

        self.minimize_to_tray = AccessibleCheckBox("Hide the dashboard to the tray when closed", behavior_group)
        self.minimize_to_tray.setToolTip("The app remains available from its system tray icon.")
        behavior_layout.addWidget(self.minimize_to_tray)

        stabilization_group = self._section("Smoothing strength", content)
        self.stabilization_group = stabilization_group
        stabilization_group.setParent(None)
        stabilization_group.hide()
        stabilization_layout = self._section_layout(stabilization_group)
        self.stabilization_layout = stabilization_layout
        strength_label = QLabel("Choose how responsive or smooth cursor movement feels.", stabilization_group)
        strength_label.setObjectName("mutedText")
        strength_label.setWordWrap(True)
        stabilization_layout.addWidget(strength_label)

        self.filter_strength = QSlider(Qt.Orientation.Horizontal, stabilization_group)
        self.filter_strength.setRange(0, 100)
        self.filter_strength.setAccessibleName("Smoothing strength")
        self.filter_strength.setToolTip("Use the arrow keys to adjust smoothing.")
        self.filter_strength.valueChanged.connect(self._update_strength_label)
        slider_row = QHBoxLayout()
        slider_row.addStretch(1)
        self.filter_strength.setMinimumWidth(180)
        self.filter_strength.setMaximumWidth(480)
        slider_row.addWidget(self.filter_strength, 4)
        slider_row.addStretch(1)
        stabilization_layout.addLayout(slider_row)
        markers = QHBoxLayout()
        markers.addWidget(QLabel("Light", stabilization_group))
        self.strength_value = QLabel("Balanced", stabilization_group)
        markers.addWidget(self.strength_value, 1, Qt.AlignmentFlag.AlignCenter)
        markers.addWidget(QLabel("Strong", stabilization_group))
        stabilization_layout.addLayout(markers)

        strength_note = QLabel(
            "Changes take effect the next time stabilization starts.",
            stabilization_group,
        )
        self.strength_note = strength_note
        strength_note.setWordWrap(True)
        strength_note.setObjectName("mutedText")
        stabilization_layout.addWidget(strength_note)

        storage_group = self._section("Profile storage", content)
        storage_layout = self._section_layout(storage_group)
        storage_label = QLabel("Saved profile folder", storage_group)
        storage_label.setObjectName("settingsFieldLabel")
        storage_layout.addWidget(storage_label)
        self.profile_directory = QLineEdit(storage_group)
        self.profile_directory.setAccessibleName("Saved profile directory")
        self.profile_directory.setToolTip("Folder used for saved profiles.")
        browse = QPushButton("Browse…", storage_group)
        browse.setToolTip("Choose the folder where saved profiles are stored.")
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

        diagnostics_group = self._section("Notifications", content)
        diagnostics_layout = self._section_layout(diagnostics_group)
        self.notifications_enabled = AccessibleCheckBox("Show runtime error notifications", diagnostics_group)
        self.notifications_enabled.setToolTip("Shows a desktop notification when the runtime reports an error.")
        diagnostics_layout.addWidget(self.notifications_enabled)
        log_label = QLabel("Application log detail", diagnostics_group)
        log_label.setObjectName("settingsFieldLabel")
        log_label.setVisible(developer_mode)
        diagnostics_layout.addWidget(log_label)
        self.log_level = QComboBox(diagnostics_group)
        self.log_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.log_level.setToolTip("Controls the detail recorded in the local application log.")
        self.log_level.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.log_level.setVisible(developer_mode)
        diagnostics_layout.addWidget(self.log_level)
        logging_note = QLabel(
            "The Diagnostics page shows live input, worker, filter and queue health. "
            "Application logs do not record mouse coordinates.",
            diagnostics_group,
        )
        logging_note.setWordWrap(True)
        logging_note.setObjectName("mutedText")
        logging_note.setVisible(developer_mode)
        diagnostics_layout.addWidget(logging_note)

        self.profile_section = self._section("Preferences", content)
        self.profile_layout = self._section_layout(self.profile_section)
        for group in (behavior_group, diagnostics_group, self.profile_section):
            group.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
            sections.addWidget(group)
        self.advanced_button = QPushButton("Advanced", content)
        self.advanced_button.setCheckable(True)
        sections.addWidget(self.advanced_button, 0, Qt.AlignmentFlag.AlignLeft)
        sections.addWidget(storage_group)
        storage_group.hide()
        self.advanced_button.toggled.connect(storage_group.setVisible)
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
    def _section(title, parent):
        group = QFrame(parent)
        group.setObjectName("surfaceCard")
        group.setProperty("sectionTitle", title)
        return group

    @staticmethod
    def _section_layout(group) -> QVBoxLayout:
        layout = QVBoxLayout(group)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(10)
        title = QLabel(group.property("sectionTitle"), group)
        title.setObjectName("cardTitle")
        layout.addWidget(title)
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

    def set_profiles_widget(self, widget):
        self.profile_layout.addWidget(widget)

    def show_profiles(self, widget):
        self.scroll_area.ensureWidgetVisible(self.profile_section)
        widget.profile_list.setFocus()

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
            "Light" if value < 34 else "Strong" if value > 66 else "Balanced"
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
            saved = self._settings
            self.set_settings(defaults)
            self._settings = saved

    def _browse_profile_directory(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self, "Choose saved profile folder", self.profile_directory.text().strip()
        )
        if selected:
            self.profile_directory.setText(selected)
