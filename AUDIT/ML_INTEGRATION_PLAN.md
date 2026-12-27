# Desktop–ML integration plan

## Current handover status

Phase 4.2 is functionally verified for the supervised prototype. Live inference and bounded context-driven Q/R selection are implemented. Prediction expiry, fallback and runtime bypass remain possible. Extended native reliability and clinical effectiveness are unverified. See [developer handover](../docs/DEVELOPER_HANDOVER.md) and the project audit. The phase notes below retain historical implementation status.

## Runtime trace

| Stage | Status | Source and connection |
|---|---|---|
| Global mouse input | IMPLEMENTED BUT UNVERIFIED | Phase 06 windows_io/win32.py native hook and events.py; real input path |
| Buffer and window | PARTIALLY IMPLEMENTED | Opt-in live_features.py worker and bounded buffer; viewport policy still required |
| Features and preprocessing | PARTIALLY IMPLEMENTED | Opt-in adapter calls shared kinematics and feature extraction; fitted preprocessing remains in the approved model pipeline |
| Inference | PARTIALLY IMPLEMENTED | desktop services/inference_service.py bounded asynchronous worker with injected backend; no production backend wired |
| Context prediction | PARTIALLY IMPLEMENTED | prediction_adapter.py validates version, sequence and expiry; no live publisher or confidence field in envelope |
| Context adapter to policy | NOT IMPLEMENTED | runtime_factory.DesktopFilterPipeline creates ScriptedContextProvider with empty transitions |
| Adaptive filtering | COMPLETE | Phase 06 pipeline.py and policy.py consume context and select bounded Q/R; motion fallback available |
| Cursor output | IMPLEMENTED BUT UNVERIFIED | windows_io/runtime.py and win32.py output with bypass and fault handling |

The worker is nonblocking at submit and keeps one pending window. This does not establish nonblocking end-to-end operation because there is no production producer or backend. Tests exercise injected backends and scripted contexts. PredictionAdapter rejects stale contexts at expiry, and policy handles duplicate sequences and rate limits. The default desktop provider never receives those predictions.

## Distribution

PARTIALLY IMPLEMENTED — services/model_manager.py supports per-user cache, pinned revision, SHA-256 verification, progress, cancellation and offline reuse. ModelDeploymentConfig requires immutable 40-character revision and trusted digests. services/model_config.py is unconfigured. Setup UI and settings expose model management infrastructure, but first-launch installation cannot install an approved model yet. Verify cache tampering, retry and cancellation against a controlled deployment. Secure loading must use independently approved hashes before deserializing.

Obtain from ML owners the approved model choice and artifact, repository ID, immutable commit, independently trusted SHA-256 for each required file, schema and class mapping, exact dependency versions, preprocessing pipeline and split/provenance evidence. No Hub coordinates or hashes have been assumed.

## Prioritized implementation order

1. ML readiness — Confirm participant/session split independence, data provenance, feature order and units. Select a candidate using recorded metrics and validate on held-out real desktop data. Resolve missing RF artifact and dependency mismatch. Approve and pin release metadata. Avoid retraining until evidence warrants it.
2. Desktop completion — Verify onboarding, settings persistence, calibration, profiles, tray and global hotkeys on Windows. Record native results and investigate strong-tremor suppression and output recovery with controlled manual tests.
3. Integration — Build a causal Windows event window producer using the 500/100 ms contract and 5-event/200 ms minimum. Map physical desktop coordinates, button transitions and monotonic seconds to training semantics. Browser coordinates may be CSS pixels with different sampling and display scaling. Establish parity with golden event fixtures, multi-monitor and DPI cases. Preserve button history across windows.
4. Runtime reliability — Implement an approved model backend that loads the fitted preprocessing pipeline once after verification. Submit ordered vectors to the worker without blocking the hook. Publish timestamped predictions with sequence, expiry and available confidence; connect PredictionAdapter as the actual ContextAwareAdaptiveFilter provider. Use the same monotonic clock as mouse samples. On errors, missing windows or stale predictions return to bounded motion fallback. Stop the worker on shutdown and test races and output fault recovery.
5. End-to-end testing — Assert real feature parity, label mapping, model loading, prediction expiry and Q/R changes across contexts with mocked I/O first. Measure inference latency and hook latency separately. Validate real Windows input/output, strong tremor, dragging and emergency bypass manually. Confirm no cursor output during automated tests.
6. Packaging — Pin compatible dependencies, include the inference backend and extraction dependencies in the PyInstaller spec, then build and validate the installer on a clean Windows account. Verify first launch, offline cache, upgrade and uninstall. Existing binaries have not been rebuilt or validated against source.
7. Website — After release approval, provide a download page with version, supported Windows requirements, checksum, release notes and a trusted installer link. Publish only after packaging validation.

## Acceptance

The pipeline is complete only when actual mouse events produce parity-checked features, an approved model returns fresh predictions off the input thread, and observed policy Q/R changes reach filtered output. Missing or stale ML must safely fall back. Capture evidence for each stage and verify native recovery before release.

## Phase 1 implementation and verification

Files changed

- 06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/runtime.py
  adds an optional nonblocking raw-event sink before movement coalescing.
- 07_DESKTOP_APPLICATION/src/tremorshield_desktop/runtime_factory.py
  exposes the optional sink.
- 07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/live_features.py
  provides the viewport adapter, causal buffer and bounded worker.
- 07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/ml_contract.py
  updates the feature-service documentation.
- 07_DESKTOP_APPLICATION/tests/test_live_features.py adds simulated tests.
- Both audit documents record the status.

The schema contains 46 ordered features, version 1.0.0. The model manifest,
training metadata, shared feature list and desktop order agree. The earlier
45 count was incorrect. No feature was removed to reconcile the counts.

The caller supplies a ViewportFrame with physical bounds and CSS dimensions,
then constructs LiveFeatureBuffer(frame, browser_double_click=...) and
LiveFeatureWorker(buffer). Start the worker before activating the runtime,
pass it as raw_event_sink to create_default_runtime, drain latest() for the
newest LiveWindow.vector, and stop the worker after stopping the runtime.
No worker or native input is started by default. Use only a verified frame
for a corresponding viewport. A full virtual-screen bounding box does not
establish browser parity. Out-of-frame points, overlapping buttons, ordering
errors and overload invalidate history. The worker emits closed 500 ms windows
on a 100 ms grid with at least 5 events and 200 ms observed span. It does not
fabricate idle events or emit partial trailing windows. A quiet pointer may
therefore yield no vector. Browser double-click records were task-dependent
and idle training included synthesized stationary rows. The optional
browser-style heuristic is experimental and requires owner approval.

Focused unittest results were 7 live-feature tests, 30 Windows I/O core
tests, 15 Windows lifecycle tests, 17 offline feature tests and 26 desktop ML
integration tests, all passing. Simulated comparison covered 99 windows,
all 46 values and ordering, with maximum absolute difference 0.0 for finite
values and matching NaNs. Native hooks and cursor output were not exercised.

