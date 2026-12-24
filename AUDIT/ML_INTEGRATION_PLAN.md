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
