"""Navigable, service-backed calibration workflow."""

from __future__ import annotations

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .runtime_factory import ensure_phase06_importable

ensure_phase06_importable()

from tremorshield_filter.calibration import CalibrationState, CalibrationTask

from .services.calibration_profiles import CalibrationProfileService
from .workers import DesktopTaskResult, DesktopTaskWorker


_TASK_CONTENT = {
    CalibrationTask.BASELINE: (
        "Baseline movement",
        "Move the pointer naturally across a comfortable area. Continue until the sample target is met, then select End task.",
    ),
    CalibrationTask.PRECISION: (
        "Precision movement",
        "Move slowly and deliberately as if selecting a small target. Keep the pointer moving until the sample target is met.",
    ),
    CalibrationTask.GENERAL: (
        "General movement",
        "Make several ordinary pointer movements at a pace that feels typical for you, then select End task.",
    ),
    CalibrationTask.STATIONARY: (
        "Stationary observation",
        "Rest your hand and allow the pointer to remain as still as is comfortable. Small natural movements are expected.",
    ),
}


class CalibrationWidget(QWidget):
    """Calibration prompts and live counts; capture is explicitly user-started."""

    profileSaved = Signal(str)
    openProfilesRequested = Signal()

    def __init__(
        self,
        service: CalibrationProfileService,
        parent=None,
        *,
        confirm_cancel=None,
        confirm_update=None,
    ):
        super().__init__(parent)
        self.service = service
        self.confirm_cancel = confirm_cancel or self._confirm_cancel
        self.confirm_update = confirm_update or self._confirm_update
        self._worker: DesktopTaskWorker | None = None
        self._active_action: str | None = None
        self._last_result = None
        self._current_task: CalibrationTask | None = None
        self._pending_save_profile_id: str | None = None

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(12)
        header = QLabel("Personal calibration", self)
        header.setObjectName("brandTitle")
        description = QLabel(
            "Calibration summarizes movement observed during four guided tasks. "
            "It does not diagnose tremor or enable cursor filtering.", self,
        )
        description.setWordWrap(True)
        self.pages = QStackedWidget(self)
        self.intro_page = QWidget(self.pages)
        intro_layout = QVBoxLayout(self.intro_page)
        intro_layout.addWidget(QLabel(
            "Before you begin\n\nUse the mouse normally during each prompt. "
            "TREMORSHIELD observes movement and passes physical input through unchanged. "
            "You can cancel at any point; unfinished measurements are discarded.",
            self.intro_page,
        ))
        self.start_button = QPushButton("Start calibration", self.intro_page)
        self.start_button.setObjectName("startCalibration")
        self.start_button.clicked.connect(self.start_calibration)
        self.intro_status = QLabel("", self.intro_page)
        self.intro_status.setWordWrap(True)
        intro_layout.addWidget(self.start_button)
        intro_layout.addWidget(self.intro_status)
        intro_layout.addStretch(1)

        self.task_page = QWidget(self.pages)
        task_layout = QVBoxLayout(self.task_page)
        self.task_title = QLabel("Calibration task", self.task_page)
        self.task_title.setObjectName("calibrationTaskTitle")
        self.task_instructions = QLabel("", self.task_page)
        self.task_instructions.setWordWrap(True)
        self.task_status = QLabel("Preparing capture…", self.task_page)
        self.task_status.setObjectName("calibrationStatus")
        self.progress_bar = QProgressBar(self.task_page)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setAccessibleName("Calibration task progress")
        self.end_task_button = QPushButton("End task", self.task_page)
        self.end_task_button.clicked.connect(self.end_task)
        self.finish_button = QPushButton("Complete calibration", self.task_page)
        self.finish_button.clicked.connect(self.finish_calibration)
        self.finish_button.hide()
        self.cancel_button = QPushButton("Cancel calibration…", self.task_page)
        self.cancel_button.clicked.connect(self.cancel_calibration)
        task_actions = QHBoxLayout()
        task_actions.addWidget(self.end_task_button)
        task_actions.addWidget(self.finish_button)
        task_actions.addWidget(self.cancel_button)
        task_layout.addWidget(self.task_title)
        task_layout.addWidget(self.task_instructions)
        task_layout.addWidget(self.task_status)
        task_layout.addWidget(self.progress_bar)
        task_layout.addLayout(task_actions)
        task_layout.addStretch(1)

        self.results_page = QWidget(self.pages)
        results_layout = QVBoxLayout(self.results_page)
        self.results_status = QLabel("Calibration results", self.results_page)
        self.results_status.setObjectName("calibrationResultsStatus")
        self.results_status.setWordWrap(True)
        self.quality_group = QGroupBox("Task quality", self.results_page)
        quality_layout = QVBoxLayout(self.quality_group)
        self.quality_details = QLabel("Complete all four tasks to see quality details.", self.quality_group)
        self.quality_details.setWordWrap(True)
        quality_layout.addWidget(self.quality_details)
        profile_form = QFormLayout()
        self.profile_id = QLineEdit(self.results_page)
        self.profile_id.setPlaceholderText("my-profile")
        self.profile_id.setAccessibleName("Profile ID")
        profile_form.addRow("Create or update profile ID", self.profile_id)
        self.save_profile_button = QPushButton("Save calibration profile", self.results_page)
        self.save_profile_button.setObjectName("saveCalibrationProfile")
        self.save_profile_button.clicked.connect(self.save_profile)
        self.profiles_button = QPushButton("Open profiles", self.results_page)
        self.profiles_button.clicked.connect(self.openProfilesRequested.emit)
        self.results_again_button = QPushButton("Back to calibration", self.results_page)
        self.results_again_button.clicked.connect(lambda: self.pages.setCurrentWidget(self.intro_page))
        results_layout.addWidget(self.results_status)
        results_layout.addWidget(self.quality_group)
        results_layout.addLayout(profile_form)
        results_layout.addWidget(self.save_profile_button)
        results_layout.addWidget(self.profiles_button)
        results_layout.addWidget(self.results_again_button)
        results_layout.addStretch(1)

        self.pages.addWidget(self.intro_page)
        self.pages.addWidget(self.task_page)
        self.pages.addWidget(self.results_page)
        root.addWidget(header)
        root.addWidget(description)
        root.addWidget(self.pages, 1)

        self._progress_timer = QTimer(self)
        self._progress_timer.setInterval(150)
        self._progress_timer.timeout.connect(self.refresh_progress)

    @staticmethod
    def _confirm_cancel(parent) -> bool:
        answer = QMessageBox.question(
            parent,
            "Discard calibration?",
            "Canceling discards the current calibration measurements. Continue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    @staticmethod
    def _confirm_update(parent, profile_id: str) -> bool:
        answer = QMessageBox.question(
            parent,
            "Update calibration profile?",
            f"A profile named {profile_id!r} already exists. Replace its calibration while keeping its profile ID and creation date?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return answer == QMessageBox.StandardButton.Yes

    def set_profile_id(self, profile_id: str) -> None:
        self.profile_id.setText(profile_id)

    def start_calibration(self) -> None:
        self._run("begin", self.service.begin_calibration)

    def end_task(self) -> None:
        self._run("end_task", self.service.end_calibration_task)

    def finish_calibration(self) -> None:
        self._run("finish", self.service.finish_calibration)

    def cancel_calibration(self) -> None:
        if not self.confirm_cancel(self):
            return
        self._progress_timer.stop()
        self._run("cancel", self.service.cancel_calibration)

    def save_profile(self) -> None:
        profile_id = self.profile_id.text().strip()
        self._run("inspect_save", lambda: self.service.profile_store.load(profile_id))

    def refresh_progress(self) -> None:
        progress = self.service.calibration_progress()
        if progress.state == CalibrationState.FAILED:
            self.task_status.setText(progress.error or "Calibration stopped after an input error.")
            self.end_task_button.setEnabled(False)
            self.finish_button.setEnabled(False)
            return
        task = progress.active_task
        if task is not None and task != self._current_task:
            self._current_task = task
            title, instructions = _TASK_CONTENT[task]
            self.task_title.setText(title)
            self.task_instructions.setText(instructions)
        if task is not None:
            minimum = progress.active_minimum_samples or 1
            self.progress_bar.setValue(min(100, int(100 * progress.active_sample_count / minimum)))
            self.task_status.setText(
                f"Samples: {progress.active_sample_count} / {minimum} minimum"
                + (f" · dropped: {progress.dropped_events}" if progress.dropped_events else "")
            )
            self.end_task_button.setEnabled(progress.active_sample_count >= minimum and self._worker is None)
            self.end_task_button.setVisible(True)
            self.finish_button.hide()
        elif progress.state == CalibrationState.READY:
            self.task_title.setText("All four tasks are complete")
            self.task_instructions.setText("Review the task quality summary after completing the calibration session.")
            self.task_status.setText("Ready to finish")
            self.end_task_button.hide()
            self.finish_button.setEnabled(self._worker is None)
            self.finish_button.show()

    def _run(self, action: str, operation) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        self._active_action = action
        worker = DesktopTaskWorker(action, operation, self)
        self._worker = worker
        worker.completed.connect(self._on_completed)
        worker.finished.connect(lambda worker=worker: self._release_worker(worker))
        self._set_busy(True)
        worker.start()

    def _on_completed(self, result: DesktopTaskResult) -> None:
        self._set_busy(False)
        if result.error:
            target = (
                self.results_status if result.action == "save_profile"
                else self.intro_status if result.action == "begin"
                else self.task_status
            )
            target.setText(f"{result.action.replace('_', ' ').title()} failed: {result.error}")
            if result.action == "end_task":
                self.refresh_progress()
            return
        if result.action == "begin":
            self._current_task = None
            self.pages.setCurrentWidget(self.task_page)
            self._progress_timer.start()
            self.refresh_progress()
        elif result.action == "end_task":
            metrics = result.value
            self.task_status.setText(f"{metrics.task.value.replace('_', ' ').title()} recorded ({metrics.sample_count} samples).")
            self.refresh_progress()
        elif result.action == "finish":
            self._last_result = result.value
            self._progress_timer.stop()
            self.save_profile_button.setEnabled(True)
            self._show_results(result.value)
        elif result.action == "cancel":
            self._current_task = None
            self._last_result = None
            self.task_status.setText("Calibration canceled. No measurements were saved.")
            self.pages.setCurrentWidget(self.intro_page)
        elif result.action == "save_profile":
            profile = result.value
            self.results_status.setText(
                f"Profile {profile.profile_id!r} saved. Status: {profile.status.replace('_', ' ')}."
            )
            self.profileSaved.emit(profile.profile_id)
        elif result.action == "inspect_save":
            loaded = result.value
            profile_id = self.profile_id.text().strip()
            if loaded.status == "corrupt":
                self.results_status.setText(f"Cannot update this profile: {loaded.message}")
            elif loaded.status != "missing" and not self.confirm_update(self, profile_id):
                self.results_status.setText("Profile update canceled; the stored profile was not changed.")
            else:
                self._pending_save_profile_id = profile_id

    def _show_results(self, result) -> None:
        rows = []
        for metric in result.metrics:
            state = "reliable" if metric.reliable else "needs attention"
            reasons = f"; {', '.join(metric.quality_reasons)}" if metric.quality_reasons else ""
            rows.append(f"{metric.task.value.replace('_', ' ').title()}: {state}, {metric.sample_count} samples{reasons}")
        self.quality_details.setText("\n".join(rows))
        self.results_status.setText(
            f"Calibration completed. {result.reliable_task_count} of 4 task summaries met the backend quality rules."
        )
        self.pages.setCurrentWidget(self.results_page)

    def _set_busy(self, busy: bool) -> None:
        self.start_button.setEnabled(not busy)
        self.end_task_button.setEnabled(not busy and self.end_task_button.isVisible())
        self.finish_button.setEnabled(not busy and self.finish_button.isVisible())
        self.cancel_button.setEnabled(not busy)
        self.save_profile_button.setEnabled(not busy and self._last_result is not None)
        if busy:
            action = (self._active_action or "working").replace("_", " ").title()
            self.task_status.setText(f"{action}…")

    def _release_worker(self, worker: DesktopTaskWorker) -> None:
        if self._worker is worker:
            self._worker = None
            self.refresh_progress()
            if self._pending_save_profile_id is not None:
                profile_id = self._pending_save_profile_id
                self._pending_save_profile_id = None
                self._run("save_profile", lambda: self.service.save_calibration(profile_id))
        worker.deleteLater()