Next obtain an approved coordinate/event policy, validate real DPI and
monitor transitions and idle sampling, then connect an approved model to
the asynchronous inference service. Prediction-to-Kalman wiring and
packaging remain separate phases. The source-tree imports need explicit
packaging support before distribution.

## Phase 2 decision and verification

Production coordinate policy remains BLOCKED. The virtual-desktop candidate
is recommended for an explicitly approved pilot because its physical frame
is continuous across monitor boundaries. Compare against the training
viewport and per-monitor candidates on representative desktop traces before
approving any release. See PROJECT_AUDIT.md for the policy comparison,
source evidence and passive Windows diagnostic instructions.

Files added

- services/coordinate_diagnostics.py provides experimental geometry mapping,
  click observation and read-only Windows geometry queries.
- scripts/coordinate_diagnostic.py provides a pass-through native observer.
- tests/test_coordinate_compatibility.py compares all 46 values and tests
  boundaries, scaling, resizing, idle, held buttons and click interruption.

Only the two existing audit documents were modified. No default runtime,
filter, schema or training data changed. Five compatibility tests and seven
Phase 1 feature tests passed. The comparison uses synthetic trajectories,
shared feature extraction and no native cursor output. Each maximum below
is the largest absolute difference over corresponding closed windows for
that feature. NaN changes are recorded separately as a count in parentheses
when present. Values have different units across features and should not be
compared as a single quality score.

Resolution scaling and aspect changes with correctly renormalized coordinates
produced zero difference across all features. Translation is invariant up to
floating-point error. Uniform coordinate scaling changes position-derived
magnitudes while preserving angles and ratios. Anisotropic scaling can also
change angles, straightness and held-path ratios. Counts, timing and button
state remain invariant when event streams are unchanged. Resizing a viewport
midstream changes normalized positions and derivatives. Per-monitor fractions
jump at a boundary; the diagnostic resets the buffer there. The boundary
comparison below intentionally shows the discontinuity without a reset.

Feature-level results can be reproduced by calling compatibility_results()
in tests/test_coordinate_compatibility.py. The virtual and resize columns
compare against the original client frame. Aspect stretch changes the
coordinate values without renormalizing the axes. The boundary column compares
per-monitor fractions against virtual fractions across a monitor crossing.

| Feature | Uniform scale | Aspect stretch | Virtual vs client | Resize vs frozen | Monitor boundary |
|---|---:|---:|---:|---:|---:|
| window_duration_sec | 0 | 0 | 0 | 0 | 0 |
| n_events | 0 | 0 | 0 | 0 | 0 |
| n_move_events | 0 | 0 | 0 | 0 | 0 |
| n_press_events | 0 | 0 | 0 | 0 | 0 |
| n_release_events | 0 | 0 | 0 | 0 | 0 |
| n_double_click_events | 0 | 0 | 0 | 0 | 0 |
| velocity_mean | 1.7161 | 0.12927 | 0.90722 | 0.021114 | 2.1552 |
| velocity_std | 1.1109 | 0.40575 | 0.45046 | 0.026713 | 8.6392 |
| velocity_median | 1.2494 | 0.24889 | 0.71798 | 8.8818e-16 | 0.15555 |
| velocity_p10 | 1.2494 | 0.24889 | 0.71798 | 0.12272 | 0.0618 |
| velocity_p90 | 4.3606 | 0.88744 | 1.9795 | 0.93011 | 0.036639 |
| velocity_max | 4.3606 | 0.88744 | 1.9795 | 0 | 39.095 |
| vx_mean | 0.9 | 0.45 | 0.675 | 0.257 | 1.9671 |
| vx_std | 1.6804e-15 | 8.1237e-16 | 2.7421e-16 | 0.69525 | 8.9204 |
| vy_mean | 0.32632 | 0.081579 | 0.14503 | 0 | 0.02147 |
| vy_std | 1.833 | 0.45824 | 0.81465 | 0 | 0.067995 |
| dx_mean | 0.0225 | 0.01125 | 0.016875 | 0.006425 | 0.049178 |
| dx_std | 3.5787e-17 | 2.2855e-17 | 1.8624e-18 | 0.017381 | 0.22301 |
| dy_mean | 0.0081579 | 0.0020395 | 0.0036257 | 0 | 0.00053675 |
| dy_std | 0.045824 | 0.011456 | 0.020366 | 0 | 0.0016999 |
| acceleration_mean | 2.6304 | 0.52397 | 1.5115 | 0.25835 | 0.1875 |
| acceleration_std | 68.161 | 24.896 | 27.639 | 3.0396 | 501.94 |
| acceleration_median | 0 | 2.2204e-14 | 0 | 8.8818e-15 | 2.2204e-15 |
| acceleration_p90 | 124.44 | 45.453 | 50.462 | 0.35661 | 2.3114 |
| acceleration_max | 124.44 | 45.453 | 50.462 | 3.5661 | 1557.6 |
| direction_change_mean | 0 | 0.15274 | 0.14411 | 0.22569 | 0.10322 |
| direction_change_std | 0 | 0.23332 | 0.22013 | 0.11233 | 0.094649 |
| direction_change_median | 0 | 2.2204e-16 | 1.3323e-15 | 0 | 6.6613e-16 |
| direction_change_p90 | 0 | 0.50914 | 0.48036 | 0.15176 | 0.31212 |
| path_length | 0.85806 | 0.061405 | 0.45361 | 0.010029 | 1.0237 |
| net_displacement | 0.45473 | 0.22338 | 0.33693 | 0.12748 | 0.81517 |
| path_straightness | 0 | 0.2259 | 0.24149 | 0.14856 | 0.30707 |
| pause_ratio | 0 | 0 | 0 | 0 | 0 |
| x_std | 0.12974 | 0.064871 | 0.097306 | 0.046626 | 0.44917 |
| y_std | 0.044081 | 0.01102 | 0.019592 | 0 | 0.0025023 |
| x_range | 0.4275 | 0.21375 | 0.32063 | 0.1285 | 0.93281 |
| y_range | 0.155 | 0.03875 | 0.068889 | 0 | 0.010937 |
| held_fraction | 0 | 0 | 0 | 0 | 0 |
| held_at_start | 0 | 0 | 0 | 0 | 0 |
| held_at_end | 0 | 0 | 0 | 0 | 0 |
| n_button_changes | 0 | 0 | 0 | 0 | 0 |
| hold_duration_end | 0 | 0 | 0 | 0 | 0 |
| time_since_press_end | 0 | 0 | 0 | 0 | 0 |
| time_since_release_end | 0 | 0 | 0 | 0 | 0 |
| path_while_held | 0.42137 | 0.040036 | 0.22898 | 0.013097 | 0.99654 |
| held_move_ratio | 0 | 0.021218 | 0.013977 | 0.015848 | 0.40774 |

Additional comparisons cover translation, matching resolution and aspect changes,
logical versus physical monitor fractions, monitor versus client, and physical pixels
versus client fractions. The test also verifies that a browser double-click adds a
separate event row and that stationary training rows do not count as moves.

