# Desktop–ML integration plan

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
