"""Read-only diagnostics view backed by actual runtime snapshots."""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .runtime_controller import RuntimeController
from .services.model_manager import ModelManager
from .workers import DesktopTaskResult, DesktopTaskWorker


_DIAGNOSTIC_FIELDS = (
    ("native_event_count", "Native events"),
    ("intercepted_event_count", "Intercepted events"),
    ("injected_event_count", "Injected events"),
    ("callback_mean_us", "Callback mean (µs)"),
    ("callback_max_us", "Callback maximum (µs)"),
    ("queue_wait_mean_ms", "Queue wait mean (ms)"),
    ("processing_mean_ms", "Filter processing mean (ms)"),
    ("input_to_output_mean_ms", "Input-to-output mean (ms)"),
    ("input_to_output_max_ms", "Input-to-output maximum (ms)"),
    ("queue_depth", "Current queue depth"),
    ("queue_max_depth", "Maximum queue depth"),
    ("queue_capacity", "Queue capacity"),
    ("overflow_count", "Queue overflows"),
    ("coalesced_move_count", "Coalesced movements"),
    ("dropped_movement_count", "Dropped movements"),
    ("rejected_transition_count", "Rejected button transitions"),
    ("cancelled_transition_count", "Canceled button transitions"),
    ("stale_sample_count", "Stale samples"),
    ("processing_delay_count", "Processing delays"),
    ("input_order_error_count", "Input ordering errors"),
    ("output_failure_count", "Output failures"),
    ("coordinate_fallback_count", "Out-of-bounds filter predictions safely bypassed"),
    ("output_faulted", "Output fault latched"),
    ("last_output_error", "Last output error"),
    ("raw_restoration_success_count", "Raw restoration successes"),
    ("raw_restoration_failure_count", "Raw restoration failures"),
    ("dropped_after_output_fault_count", "Dropped after output fault"),
    ("uncertain_button_state", "Button state uncertain"),
    ("worker_alive", "Runtime worker alive"),
    ("input_alive", "Native input hook alive"),
    ("shutdown_clean", "Clean shutdown confirmed"),
    ("enabled", "Filtering enabled"),
    ("bypass_reason", "Bypass reason"),
)


@dataclass(frozen=True)
class DiagnosticsSnapshot:
    runtime_status: str
    available: bool
    message: str
    diagnostics: object | None = None
    input_status: str = "Unavailable"
    filter_status: str = "Unavailable"
    adaptation: object | None = None
    model_status: str = "unavailable"
    model_version: str | None = None
    feature_schema_version: str | None = None
    model_progress: str = "Unavailable"
    model_error: str | None = None


def collect_diagnostics(
    runtime_controller: RuntimeController,
    model_manager: ModelManager | None = None,
) -> DiagnosticsSnapshot:
    """Read one backend snapshot; unavailable measurements stay unavailable."""
    runtime_status = runtime_controller.refresh_health().status.value.upper()
    model = None if model_manager is None else model_manager.snapshot
    model_fields = {
        "model_status": "unavailable" if model is None else model.status.value,
        "model_version": None if model is None else model.model_version,
        "feature_schema_version": None if model is None else model.feature_schema_version,
        "model_progress": "Unavailable" if model is None else (
            f"{model.bytes_received} bytes" if model.bytes_total is None
            else f"{model.bytes_received} / {model.bytes_total} bytes"
        ),
        "model_error": None if model is None else model.error,
    }
    runtime = runtime_controller.runtime
    if runtime is None:
        return DiagnosticsSnapshot(
            runtime_status,
            False,
            "Runtime has not been initialized. Native I/O diagnostics are unavailable until stabilization is explicitly started.",
            **model_fields,
        )
    reader = getattr(runtime, "diagnostics", None)
    if not callable(reader):
        return DiagnosticsSnapshot(
            runtime_status,
            False,
            "The current runtime does not expose diagnostics().",
            **model_fields,
        )
    try:
        diagnostics = reader()
        started = getattr(diagnostics, "started", None)
        input_alive = getattr(diagnostics, "input_alive", None)
        enabled = getattr(diagnostics, "enabled", None)
        worker_alive = getattr(diagnostics, "worker_alive", None)
        if input_alive is False:
            input_status = "Stopped"
        elif started:
            input_status = "Active" if input_alive is True else "Started (health unavailable)"
        else:
            input_status = "Inactive" if started is not None else "Unavailable"
        if input_alive is False:
            filter_status = "Safety bypass (input hook stopped)"
        elif worker_alive is False:
            filter_status = "Stopped (worker unavailable)"
        elif enabled:
            filter_status = "Operating" if worker_alive is not False else "Stopped"
        elif started:
            filter_status = "Safety bypass" if getattr(diagnostics, "bypass_reason", None) else "Off"
        else:
            filter_status = "Off"
        pipeline = getattr(runtime, "pipeline", None)
        adaptation = getattr(pipeline, "adaptation_snapshot", None)
        if callable(adaptation):
            adaptation = adaptation()
        return DiagnosticsSnapshot(
            runtime_status,
            True,
            "Latest runtime and filter diagnostics snapshot.",
            diagnostics,
            input_status,
            filter_status,
            adaptation,
            **model_fields,
        )
    except Exception as exc:
        return DiagnosticsSnapshot(
            runtime_status,
            False,
            f"Diagnostics read failed: {type(exc).__name__}: {exc}",
            **model_fields,
        )