### Coordinate sensitivity groups

Magnitude-sensitive under uniform scaling (23) — velocity_mean, velocity_std, velocity_median, velocity_p10, velocity_p90, velocity_max, vx_mean, vy_mean, vy_std, dx_mean, dy_mean, dy_std, acceleration_mean, acceleration_std, acceleration_p90, acceleration_max, path_length, net_displacement, x_std, y_std, x_range, y_range, path_while_held.

Additional sensitivity under anisotropic scaling (5) — direction_change_mean, direction_change_std, direction_change_p90, path_straightness, held_move_ratio.

Invariant in both scaling experiments (18) — window_duration_sec, n_events, n_move_events, n_press_events, n_release_events, n_double_click_events, vx_std, dx_std, acceleration_median, direction_change_median, pause_ratio, held_fraction, held_at_start, held_at_end, n_button_changes, hold_duration_end, time_since_press_end, time_since_release_end.

All 46 are translation invariant in the fixture within floating-point tolerance. This assumes identical event selection and no clipping. Resolution changes with correct per-axis normalization are invariant in the simulated matching trajectories.

## Phase 2.1 experimental pilot

Status — Feature-level comparison VERIFIED by deterministic simulation.
Native validation and model-level comparison remain pending. The pilot uses
the existing shared kinematic and feature code. No training, model loading,
production inference or filter changes occurred.

### Reproduction

    .\.venv\Scripts\python.exe scripts\coordinate_pilot.py --details

The script prints all feature pairs and the layout/interaction comparisons.
The Phase 2 fixture has 25 events at 25 ms intervals. Each row below selects
the corresponding closed window with the largest absolute difference for
that feature. Relative difference is absolute difference divided by the
absolute original value. The fixture uses a client rectangle at (100,100)
of size 800 by 600 and a virtual rectangle at (-1280,0) of size 3200 by 1080.
These mappings give x' = 0.25x + 0.43125 and y' = (5/9)y + 5/54.

The RF column gives rank and impurity importance from
05_ML_MODELS/runs/actual_final_windows_4model_actualFinalML/random_forest_feature_importance.csv.
It describes the recorded training model, whose artifact is absent locally.
Impurity importance can favor high-cardinality features and distribute
importance among correlated features. The relevance column is a hypothesis
about interaction information. Neither importance nor feature shift proves
a change in classification accuracy.

### The 28 changed features

| Feature | Window start s | Original | Virtual | Absolute | Relative % | RF rank / importance | Mathematical reason | Potential relevance |
|---|---:|---:|---:|---:|---:|---:|---|---|---|
| velocity_mean | 0.1 | 1.716111 | 0.8088945 | 0.9072165 | 52.86 | 17 / 0.020711 | Axis scaling changes speed magnitude | Speed distribution may separate navigation and clicking |
| velocity_std | 0.1 | 1.110889 | 0.660427 | 0.4504619 | 40.55 | 19 / 0.019246 | Axis scaling changes speed magnitude | Speed distribution may separate navigation and clicking |
| velocity_median | 0.1 | 1.249444 | 0.5314597 | 0.7179846 | 57.46 | 8 / 0.037354 | Axis scaling changes speed magnitude | Speed distribution may separate navigation and clicking |
| velocity_p10 | 0.0 | 1.249444 | 0.5314597 | 0.7179846 | 57.46 | 16 / 0.021026 | Axis scaling changes speed magnitude | Speed distribution may separate navigation and clicking |
| velocity_p90 | 0.1 | 4.360556 | 2.381025 | 1.97953 | 45.4 | 11 / 0.033219 | Axis scaling changes speed magnitude | Speed distribution may separate navigation and clicking |
| velocity_max | 0.0 | 4.360556 | 2.381025 | 1.97953 | 45.4 | 23 / 0.016099 | Axis scaling changes speed magnitude | Speed distribution may separate navigation and clicking |
| vx_mean | 0.0 | 0.9 | 0.225 | 0.675 | 75 | 38 / 0.0051792 | X displacement scales by 0.25 | Horizontal motion or spread |
| vy_mean | 0.0 | 0.3263158 | 0.1812865 | 0.1450292 | 44.44 | 43 / 0.0041478 | Y displacement scales by 5/9 | Vertical motion or spread |
| vy_std | 0.1 | 1.832967 | 1.018315 | 0.8146518 | 44.44 | 45 / 0.0038921 | Y displacement scales by 5/9 | Vertical motion or spread |
| dx_mean | 0.0 | 0.0225 | 0.005625 | 0.016875 | 75 | 40 / 0.0047349 | X displacement scales by 0.25 | Horizontal motion or spread |
| dy_mean | 0.0 | 0.008157895 | 0.004532164 | 0.003625731 | 44.44 | 42 / 0.0043327 | Y displacement scales by 5/9 | Vertical motion or spread |
| dy_std | 0.1 | 0.04582417 | 0.02545787 | 0.0203663 | 44.44 | 39 / 0.0048721 | Y displacement scales by 5/9 | Vertical motion or spread |
| acceleration_mean | 0.0 | 2.630409 | 1.118863 | 1.511547 | 57.46 | 36 / 0.0064686 | Differently scaled speeds change their time derivatives | Motion changes and abrupt transitions |
| acceleration_std | 0.1 | 68.16103 | 40.52195 | 27.63908 | 40.55 | 21 / 0.018124 | Differently scaled speeds change their time derivatives | Motion changes and abrupt transitions |
| acceleration_p90 | 0.1 | 124.4444 | 73.98262 | 50.46183 | 40.55 | 9 / 0.034864 | Differently scaled speeds change their time derivatives | Motion changes and abrupt transitions |
| acceleration_max | 0.0 | 124.4444 | 73.98262 | 50.46183 | 40.55 | 30 / 0.0094685 | Differently scaled speeds change their time derivatives | Motion changes and abrupt transitions |
| direction_change_mean | 0.1 | 0.6388317 | 0.7829403 | 0.1441086 | 22.56 | 26 / 0.013834 | Unequal axis scales change angles | Turning and directional variability |
| direction_change_std | 0.1 | 0.9758315 | 1.195961 | 0.2201295 | 22.56 | 35 / 0.0066319 | Unequal axis scales change angles | Turning and directional variability |
| direction_change_p90 | 0.0 | 2.129439 | 2.609801 | 0.480362 | 22.56 | 13 / 0.024877 | Unequal axis scales change angles | Turning and directional variability |
| path_length | 0.1 | 0.8580555 | 0.4044473 | 0.4536082 | 52.86 | 20 / 0.019179 | Euclidean distance changes with axis scaling | Extent of motion |
| net_displacement | 0.1 | 0.4525882 | 0.1156602 | 0.3369281 | 74.44 | 15 / 0.021225 | Euclidean distance changes with axis scaling | Extent of motion |
| path_straightness | 0.1 | 0.527458 | 0.2859709 | 0.2414871 | 45.78 | 31 / 0.0072293 | Net and traveled distances scale differently | Path shape |
| x_std | 0.0 | 0.1297413 | 0.03243533 | 0.097306 | 75 | 29 / 0.0094939 | X displacement scales by 0.25 | Horizontal motion or spread |
| y_std | 0.0 | 0.04408097 | 0.02448943 | 0.01959154 | 44.44 | 37 / 0.0062102 | Y displacement scales by 5/9 | Vertical motion or spread |
| x_range | 0.0 | 0.4275 | 0.106875 | 0.320625 | 75 | 33 / 0.0068382 | X displacement scales by 0.25 | Horizontal motion or spread |
| y_range | 0.0 | 0.155 | 0.08611111 | 0.06888889 | 44.44 | 41 / 0.0046563 | Y displacement scales by 5/9 | Vertical motion or spread |
| path_while_held | 0.0 | 0.421375 | 0.1923906 | 0.2289844 | 54.34 | 5 / 0.046109 | Held path uses anisotropically scaled steps | Motion while dragging |
| held_move_ratio | 0.1 | 0.471855 | 0.4578784 | 0.01397661 | 2.962 | 6 / 0.044354 | Held and total path lengths scale differently | Share of movement while held |

