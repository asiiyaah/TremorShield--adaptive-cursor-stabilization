"""Profile browser and explicit apply/reset controls."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .services.calibration_profiles import CalibrationProfileService, ProfileListEntry
from .workers import DesktopTaskResult, DesktopTaskWorker


class ProfilesWidget(QWidget):
    profileChanged = Signal(str, str)
    recalibrationRequested = Signal(str)

    def __init__(self, service: CalibrationProfileService, parent=None, *, confirm_reset=None):
        super().__init__(parent)
        self.service = service
        self.confirm_reset = confirm_reset or self._confirm_reset
        self._entries: dict[str, ProfileListEntry] = {}
        self._worker: DesktopTaskWorker | None = None
        self._loaded_profile_id: str | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(10)
        title = QLabel("Calibration profiles", self)
        title.setObjectName("brandTitle")
        description = QLabel(
            "Profiles contain validated calibration summaries and bounded personalized parameters. "
            "Loading only reads a profile; applying it never turns filtering on.", self,
        )
        description.setWordWrap(True)
        self.profile_list = QListWidget(self)
        self.profile_list.setAccessibleName("Available calibration profiles")
        self.profile_list.currentItemChanged.connect(self._selection_changed)
        self.detail = QLabel("Select Refresh to inspect saved profiles.", self)
        self.detail.setWordWrap(True)
        self.status = QLabel("", self)
        self.status.setObjectName("profileStatus")

        actions = QHBoxLayout()
        self.refresh_button = QPushButton("Refresh", self)
        self.refresh_button.clicked.connect(self.refresh)
        self.load_button = QPushButton("Load selected", self)
        self.load_button.clicked.connect(self.load_selected)
        self.apply_button = QPushButton("Apply loaded profile", self)
        self.apply_button.setEnabled(False)
        self.apply_button.clicked.connect(self.apply_loaded)
        self.recalibrate_button = QPushButton("Recalibrate selected", self)
        self.recalibrate_button.clicked.connect(self.recalibrate_selected)
        self.reset_button = QPushButton("Reset personalization…", self)
        self.reset_button.clicked.connect(self.reset_personalization)
        for button in (self.refresh_button, self.load_button, self.apply_button, self.recalibrate_button, self.reset_button):
            actions.addWidget(button)
        self.load_button.setEnabled(False)
        self.recalibrate_button.setEnabled(False)

        layout.addWidget(title)
        layout.addWidget(description)
        layout.addWidget(self.profile_list, 1)
        layout.addWidget(self.detail)
        layout.addWidget(self.status)
        layout.addLayout(actions)

    @staticmethod
    def _confirm_reset(parent) -> bool:
        answer = QMessageBox.question(
            parent,
            "Reset personalization?",
            "Restore safe default personalization? This does not enable or disable filtering.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def refresh(self) -> None:
        self._run("refresh", self.service.list_profiles)

    def load_selected(self) -> None:
        profile_id = self._selected_id()
        if profile_id is None:
            self.status.setText("Select a profile first.")
            return
        self._run("load", lambda: self.service.load_profile(profile_id))

    def apply_loaded(self) -> None:
        self._run("apply", self.service.apply_loaded_profile)

    def reset_personalization(self) -> None:
        if not self.confirm_reset(self):
            return
        self._run("reset", self.service.reset_personalization)

    def recalibrate_selected(self) -> None:
        profile_id = self._selected_id()
        if profile_id is None:
            self.status.setText("Select a profile first.")
            return
        self.recalibrationRequested.emit(profile_id)

    def _run(self, action: str, operation) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        worker = DesktopTaskWorker(action, operation, self)
        self._worker = worker
        worker.completed.connect(self._on_completed)
        worker.finished.connect(lambda worker=worker: self._release_worker(worker))
        self._set_busy(True)
        worker.start()

    def _on_completed(self, result: DesktopTaskResult) -> None:
        self._set_busy(False)
        if result.error:
            self.status.setText(f"{result.action.title()} failed: {result.error}")
            return
        if result.action == "refresh":
            self._populate(result.value)
            self.status.setText(f"Found {len(result.value)} profile file(s).")
        elif result.action == "load":
            loaded = result.value
            self._loaded_profile_id = loaded.profile.profile_id if loaded.profile is not None and loaded.status == "loaded" else None
            self.apply_button.setEnabled(self._loaded_profile_id is not None)
            self.status.setText(self._status_message(loaded.status, loaded.message))
            self._show_loaded(loaded)
        elif result.action == "apply":
            loaded = self.service.pending_profile
            profile_id = loaded.profile.profile_id if loaded and loaded.profile else ""
            self.status.setText(f"Profile {profile_id!r} applied to the disabled filtering pipeline. Filtering remains unchanged.")
            if profile_id:
                self.profileChanged.emit(profile_id, "applied")
        elif result.action == "reset":
            self._loaded_profile_id = None
            self.apply_button.setEnabled(False)
            self.status.setText("Personalization reset to backend defaults. Filtering was not activated.")
            self.profileChanged.emit("", "reset")

    def _populate(self, entries: tuple[ProfileListEntry, ...]) -> None:
        selected = self._selected_id()
        self._entries = {entry.profile_id: entry for entry in entries}
        self.profile_list.clear()
        for entry in entries:
            profile = entry.loaded.profile
            label = f"{entry.profile_id} — {entry.loaded.status}"
            if profile is not None:
                label += f" — calibrated {profile.last_calibrated_at_utc[:10]}"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, entry.profile_id)
            self.profile_list.addItem(item)
            if entry.profile_id == selected:
                self.profile_list.setCurrentItem(item)
        if self.profile_list.currentItem() is None and self.profile_list.count():
            self.profile_list.setCurrentRow(0)
        if not entries:
            self.detail.setText("No profile JSON files were found in the local profile directory.")

    def _selection_changed(self, current, _previous) -> None:
        if current is None:
            self.apply_button.setEnabled(False)
            self.load_button.setEnabled(self._worker is None)
            self.recalibrate_button.setEnabled(self._worker is None)
            return
        profile_id = current.data(Qt.ItemDataRole.UserRole)
        entry = self._entries.get(profile_id)
        if entry is not None:
            self._show_loaded(entry.loaded)
        self.apply_button.setEnabled(profile_id == self._loaded_profile_id)
        self.load_button.setEnabled(self._worker is None)
        self.recalibrate_button.setEnabled(self._worker is None)

    def _show_loaded(self, loaded) -> None:
        profile = loaded.profile
        if profile is None:
            self.detail.setText(f"Status: {loaded.status}. {loaded.message or ''}")
            return
        pending = self.service.pending_profile
        applied = pending is not None and pending.profile is not None and pending.profile.profile_id == profile.profile_id
        quality = ", ".join(profile.quality_indicators) if profile.quality_indicators else "No quality warnings recorded."
        self.detail.setText(
            f"Profile: {profile.profile_id}\n"
            f"Pipeline selection: {'loaded for the next runtime start' if applied else 'not applied'}\n"
            f"Last calibrated: {profile.last_calibrated_at_utc}\n"
            f"Status: {profile.status.replace('_', ' ')} (load: {loaded.status})\n"
            f"Quality: {quality}\n"
            f"Personalized process noise: {profile.personalized_parameters.process_noise:.3g}\n"
            f"Personalized measurement noise: {profile.personalized_parameters.measurement_noise_px2:.3g} px²\n"
            f"{loaded.message or ''}"
        )

    def _selected_id(self) -> str | None:
        item = self.profile_list.currentItem()
        return None if item is None else item.data(Qt.ItemDataRole.UserRole)

    def _set_busy(self, busy: bool) -> None:
        self.refresh_button.setEnabled(not busy)
        self.load_button.setEnabled(not busy and self._selected_id() is not None)
        self.apply_button.setEnabled(not busy and self._loaded_profile_id is not None)
        self.recalibrate_button.setEnabled(not busy and self._selected_id() is not None)
        self.reset_button.setEnabled(not busy)
        if busy:
            self.status.setText("Working…")

    def _release_worker(self, worker: DesktopTaskWorker) -> None:
        if self._worker is worker:
            self._worker = None
            self._set_busy(False)
        worker.deleteLater()

    @staticmethod
    def _status_message(status: str, message: str | None) -> str:
        descriptions = {
            "loaded": "Profile loaded. Apply is a separate explicit action.",
            "missing": "No profile exists for that ID.",
            "expired": "This profile has expired and must be recalibrated before application.",
            "corrupt": "This profile failed validation and cannot be applied.",
            "recalibration_required": "This profile requires recalibration before application.",
        }
        return message or descriptions.get(status, f"Profile status: {status}.")