class DiagnosticsWidget(QWidget):
    def __init__(self, runtime_controller: RuntimeController, model_manager: ModelManager | None = None, parent=None):
        super().__init__(parent)
        self.runtime_controller = runtime_controller
        self.model_manager = model_manager
        self._worker: DesktopTaskWorker | None = None
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 20)
        root.setSpacing(10)
        title = QLabel("Runtime diagnostics", self)
        title.setObjectName("brandTitle")
        help_text = QLabel(
            "Values come directly from the active MouseIoRuntime. No runtime is created by opening this page.",
            self,
        )
        help_text.setWordWrap(True)
        actions = QHBoxLayout()
        self.refresh_button = QPushButton("Refresh diagnostics", self)
        self.refresh_button.setObjectName("refreshDiagnostics")
        self.refresh_button.clicked.connect(self.refresh)
        actions.addWidget(self.refresh_button)
        actions.addStretch(1)
        self.runtime_state = QLabel("Status: not read", self)
        self.runtime_state.setObjectName("diagnosticRuntimeState")
        self.availability = QLabel("Select Refresh to read the current runtime.", self)
        self.availability.setWordWrap(True)
        self.rows = QFormLayout()
        self.rows.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        frame = QFrame(self)
        frame.setObjectName("diagnosticsCard")
        frame.setLayout(self.rows)
        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setWidget(frame)
        root.addWidget(title)
        root.addWidget(help_text)
        root.addLayout(actions)
        root.addWidget(self.runtime_state)
        root.addWidget(self.availability)
        root.addWidget(scroll, 1)

    def refresh(self) -> None:
        if self._worker is not None and self._worker.isRunning():
            return
        worker = DesktopTaskWorker(
            "diagnostics",
            lambda: collect_diagnostics(self.runtime_controller, self.model_manager),
            self,
        )
        self._worker = worker
        worker.completed.connect(self._on_completed)
        worker.finished.connect(lambda worker=worker: self._release_worker(worker))
        self.refresh_button.setEnabled(False)
        self.availability.setText("Reading runtime diagnostics…")
        worker.start()

    def _on_completed(self, result: DesktopTaskResult) -> None:
        self.refresh_button.setEnabled(True)
        self._clear_rows()
        if result.error:
            self.runtime_state.setText("Status: diagnostics error")
            self.availability.setText(result.error)
            return
        snapshot: DiagnosticsSnapshot = result.value
        self.runtime_state.setText(f"Runtime status: {snapshot.runtime_status}")
        self.availability.setText(snapshot.message)
        self.rows.addRow("ML model lifecycle", QLabel(snapshot.model_status.replace("_", " ").title(), self))
        self.rows.addRow("ML model version", QLabel(snapshot.model_version or "Not configured", self))
        self.rows.addRow("Feature schema version", QLabel(snapshot.feature_schema_version or "Unavailable", self))
        self.rows.addRow("Model transfer", QLabel(snapshot.model_progress, self))
        if snapshot.model_error:
            self.rows.addRow("Model lifecycle detail", QLabel(snapshot.model_error, self))
        self.rows.addRow("Input runtime", QLabel(snapshot.input_status, self))
        self.rows.addRow("Filter state", QLabel(snapshot.filter_status, self))
        if not snapshot.available or snapshot.diagnostics is None:
            return
        if getattr(snapshot.diagnostics, "output_faulted", False):
            recovery = (
                "Button state is uncertain; filtering cannot be re-enabled until the state is resolved."
                if getattr(snapshot.diagnostics, "uncertain_button_state", False)
                else "Check that the mouse responds normally, then use the explicit recovery acknowledgement to retry."
            )
            self.availability.setText(f"Output fault is latched. {recovery}")
        for field, label in _DIAGNOSTIC_FIELDS:
            value = getattr(snapshot.diagnostics, field, None)
            self.rows.addRow(label, QLabel(self._format(value), self))
        if snapshot.adaptation is not None:
            for field, label in (
                ("adaptive_factor", "Residual adaptive factor"),
                ("innovation_norm_px", "Innovation magnitude (px)"),
                ("measurement_sigma_px", "Measurement sigma (px)"),
                ("q_scale", "Residual Q scale"),
            ):
                self.rows.addRow(label, QLabel(self._format(getattr(snapshot.adaptation, field, None)), self))

    def _clear_rows(self) -> None:
        while self.rows.rowCount():
            self.rows.removeRow(0)

    @staticmethod
    def _format(value) -> str:
        if value is None:
            return "Unavailable"
        if isinstance(value, bool):
            return "Yes" if value else "No"
        if isinstance(value, float):
            return f"{value:.3f}"
        return str(value)

    def _release_worker(self, worker: DesktopTaskWorker) -> None:
        if self._worker is worker:
            self._worker = None
            self.refresh_button.setEnabled(True)
        worker.deleteLater()