### Controlled mapping comparison

Each cell is the number of features differing by more than 1e-9 or changing
NaN status in any corresponding closed window, out of 46. Six windows were
compared per sequence. Client is the reference. All coordinates and timings
are simulated. The idle sequence contains training-style stationary rows
with missing event type; native idle does not supply them. Click sequences
contain consecutive single presses and releases. Browser task-specific
double-click events are assessed separately by the compatibility tests.
Mixed DPI layouts use assumed physical rectangles and reported DPI values
in the simulation. They provide no evidence of actual Windows behavior.

| Layout | Interaction | Client | Primary | Virtual | Per-monitor |
|---|---|---:|---:|---:|---:|
| single_1920 | navigation | 0 | 30 | 30 | 30 |
| single_1920 | clicking | 0 | 32 | 32 | 32 |
| single_1920 | dragging | 0 | 21 | 21 | 21 |
| single_1920 | idle | 0 | 0 | 0 | 0 |
| single_2560 | navigation | 0 | 30 | 30 | 30 |
| single_2560 | clicking | 0 | 32 | 32 | 32 |
| single_2560 | dragging | 0 | 29 | 29 | 29 |
| single_2560 | idle | 0 | 0 | 0 | 0 |
| portrait_left_mixed | navigation | 0 | outside frame | 30 | 30 |
| portrait_left_mixed | clicking | 0 | outside frame | 32 | 32 |
| portrait_left_mixed | dragging | 0 | outside frame | 21 | 21 |
| portrait_left_mixed | idle | 0 | outside frame | 0 | 0 |
| landscape_right_mixed | navigation | 0 | outside frame | 30 | 30 |
| landscape_right_mixed | clicking | 0 | outside frame | 32 | 32 |
| landscape_right_mixed | dragging | 0 | outside frame | 31 | 31 |
| landscape_right_mixed | idle | 0 | outside frame | 0 | 0 |


Single-monitor and virtual fractions coincide on one display. Each differs
from an inset browser viewport. On secondary displays primary-only mapping
rejects the sequence. Per-monitor fractions reset at boundaries in the
diagnostic. Virtual fractions preserve continuity for a fixed topology, with
gaps rejected. Physical-to-logical scaling cancels within a consistently
scaled monitor when both numerator and denominator use the same units.
Mixed-DPI desktop-wide logical mapping needs an explicit coordinate model.

### Decision and remaining gates

The virtual mapping is mathematically correct for the specified physical
bounding rectangle. It is the preferred system-wide experimental candidate
because it has a stable frame across displays. It is not established as
compatible with the model's training distribution. Primary-only normalization
cannot cover a system-wide desktop. Per-monitor normalization is a useful
comparison with boundary resets. Client normalization is the closest reference
when the true content viewport is available.

Native idle and double-click semantics remain incompatible or unverified.
Do not synthesize idle samples or add task-dependent double-click rows in
production. Fall back when there are insufficient real events. The diagnostic
click classifier uses Windows thresholds as an approximation and does not
reproduce target-window message semantics.

The recorded run manifest marks all artifacts UNVERIFIED. Local logistic
regression, KNN and SVM files match the manifest hashes. Random forest is
missing. None is approved for loading. Phase 3 needs an independently approved
artifact, pinned preprocessing and a held-out labeled desktop evaluation.
Compare paired mappings on the same real traces and participants, report
per-class precision/recall/F1, macro F1, confusion matrices, coverage and
latency. Split by participant/session and inspect overlap. Compare only
windows with compatible event semantics and report excluded windows.

### Native validation is waiting for manual interaction

Close TREMORSHIELD or leave stabilization off. From the repository root run
these PowerShell commands separately. The observer passes all input through
and never creates cursor output.

    .\.venv\Scripts\python.exe scripts\coordinate_diagnostic.py --seconds 20
    .\.venv\Scripts\python.exe scripts\coordinate_diagnostic.py --seconds 15 --events --mapping virtual
    .\.venv\Scripts\python.exe scripts\coordinate_diagnostic.py --seconds 15 --vectors --mapping virtual

Move, single-click, double-click, drag, rest, and hold a button without moving.
Repeat on each monitor and cross boundaries if available. If possible test
different display scaling and portrait orientation. Report unavailable
configurations as pending. Return geometry, summary counts, representative
click/idle event records and one vector record. Coordinates and vectors can
reveal activity, so use a non-sensitive screen and review before sharing.
The event run prints experimental fractions alongside raw coordinates.
Check dropped counts, timestamp order, DPI and monitor origins. The vector
run prints only accepted closed windows. Stop early with Ctrl+C if needed.

Phase 2.1 remains pending until native output is reviewed. Experimental
model inference can be planned behind approval gates. Production activation
remains blocked.

## Phase 2.2 decision and Phase 3 gates

The supplied native logs verify the single-monitor geometry and normalization
calculation. Virtual normalization is approved for controlled single-monitor
experiments. Multi-monitor and mixed-DPI native verification remain pending
and do not block single-monitor experimental development. No classification
accuracy has been established.

The native candidate observer is diagnostic only. Browser double-click rows
are task-dependent additional events. Keep native press/release semantics
and the 46-feature schema unchanged until a labeled comparison establishes
a defensible policy. Native inactivity produces no synthetic stationary
samples. Insufficient windows are rejected, including stationary held
periods without sufficient real events. A 2.8 s gap was observed between
vector ends; its precise cause cannot be established from vectors alone.

The diagnostic queue timing correction samples perf_counter after dequeue.
Focused tests cover the snapshot ordering, candidate separation, coordinate
handling, prediction expiry and fallback. Native verification of the timing
correction remains pending. The original raw diagnostic files stay local.
Use scripts/review_native_diagnostics.py to reproduce the log summaries.

### Approved model requirements

Phase 3 integration development can proceed behind explicit experimental
gates. Loading remains blocked until an authorized owner approves a specific
artifact and its provenance. No artifact was deserialized in this review.

- Select a trusted joblib pipeline artifact and record its SHA-256, run ID,
  training revision, feature and label schema versions, ordered feature
  columns, class labels, dependency versions and evaluation provenance.
  Pickle-based joblib files can execute code on load. A matching local
  manifest hash alone does not establish trust.
- The local run actual_final_windows_4model_actualFinalML has logistic
  regression, KNN and SVM artifacts, with random forest absent. Its manifest
  approval and provenance are unverified and its source revision was dirty.
  The 46 feature names and order match the desktop contract. Labels
  Navigation, Clicking, Dragging and Idle map to the corresponding
  lowercase desktop labels. Confirm the selected artifact's class order.
- Current training factories use median imputation, with StandardScaler for
  logistic regression, KNN and SVM. Verify the actual fitted artifact's
  preprocessing against its training configuration. Pass ordered raw features
  to the fitted pipeline and avoid applying preprocessing twice. Handle missing
  values only according to that approved contract.
- The historical manifest records Python 3.12.10, NumPy 2.5.3, pandas 3.0.5,
  scikit-learn 1.9.1 and joblib 1.6.0. The current lock records different
  NumPy, pandas and scikit-learn versions. Establish a compatible pinned
  environment and verify it before loading. Configuration metadata alone
  does not enforce runtime compatibility.
- Configure ModelDeploymentConfig with the approved repository ID, immutable
  40-character revision, artifact filename, trusted artifact hashes, supported
  Python, dependency versions and labels. MODEL_DEPLOYMENT_CONFIG remains
  unset. For Hugging Face, obtain authorization for the repository and
  revision, verify downloaded bytes against the independently trusted digest
  and use the managed local cache. No download or load is authorized here.

### Experimental worker and fallback

The asynchronous service accepts an injected backend. Connect it only after
trust and compatibility checks, with explicit opt-in and bounded latest-work
queuing. Validate schema versions, labels, sequence and timestamps through
PredictionAdapter. Set a finite expiry relative to the feature window end.
Discard late results after stop, failure, discontinuity or disable, and
invalidate any cached prediction at those boundaries. During inactivity or
when no fresh valid prediction exists, use the existing motion-based fallback.
The policy supports expiry and distinct-sequence confirmation. Keep the
existing default provider and stabilization behavior unchanged.

Before production, collect labeled desktop sessions and compare mappings on
paired compatible windows. Report per-class metrics, macro F1, confusion
matrices, coverage, excluded windows and latency with participant/session
separation. Verify multi-monitor and mixed-DPI behavior natively. Review
privacy, event semantics, fallback and operational gates before activation.

## Phase 3 experimental inference architecture and gates

The opt-in passive entry point `scripts/experimental_inference.py` connects
the Windows hook to the bounded LiveFeatureWorker, causal 46-feature
windows, a latest-only asynchronous inference worker, and PredictionAdapter.
It requires one monitor and stops on geometry changes or input overflow.
The hook only enqueues and always passes input through. No prediction
provider is connected to Kalman control. The default desktop startup has
no new model, hook or download behavior.

After release approval and configuration, run
`python scripts/experimental_inference.py --experimental-inference --seconds 30`
for cached offline observation. Add `--allow-download` only when the
configured immutable Hub deployment is authorized. Without configuration
the command exits before starting a hook. Output reports label, optional
confidence, latency, rejected/expired windows, failures and dropped work.

### Contract

- Schema 1.0.0 has exactly the ordered 46 columns in FEATURE_COLUMNS_V1
  and models/feature_columns.json. The run's feature_order matches.
  Named inputs must match the full order. The backend supplies a float64
  pandas frame with those names. Infinity and nonnumeric values are
  rejected; NaN is reserved for fitted median imputation. All-missing
  windows are rejected.
- Label schema 1.0.0 maps Navigation, Clicking, Dragging and Idle by
  string to navigation, clicking, dragging and idle. Do not infer numeric
  IDs from list position. The fitted classifier's classes_ determines
  probability column order.
- Current training factories use median imputation and StandardScaler
  for logistic regression, KNN and LinearSVC. Random Forest uses median
  imputation only. The historical manifest describes scaling for SVM
  only, so obtain the fitted pipeline's authoritative metadata before
  approving any artifact. The backend validates the pipeline and passes
  raw ordered features through it once.
- Probability is the predicted class's predict_proba value when available.
  LinearSVC decision scores are not probabilities and confidence is absent.
  Probability is not proof of calibration or desktop accuracy.
- Results expire relative to the feature window end. The experimental
  default TTL is 0.5 s. Future, all-missing and expired windows are
  rejected; slow results that expire during inference are discarded.
  Stop and failure invalidate cached predictions. Idle produces no invented
  samples and the existing stabilization fallback remains independent.

### Required release metadata and approval

Obtain explicit owner approval of a specific artifact, SHA-256, size, run ID,
source revision and dirty-tree details, dataset provenance and permitted
model use/distribution, evaluation evidence, exact fitted preprocessing,
class strings and dependency lock including Python, SciPy and transitive
runtime dependencies. Confirm the actual pipeline has feature names and
46 inputs. The latest run's recorded RF artifact is missing. Its expected
digest and size appear in PROJECT_AUDIT.md. Ask the owner to supply the
matching approved bytes or approve a separately identified alternative.
A local hash match alone does not establish trust. Joblib deserialization
can execute code.

For the Hub supply owner/name repository ID, immutable 40-hex revision,
artifact filename, trusted SHA-256 obtained independently of the Hub,
model version and complete exact dependency pins. Supply a separately
trusted `model_metadata.json` with model_version, feature_schema_version,
label_schema_version, feature_order, lowercase class_labels, estimator,
pipeline_steps and probability. Include both files and their trusted
hashes in ModelDeploymentConfig. The release-controlled
MODEL_DEPLOYMENT_CONFIG remains None. The backend checks exact runtime
versions and the manager verifies files before loading.

The existing manager supports per-user AppData storage, progress callbacks,
cancellation, retry after failure, and verified offline cache reuse.
Download requires explicit permission. First-launch and Settings currently
show lifecycle status only. Installation actions are not wired into those
screens. Hub access and a real download have not been verified.

### Readiness

Experimental wiring is verified with test doubles. Actual model loading
and native live predictions remain blocked by approval, trusted metadata,
compatible dependencies and deployment configuration. Once those gates
are satisfied, validate a controlled single-monitor session and evaluate
labeled desktop traces for coverage, per-class F1, confusion, latency and
fallback behavior. Multi-monitor and mixed-DPI validation remain pending.
Phase 4 ML–Adaptive Kalman control is blocked pending actual model
validation, confidence/fallback policy approval and explicit activation
authorization. No production behavior changed.


## Phase 3.1 / 3.2 gate review

The nominated local RF now matches the run manifest and owner-supplied
size and digest. The manifest and desktop schema agree on 46 ordered
features and four label names. The recorded preprocessing is median
imputation for RF. The artifact record still marks provenance and approval
UNVERIFIED and identifies a dirty source tree.

The desktop environment differs from the recorded Python, scikit-learn,
NumPy and pandas versions. The manifest omits SciPy and threadpoolctl.
The configured package index could not resolve the recorded scikit-learn
version. Do not load the artifact in the current environment. Obtain a
trusted complete training lock and compatible isolated environment, and
resolve provenance before loading. The original held-out feature CSV is
absent at its recorded path.

Stored RF predictions reproduce the manifest metrics and confusion matrix
across 54542 rows. This does not reproduce inference. Fitted preprocessing,
class order, probabilities, latency and memory remain unverified.

Run python scripts/inspect_model_inventory.py --final-rf-preflight for
the non-loading checks. It currently exits nonzero. The existing passive
command is python scripts/experimental_inference.py --experimental-inference
--seconds 30. It exits before starting a hook while deployment is
unconfigured. Enable it only after the validation gates pass. Move the mouse,
click, drag and rest during the approved passive session. Quiet input may
produce no fresh window, and predictions expire normally.

Phase 3.2 and Phase 4 remain blocked. No model loading, live inference,
production activation or Kalman control was enabled in this review.


## Shared environment alignment

The shared .venv now runs Python 3.12.10 with scikit-learn 1.9.1,
NumPy 2.5.3, pandas 3.0.5 and joblib 1.6.0. SciPy 1.18.1 is a tested
compatible choice. The training run did not record SciPy or threadpoolctl.
The official PyPI Windows wheels resolved with the existing Qt and desktop
pins. The previous environment is preserved at .venv-before-ml-alignment
and its package snapshot is in requirements/desktop-environment-before.txt.

The isolated environment passed uv pip check, 136 filter tests and 125
desktop tests. The shared environment passed pip check and a passive
offscreen startup check. This establishes dependency and startup
compatibility. It does not establish fitted model compatibility.

Phase 3.1 model loading and Phase 3.2 remain gated by trusted provenance.
The matching artifact and manifest still carry UNVERIFIED provenance and
a dirty source revision. Obtain independently trusted training/export
evidence and the held-out feature data before actual inference validation.
No model was loaded and no live inference was enabled.


## Final Random Forest validation and experimental observation

The owner confirmed that the ML teammate personally performed the final training
run and authorized deserialization of the artifact with SHA-256
072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8
for experimental inference. The original manifest retains its historical
UNVERIFIED fields and dirty source revision 747464f1b9c3c0b606f60e418259ec56ee7c9586.
The confirmation establishes the authorized origin for this experiment.
The dirty tree limits exact historical reproducibility.

The model (221854034 bytes), training CSV (73402320 bytes) and test CSV
(37521142 bytes) match the supplied hashes and original manifest. The
training and test hashes are fd8f705748c55ec6e717bcfba5880eef68ed68efe3bd625c2e5dd198624c5b27
and 0914b69afdaa5aaf49c9faeec5e06ab6365d483c0831f96e4397ec93c6be7527.
The datasets contain 53 and 13 participants respectively, with zero overlap.
The ordered 46 features match the desktop contract. The serialized pipeline
contains a fitted median SimpleImputer and RandomForestClassifier with
300 estimators, random_state 42 and balanced_subsample class weights.
Class order is Clicking, Dragging, Idle, Navigation. Probability columns are
mapped through the estimator class order.

Fresh predictions on 54542 held-out windows match all 54542 saved predictions.
Accuracy is 0.9497634850, balanced accuracy 0.9309919904, macro precision
0.9574517161, macro recall 0.9309919904 and macro F1 0.9425873689.
All recorded metrics agree within floating point tolerance. The confusion
matrix in Navigation, Clicking, Dragging, Idle order is
[22167,304,219,0], [763,17841,80,0], [407,921,5284,0], [0,46,0,6510].
Per-class F1 is 0.963217, 0.944068, 0.866585 and 0.996479 respectively.

On the aligned Windows environment, loading took 2.004 seconds. Process
working set increased from 149577728 to 374808576 bytes. First probability
prediction took 1.579 seconds. Across 30 warm single-window calls, mean was
142.47 ms, median 137.19 ms, p95 167.03 ms and maximum 172.84 ms.
Throughput was 7.02 windows per second. The feature stride is 100 ms, so
the latest-only queue may replace windows when inference falls behind.
Measurements are specific to this machine and include probability calculation.

The desktop offers explicit experimental observation for the authorized local
file. The existing feature worker, inference worker and prediction adapter
remain independent of stabilization. A local manager verifies the pinned
size and digest before loading. Hub configuration remains separate. The
passive diagnostic uses a single monitor and never starts cursor output.
Native live observation and mixed DPI behavior remain unverified.


### Verification and native observation

The filter suite passed 136 tests. The desktop suite ran 129 tests with
128 passing and one opt-in actual-model test skipped. The opt-in run passed
all four local observation tests, including actual model loading, prediction,
expiry and restart. The offscreen desktop startup check confirmed that
observation and stabilization start off. Dependency consistency passed.

Run the passive Windows diagnostic from the repository root

    .\.venv\Scripts\python.exe .\scripts\experimental_inference.py --experimental-inference --seconds 30

Use one monitor. Move the pointer across the screen for navigation, click
repeatedly, then hold a mouse button while dragging. Leave the pointer still
for idle. Watch the label, confidence, latency, prediction age, rejected
windows, expired windows and dropped work. A stationary pointer may produce
no fresh window because the live stream does not synthesize idle events.
The diagnostic only observes input. Native live predictions remain unverified
until this manual check is performed.

For desktop observation, open ML Assistance and select Start experimental
observation. Stop it from the same page. This does not enable stabilization
or connect predictions to filter parameters. Phase 4 needs separate approval
and native validation evidence.

A second complete validation run also matched all 54542 predictions. It
measured 0.767 seconds to load, 150392832 to 374587392 bytes of working set,
0.349 seconds for the first probability call, and 111.0 ms mean, 111.2 ms
median, 117.3 ms p95 and 123.8 ms maximum over 30 warm calls. Throughput was
9.01 windows per second. Timings vary between runs.

## Phase 3.3 experimental reliability

The passive diagnostic starts its activity duration after model readiness.
Run from the repository root with one monitor

    .\.venv\Scripts\python.exe .\scripts\experimental_inference.py --experimental-inference --seconds 120 --startup-timeout 60 --guided

Follow the announced Navigation, Clicking, Dragging and Idle periods. Allow
time for the 500 ms windows to transition between activities. The final
summary counts completed and published predictions by class, replacements,
rejections and expirations. Periodic lines show the latest fresh prediction.
The startup timeout bounds the diagnostic wait. A deserialization already
running on the worker cannot be forcibly interrupted safely.

Local loading verifies the pinned artifact immediately before deserialization.
No feature requests are queued before readiness. Raw event loss stops the
observer, while pending feature and inference windows use bounded latest-only
queues. The original freshness threshold and feature schema are unchanged.
Live event silence cannot generate new idle windows because the training
pipeline uses event records. Stationary records in a controlled test validate
the feature representation only.

The actual-model controlled event test produced four expected predictions
per context. The focused inference and feature suites passed 48 tests.
Native live behavior, queue pressure and expiry still require a guided
Windows run. Phase 4 remains pending.

## Phase 3.4 experimental runtime

Local inference uses one tree worker and submits at most every 200 ms.
The full held out comparison matched all 54,542 predictions and probabilities.
A local queue benchmark showed lower latency and fewer replacements than
the saved parallel setting. Native performance remains to be measured.

The observer derives Idle from one second of physical silence only when
capture health, cursor position and released button state are confirmed.
It reports no model confidence for that context. A held button or unknown
capture state prevents inactivity classification. Predictions from before
resumption cannot replace the current context.

Run the passive guided diagnostic with one monitor

    .\.venv\Scripts\python.exe .\scripts\experimental_inference.py --experimental-inference --seconds 120 --startup-timeout 60 --guided

Progress goes to stderr and the final JSON goes to stdout. Follow each
announced activity. The summary includes per activity counts and sampled
availability, warning and error counts, queue statistics, inactivity entries
and worker shutdown status. Activity periods describe the instructions
shown to the operator and do not provide ground truth.

Native validation of the updated diagnostic remains pending. Check the
shutdown fields, warnings, availability during idle and held button
behavior. Phase 4 requires separate review.

## Phase 4 experimental integration

The guided native reliability checks passed with 414 normal and 429 tremor-like
published predictions. Mean latency was 90.75 ms and 96.96 ms respectively.
Availability varied by activity and guided labels do not establish accuracy.
The updated audit records the native evidence and remaining limitations.

The desktop offers a session-only opt-in on ML Assistance. Starting
stabilization with the option selected connects the existing asynchronous
inference service through a snapshot bridge to ContextAwareAdaptiveFilter.
The existing ParameterPolicy selects bounded base Q/R values before RSA-KF
residual adaptation. Missing, expired, unhealthy or invalid context uses the
existing fallback. The 500 ms freshness limit and three distinct ML
confirmations remain in force. Inactivity Idle has no model confidence.

Run the desktop with .\scripts\run_desktop.ps1. Enable the option, start
stabilization and inspect the ML Assistance status and the application log
at %APPDATA%\TREMORSHIELD\logs\tremorshield.log. The log records policy
source, active label and selected Q/R when context changes. Exercise each
activity and allow context gaps. Clear the option to return to fallback or
use Ctrl+Alt+D and Emergency bypass to stop filtering. Native integrated
stabilization and tremor suppression effectiveness remain unverified.
Phase 5 remains pending.

## Phase 4.1 guided validation

The observed native recovery was an output coordinate bounds fault. The
preceding logged context was fallback. The error predates Phase 4, and
available logs do not establish why the raw coordinate was outside bounds.
Fault-only coordinate detail was added for the next occurrence. Begin
guided testing with startup and stabilization disabled. Native integrated
validation and quantitative effectiveness remain unverified.


## Phase 4.1 native retest

The 12:41:16 pipeline exception was not recorded, so its cause remains
unconfirmed. Subminimum event intervals can reproduce a filter validation
error in portable tests. The runtime now handles these intervals without
changing filter mathematics and logs unexpected exceptions with tracebacks.

The 12:41:24 output fault involved both filtered and raw positions outside
the reported desktop. The underlying source of the invalid raw point is
unconfirmed. Raw boundary checks now pass such input through natively and
record rate-limited diagnostic evidence. Valid raw points remain available
for filtered-position fallback. Test independent stabilization with ML off
and Balanced smoothing before any ML-assisted testing. Phase 5 remains pending.

Automated validation passed: 143 filter tests and 19 focused desktop/ML
integration tests, including the authorized local model. Native retesting
remains pending. Begin with normal movement, ML disabled and Balanced
smoothing. Stop on recovery and collect the application log.


## Phase 4.1 display-aware protection

The shared reader enumerates physical monitor bounds, virtual geometry and
effective DPI. A background cache refreshes layout every two seconds and DPI
every fifteen seconds, with earlier refresh after invalidation. Hook checks use
cached monitor membership. Output checks live virtual metrics and monitor
membership before sending input. DPI metadata does not rescale physical pixels.

Invalid filtered positions use valid raw input. Invalid raw input, monitor gaps
and unavailable geometry skip injection. Held gestures pass through until
release. Existing output fault protection remains active. Filter mathematics
and the ML schema are unchanged.

Read-only Windows geometry discovery and cache refresh succeeded on the
available 1366 by 768 single-monitor desktop at 96 DPI. Simulated tests cover
other resolutions, negative origins, gaps, scaling metadata, layout changes,
rapid movement, button sequences and ML context. Native interactive testing
of the corrected pipeline, mixed DPI and multiple monitors remains pending.


## Phase 4.1 directional movement investigation

The native log at 13:27 recorded 548 invalid raw positions and 154 coordinate
fallbacks, with zero output failures and ML disabled. It contains no velocity
or per-event trace, so the exact cause of the reported native motion remains
unconfirmed.

Replay of the actual a02810a runtime showed that subminimum intervals could
inject the latest raw point while the Kalman state remained at an older point.
The next filtered output could move backwards. A 30-event, 0.4 ms interval
replay produced 9 opposite-axis steps and a 450 px output path for 58 px of
raw travel. The corrected runtime holds output for subminimum events, retaining
the actual elapsed time since the last filter update. The same replay produced
0 opposite-axis steps and a 10 px path. Its mean raw deviation increased from
7.13 to 23.40 px, so responsiveness needs native review.

Filtered-position fallback now uses the matching event's raw position and
resynchronizes motion state on the next update. Motion resynchronization
preserves the live context provider and policy. Existing boundary checks,
filter equations and Balanced Q=600, R=4 remain unchanged.

Replay through b834a1c matched the corrected runtime for slow, rapid,
vertical, diagonal, reversal and stop/start sequences at normal intervals.
Both had 5 opposite-axis steps during the reversal. Baseline bypassed on
subminimum and repeated timestamps and invalid coordinates. The corrected
runtime retains boundary protection and still bypasses on repeated timestamps.
Replay uses synthetic absolute positions and relaxed wall-clock limits, so it
does not reproduce the Windows cursor feedback loop or establish native
responsiveness. Run scripts/compare_runtime_motion.py with --baseline b834a1c
or --baseline a02810a for per-case metrics.

An opt-in bounded trace is available through TREMORSHIELD_MOTION_TRACE_PATH.
It retains up to 16384 hook and worker records in memory and writes a new
JSONL file on clean runtime shutdown. It records raw positions, timestamps,
injection flags, displacement, elapsed and effective intervals, prior-state
prediction, velocity, filtered and final output positions, decisions, resets
and Q/R. Coalesced moves have hook records only. The trace contains pointer
coordinates and should be kept private. Native integrated movement remains
unverified. Begin with normal movement, ML disabled and Balanced smoothing.

Automated validation passed 151 filter tests and 30 focused desktop/ML tests.
No native cursor injection was used in automated tests.


## Phase 4.1 native directional trace investigation

The saved 13:41 trace contains 4,122 worker records. The log reports one
processing_delay_bypass at 13:42:04.573, with zero output failures, stale
samples or queue overflows. The existing wall-time limit is 25 ms. The old
trace did not record processing duration or thread CPU time, so the source
of that delay cannot be determined from this capture.

A concrete excursion occurred at sequence 7354. The previous injected point
was (840,312), the raw point was (839,312), and the filtered output was
(1208,230). The interval was 148.35 ms and the previous velocity was about
(4510,-967) pixels per second. This is below the existing 200 ms gap reset
limit. Extrapolation retained motion across a pause and produced a large
opposing movement. The trace had no subminimum worker intervals or
subminimum-hold decisions. Ten boundary fallbacks were recorded. Balanced
Q=600 and R=4 were unchanged.

Across consecutive recorded outputs, the median raw displacement from the
previous injected position was 9.06 px and the median output step was 3.61 px.
These hook positions are desktop coordinates, not independent physical
device deltas. The median projected gain was 0.26. Some direction-opposed
steps occurred, including the 377 px excursion above. The earlier 10/58 px
synthetic result is consistent with possible suppression but is not a native
measurement. Idle gaps can change the filter's behavior without proving a
specific physical mouse lift.

The runtime now detects a gap longer than twice the median of up to 32 recent
worker intervals, after at least three intervals. If the rounded output moves
against the raw displacement or farther than that displacement, it uses the
validated raw sample and resynchronizes motion state on the next update.
This targets discontinuous extrapolation after a missed cadence interval.
The cadence window and guard can affect responsiveness and require native
verification. Existing filter mathematics, Q/R, display bounds and the
25 ms safety bypass remain unchanged.

Future opt-in traces include processing wall time and thread CPU time.
A delay warning records wall time even without tracing. CPU time is collected
only with tracing enabled. Native verification of the correction remains
pending. Automated checks passed 152 filter tests and 30 focused desktop/ML
tests without native cursor injection.

### Phase 4.1 timing follow-up

The latest native bypass was caused by the 25 ms processing guard. The
46.079 ms interval was not captured with per-stage timings. Instrumentation
now separates motion analysis, context/reset, policy and Kalman wall time,
with queue wait and opt-in output timings recorded separately. See
PROJECT_AUDIT.md for evidence and limitations. Native retesting remains pending.

Verification passed 153 filter tests and 28 focused desktop tests (3 skipped).
Full desktop discovery was interrupted after it did not finish. The focused
context test now respects the existing minimum sample interval.

### Phase 4.1 timing follow-up

The native bypass was localized to the Kalman update wall interval. The
individual operation and scheduling contribution remain unverified. Trace
retention now freezes at a processing-delay bypass. See PROJECT_AUDIT.md.

### Phase 4.1 latency follow-up

Benchmarks and optional operation-level timing were added. Native CPU versus
scheduling attribution remains pending. See PROJECT_AUDIT.md for results.

### Phase 4.1 native gate follow-up

Snapshot conversion overhead was reduced and benchmarked. A simulated run
still exceeded the safety limit. Native Phase 4.1 retesting remains pending
before Phase 4.2 ML-assisted validation. See PROJECT_AUDIT.md.

### Phase 4.1 status and next gate

Functionally implemented with unresolved runtime reliability limitations.
Full pass is withheld. Complete native single-click, double-click and drag
tests before supervised Phase 4.2 validation of actual inference and policy
adaptation. The 17:49 trace confirms a processing-delay bypass at sequence
1890. See PROJECT_AUDIT.md for timings and limitations. Packaging remains
pending native functional validation.

### Phase 4.1 reliability correction

Removed an intermediate diagnostic snapshot and made detailed timing opt-in.
Native reliability remains unverified. Verify basic movement and click
reliability before drag and supervised Phase 4.2 ML tests. See PROJECT_AUDIT.md.

### Phase 4.2 final functional verification

Integrated inference and Q/R selection were observed in native logs.
Background bridge diagnostics and clearer model/context status are now
implemented. The 500 ms expiry and three-prediction confirmation policy
remain in force. See PROJECT_AUDIT.md for diagnostic scope and limitations.

Run scripts/run_desktop.ps1 from the repository root. Enable experimental ML
and start stabilization, then supervise navigation, clicks, dragging, idle,
context transitions, ML off/on and emergency bypass. Restart stabilization
when enabling ML. Review the session summary after stopping stabilization.
Check active Q/R and fallback reasons alongside observed cursor control.

Native verification of the revised status and movement-time estimates is
pending. Prototype packaging requires approval and a successful supervised
functional check. No EXE rebuild or push was performed.

### Phase 4.2 delivery follow-up

Prediction publication now wakes the background bridge. Periodic capture
checks remain in place, and overlapping input no longer discards a valid
health update. Idle confirmation still requires a matching position and
released buttons. Session reset clears the cached policy decision.

Run .\scripts\run_desktop.ps1 from the repository root for supervised
verification. Enable experimental ML, start Balanced stabilization, and
check navigation, clicking, dragging, idle and transitions. Stop
stabilization to record the session summary in the application log.
Compare steady_active_s and steady_fallback_s against steady_movement_s,
alongside delivery age, queue wait, inference latency and reset reasons.
Observe cursor control and any safety bypass. The old session lacks a
steady-state split, so a matched before/after session is needed for a
strict comparison. Do not package until native verification is reviewed.

### Phase 4.2 prototype closeout

Native ML-enabled testing on the documented machine supports functional
prototype verification. The 19:00 session estimated 81.20% steady
movement with active ML and 18.80% fallback. A later session had a safe
processing-delay bypass. See PROJECT_AUDIT.md for session boundaries,
ML-off evidence limits and outstanding validation.

Packaging is not ready for a standalone release. The current spec lacks
explicit live-feature dynamic imports, schema data and a frozen-safe
model location. Select a verified model distribution, include dependencies
and metadata, then obtain approval to build on Windows. Test on a clean
machine with no source tree, including missing/corrupt model fallback,
startup defaults, tray, shortcuts, cursor control and emergency bypass.
No EXE was rebuilt or pushed.

### Standalone prototype packaging

The one-directory Windows build succeeded using
.\scripts\build_desktop.ps1. Copy the complete
07_DESKTOP_APPLICATION/dist/standalone/TREMORSHIELD directory.
The bundled model was verified before build and before frozen loading.
Local isolated model and offscreen GUI smoke checks passed. See
PROJECT_AUDIT.md for sizes, hashes, warnings and exact verification scope.
Independent Windows testing and supervised native cursor validation remain
pending. No installer was built. No public distribution was performed.
