# Adaptive Kalman and desktop development plan

Branch: `feature/adaptive-kalman-desktop`
Status: Stages 1–4 and 6 implemented; Stage 5 partially implemented (native behavior unverified); Stages 7–9 remain planned, 2026-12-13
Scope: Phase 06 filtering foundation and future Phase 07 desktop development. Offline adaptive filtering and a mock-tested Win32 I/O prototype are present; desktop app, live ML integration and real-time model prediction are not implemented. Work in `05_ML_MODELS` is independent and must not be modified by this branch.

## Readiness and boundaries

This branch can build and validate the filter core using deterministic synthetic labels/trajectories and task-driven calibration without waiting on live inference. It also contains an optional disabled-by-default native input/output prototype behind a portable worker controller. Native behavior is not verified and there is still no desktop UI/packaged application. The ML phase presently exposes an offline CSV prediction CLI returning only hard labels; it does not yet offer a streaming inference interface or calibrated classifier confidence, and model provenance/manifest availability remains unresolved. Therefore:

- Build against a small typed interaction-context contract and a simulated provider first.
- Do not import training/windowing scripts from the filter hot path or claim live ML integration.
- When the ML branch publishes a stable inference contract, add a narrow adapter and contract tests without editing that branch.
- Keep model artifacts and ML dependency pins out of the core filter package.
- A production release remains gated on input/output safety, measured responsiveness, user-controlled bypass, and desktop packaging decisions.

See [architecture and module interfaces](ARCHITECTURE.md) for detailed contracts and existing-code findings.

## Implementation evidence

### Stage 1 — typed contracts, validation and replay: implemented

- Added immutable data records and validation in `src/tremorshield_filter/types.py` for `MouseSample`, `InteractionContext`, `MotionMetrics`, `FilterParameters`, and `FilterResult`.
- Added `SampleSequenceValidator` and immutable `ReplayTrajectory`/`ReplayFrame` in `replay.py`. Replay accepts manually constructed samples or a CSV with `timestamp_s,x_px,y_px,sequence` and optional `buttons,injected` columns. Each replay pass is deterministic and timestamp-preserving.
- Strictly increasing sequence and timestamp are enforced inside a segment. A configured `max_gap_s` annotates a gap as `TIMESTAMP_GAP` and starts a new segment at that sample. `reset(reason)` explicitly starts a new segment and permits a new sequence/time baseline. Coordinate jumps have no automatic threshold; callers must invoke an explicit reset until that threshold is decided.
- Added `synthetic.add_synthetic_tremor`, a lazy fixture adapter that calls phase 03 `tremor_model._unit_normals` and `generate_tremor` with a seeded NumPy generator. It adds no dependency to the normal contract/replay path. The adapter is for test fixtures only; it emits no activity label or inference.
- Verified with Python 3.11. The phase 06 test command below passed 15 tests, including invalid/nonfinite values, labels, source, parameter ranges, timestamp/sequence ordering, gaps, explicit reset, CSV replay determinism, and seeded generator determinism.

```powershell
& '~\AppData\Local\Programs\Python\Python311\python.exe' -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v
```

Current contract decisions for this stage: parameter records use a positive finite scalar `process_noise` and positive `measurement_noise_px2`; matrix/covariance shape and positive-semidefinite validation belongs with the selected Kalman state model. Confidence is optional and constrained to a normalized `[0,1]` value if supplied, but Stage 1 does not calculate or claim an Interaction Confidence Score. Input coordinates remain caller-defined pixels; no desktop/browser coordinate conversion is assumed.

### Stage 2 — motion analysis, standard Kalman and EMA: implemented

- `analysis.MotionAnalyzer` calculates causal `dx/dy`, elapsed time, scalar speed and signed speed-difference acceleration. History is bounded and resets explicitly or when caller-configured `max_dt_s` is exceeded. Tremor energy fields stay `None`; no unselected frequency cutoff or clinical interpretation is implied.
- `filters.StandardKalmanFilter` implements the 4-state constant-velocity model with actual-dt transition, continuous white-acceleration process noise, isotropic position observation noise, solve-based Kalman gain, Joseph covariance update, finite/symmetry/PSD checks and controlled reset/error behavior.
- `filters.EmaFilter` is an independent baseline. Its alpha is the input weight at 1/60 s and is time-normalized for each actual sample interval. No cascade is applied.
- `ReplayObservation` preserves intended coordinates separately from observed coordinates. The CSV replay contract now optionally accepts `intended_x_px,intended_y_px`.
- `experiments/run_comparison.py` runs 13 seeded scenarios and produces [machine-readable Stage 2 results](experiments/results/stage2_reference_comparison.json). Metrics include RMS/max position error, sample-domain second-difference residual energy, time-shift tracking lag, endpoint overshoot/settling when an intended hold exists, and measured mean/p95 update time. Definitions and limitations are embedded in the JSON.

Example RMS errors from the recorded synthetic run (raw / EMA / standard Kalman, px): stationary noise `1.24 / 0.60 / 0.65`; synthetic tremor `0.67 / 4.50 / 0.35`; fast intentional movement `0.00 / 18.68 / 0.80`; sudden step-and-hold `0.00 / 12.55 / 14.75`. This shows a stability/responsiveness tradeoff in these fixtures, not a universal ranking or real-user efficacy claim. Kalman timing in this local Python 3.11/NumPy 2.4.0 run ranged approximately `0.26–0.94 ms/sample` by scenario mean, with one timing outlier, and is not a target-machine guarantee.

Verification on Python 3.11, NumPy 2.4.0 and pandas 2.3.3:

```powershell
python -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v
python -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_comparison.py
```

Both completed successfully: **33 Phase 06 tests passed** (all 15 Stage 1 tests plus Stage 2 coverage), and the experiment runner wrote 13 scenario reports.

### Stage 3 — residual-adaptive Kalman and context policy: implemented, experimental

- Added `filters.AdaptiveKalmanFilter` as a separate RSA-KF strategy based on Chen & Tu, “Robust self-adaptive Kalman filter with application in target tracking” (2022), [DOI 10.1177/00202940221083548](https://doi.org/10.1177/00202940221083548). The method uses pre-fit innovation magnitude to calculate `Omega`; R adaptation uses the previous post-fit residual and previous corrected covariance; Q adaptation uses the current post-fit residual after correction. It retains the Phase 06 2D constant-velocity state and actual `dt`; scalar trace projection of the paper's matrix Q candidate back to the continuous-white-acceleration template is a repository-specific variable-interval adaptation, not a paper equation.
- Configured Q scale `[0.05,20]`, R eigenvalue scale `[0.25,25]`, finite/symmetry/PSD checks, Joseph covariance update, and reset-on-numerical-failure are implemented. These bounds and initialization choices are provisional. No cursor-specific performance claim follows from the target-tracking paper.
- Added `ScriptedContextProvider`, `ParameterPolicy` and `ContextAwareAdaptiveFilter`. Manual/simulated contexts only are supported here. Context mapping is centralized, bounded, rate-limited (10% per sample) and hysteretic (3 confirmations); stale/missing labels use fallback. Navigation and idle are neutral; clicking/dragging profiles are experimental. Context never enters the RSA-KF math, and EMA remains a separate comparison path.
- `experiments/run_stage3_comparison.py` replays five methods across 18 seeded scenarios and records adaptation/covariance history in [stage3_reference_comparison.json](experiments/results/stage3_reference_comparison.json). Scenarios include context transitions, stale/missing/incorrect labels and rapid flips. Findings are mixed and scenario-dependent; smoothing can reduce generated tremor error but increases lag/error in intentional fast or sudden motion. The results are simulated fixtures, not clinical efficacy, real-user benefit, or proof of Windows real-time behavior. Timing in JSON is local and machine-dependent.
- Verification after the final pre-fit/post-fit residual distinction correction: **13 Stage 3 tests passed**; the full Phase 06 suite passed **46 tests**. The seeded Stage 3 runner wrote **18 reports**. The tests cover all four labels, context provenance/expiry/fallback, parameter bounds and switching, residual Q/R adaptation, covariance diagnostics, resets/gaps, pipeline behavior and comparison artifact structure.

```powershell
& '~\AppData\Local\Programs\Python\Python311\python.exe' -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v
& '~\AppData\Local\Programs\Python\Python311\python.exe' -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_stage3_comparison.py
```

No ML model, training/data/results path, Windows hook, or desktop UI was changed or integrated. Keep later stages planned.

### Remaining stages

Stage 5 is partially implemented and native behavior is NOT VERIFIED. Stage 6 calibration is implemented and only synthetically exercised; no user efficacy or clinical validity is established. Stages 7–9 below remain planned. Stage 1–6 mock/synthetic evidence does not establish real-user filter quality, target-machine real-time performance, live ML integration, native hook/output correctness or desktop safety. Recorded-data validation remains BLOCKED until an approved consented dataset is supplied.

## Recommended directory structure

```text
06_ADAPTIVE_KALMAN_FILTER/
  ARCHITECTURE.md
  DEVELOPMENT_PLAN.md
  src/tremorshield_filter/
    __init__.py
    types.py                 # samples, labels, metrics, parameters, results
    analysis.py              # causal motion metrics and tremor diagnostics
    comparison.py            # raw/EMA/Kalman metrics
    experiments.py           # seeded scenarios and JSON result writer
    confidence.py            # optional, only after score semantics are agreed
    context.py               # context-provider protocol and simulator adapter
    policy.py                # bounded label/metrics to parameter mapping
    pipeline.py              # deterministic coordinator
    calibration.py           # task-driven calibration session and metrics
    personalization.py       # bounded calibration-to-parameter estimator
    profiles.py              # versioned JSON profiles and atomic persistence
    calibration_experiments.py # seeded synthetic profile/replay evaluation
    filters/
      base.py
      kalman.py              # standard constant-velocity baseline
      adaptive_kalman.py
      ema.py
  configuration/
    defaults.toml            # after parameters and validation ranges are chosen
  tests/
    test_calibration.py      # state, metrics, profiles, policy integration
  experiments/
    CALIBRATION.md
    run_stage6_personalization.py
  examples/
    simulate_trajectories.py # optional offline comparison/plot entry point
07_DESKTOP_APPLICATION/
  backend/tremorshield_desktop/
    lifecycle.py
    queues.py
    windows_input.py         # chosen Windows-only capture adapter
    cursor_output.py
    settings.py
    diagnostics.py
  frontend/                  # selected UI framework, separate from processing
  integration/
    prediction_adapter.py    # only after the live ML contract is published
  tests/
  packaging/
```

This is the evolving target layout. The Stage 1/2 filter core is independently importable and desktop Windows adapters remain outside its package.

## Dependency requirements

- Stage 2/6 core: Python standard library plus the existing NumPy dependency for Kalman matrix operations and the existing optional spectral diagnostic. Stage 6 adds no runtime dependency; JSON, atomic file replacement, statistics and timestamp handling use the standard library. Do not require model-loading/training packages in the filter runtime.
- Existing `scipy` may be used for offline spectral analysis only if needed. Keep it out of the runtime hot path unless profiling and implementation justify it.
- Do not add pandas, scikit-learn, joblib, Matplotlib, FastAPI, WebSockets, or Hugging Face dependencies to the filter core. The current prediction script's pandas/joblib/model loading belongs behind a future adapter/process boundary.
- The UI toolkit is PySide6 Essentials; Windows hooks use the existing narrow ctypes adapter. Keep module dependency groups under the repository-level `requirements/` directory and use the shared root `.venv`.
- Avoid a process/network service boundary until target latency and packaging constraints establish a need; the module interface already allows an adapter to live in-process or across a worker boundary.

## Implementation sequence and acceptance evidence

### 0. Resolve core conventions

Confirm coordinate units/DPI/multi-monitor origin, monotonic clock and reset semantics, allowed mouse events/buttons, supported Python/Windows versions, and safety/bypass behavior. Record parameter units and decide which diagnostics are observable. No classifier dependency is needed.

### 1. Typed records and deterministic replay — implemented

Evidence is listed above. Follow-up: decide a coordinate-jump policy and whether sequence values may wrap within a device session.

### 2. Motion analysis and reference filters

Implemented; evidence and measurements are recorded above. Production parameter tuning and a defensible tremor frequency-band estimator remain open.

### 3. Adaptive policy and adaptive Kalman — implemented (experimental)

Implementation and evidence are recorded in Stage 3 above and the architecture document. Follow-up tuning requires more representative, consented recordings and target task/latency criteria; do not present the current policy values as validated defaults. The scripted provider is explicitly test/demo-only and is not an inferred label source.

### Stage 4 — experimental validation, recorded replay and ICS decision: implemented with recorded-data validation blocked

- The five-method replay harness (raw, EMA, standard Kalman, RSA-KF and context-aware adaptive) processes identical immutable timestamped frames and reset boundaries. Reports preserve optional intended coordinates independently, source-classify trajectories, and report RMS error, sample-domain high-frequency residual energy, tracking lag, overshoot, settling, max deviation, mean/p95 latency, adaptation history and covariance validity.
- Added equal-weight scenario aggregate means/medians with per-metric scenario counts, plus adaptive covariance/Q summaries. Reproducible seeded runner writes [stage4_validation.json](experiments/results/stage4_validation.json), combining the 18 Stage 3 fixtures with a curved-path case (19 total). Timing is reported but is machine-dependent; aggregate synthetic results are not user efficacy evidence.
- Added `RecordedTrajectory` and `run_recorded_comparison.py`. A sidecar requires dataset/source fields, distinct pseudonymous participant/session identifiers, explicit consent, allowed use, coordinate-space and monotonic-clock descriptions, and optionally a SHA-256 checksum. CSV replay preserves timestamp and validates finite coordinates, sequence/time order, explicit reset markers and paired intended fields. The report retains provenance/hash and never treats observed positions as intent. Temporary generated test CSVs verify loader behavior but are not participant data. **Recorded validation status: BLOCKED**; this workspace has no approved consented recording. No recordings were fabricated or added.
- Added an optional offline NumPy spectral descriptor requiring an explicit band. It computes sampling regularity, Nyquist and duration-based resolution; refuses insufficient/irregular/out-of-band/narrow-bin data; linearly detrends each axis; applies a Hann window; and reports one-sided periodogram band energy per axis and combined. The 5–7 Hz validation band is only a probe around the synthetic generator's 6 Hz fixture and is not clinically selected. Spectral values are descriptive coordinate energy only. Real-time `MotionMetrics` tremor fields remain unavailable, and no SciPy dependency was introduced.
- **ICS decision: deferred/unavailable.** No construct definition, independent annotations/outcome or calibration data exists; a weighted score would be arbitrary and could not be interpreted or validated. `FilterResult.confidence_score` remains `None`; future classifier confidence is separate. Calibration needs a defined target, consented independent labels, pre-registered features and participant/session-held-out calibration/generalization.
- Added Stage 4 tests for metadata/consent/hash validation, reset/gap/order/data validation, missing ground truth, sampling/spectrum cases, method consistency and metrics, aggregate/context behavior and covariance checks. Stage 4 tests passed **13/13**; the complete Phase 06 suite passed **59/59** after these changes.
- Representative seeded-run RMS errors (px) illustrate tradeoffs: synthetic tremor raw/EMA/standard KF/RSA-KF/context-aware = `0.672 / 4.496 / 0.351 / 0.378 / 0.410`; fast intentional motion = `0.000 / 18.679 / 0.796 / 3.319 / 2.753`; sudden movement-and-hold = `0.000 / 12.550 / 14.745 / 19.847 / 17.291`. Raw data is expected to win where observed equals intent; synthetic tremor fixture values do not indicate clinical benefit. On this local run adaptive filters averaged about 1.2–1.4 ms/update on representative scenarios, but p95 outliers and runtime/platform variability make this no real-time guarantee. Across 1,198 adaptive updates per adaptive method, covariance diagnostics marked all valid; configured Q scale reached its upper bound in some fixtures. Scenario averages combine different task classes and must not be used as a universal ranking.

```powershell
& '~\AppData\Local\Programs\Python\Python311\python.exe' -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v
& '~\AppData\Local\Programs\Python\Python311\python.exe' -B 06_ADAPTIVE_KALMAN_FILTER\experiments\run_stage4_validation.py
```

### 4. Recorded data and ICS follow-up

Supply/approve an appropriately consented recorded dataset with provenance metadata and determine what independently annotated intent reference exists. Run the recorded replay workflow; metrics without intention remain null. Define and calibrate ICS only after its target construct and independent outcomes have been established. Decide whether EMA remains a standalone mode or merits an independently evaluated cascade.

### Stage 5 — Windows I/O prototype: partially implemented, native behavior not verified

Added isolated `src/tremorshield_filter/windows_io/` modules. `Win32MouseInputSource` uses `ctypes`/`WH_MOUSE_LL`; `Win32CursorOutput` uses `SendInput`; both require per-monitor-v2 thread awareness. `MouseIoRuntime` calls the existing `ContextAwareAdaptiveFilter.update` on a worker. Activation is disabled by default; explicit enable/disable and Ctrl+Alt+F12 emergency bypass are present. The 512-entry default queue coalesces adjacent moves, preserves accepted transitions, and fails open on overflow while accounting for rejected/cancelled transitions. Injected flags plus a private extra-info tag prevent feedback. Stale events (>100 ms default), filter delay (>25 ms default), exceptions and queue/output failures bypass future capture; pending intercepted events are restored raw where possible. Shutdown bypasses first, unhooks capture, then drains and joins the worker.

- `Win32CursorOutput` reads the signed virtual-screen bounding rectangle through `GetSystemMetrics(SM_X/Y/CX/CYVIRTUALSCREEN)` on each output move; the output extent/origin are not hardcoded. No individual monitor enumeration, primary-monitor query, per-monitor DPI query or display-change notification is implemented. The transform uses the full bounding rectangle (including gaps), supports signed origins mathematically, and rejects out-of-rectangle inputs. The capture/output contract assumes virtual-screen physical pixels; hook and output threads request per-monitor-v2 awareness, but mixed-DPI, rotation, RDP and hot-plug behavior remain unverified.
- Coordinate mocks now cover varied desktop dimensions, left/above/right/stacked monitor bounding rectangles, signed origins, invalid coordinates and metric changes between reads. Synthetic adaptive-filter tests cover 60, 125 and 500 Hz plus irregular intervals; these validate variable-`dt` math, not device rate or Windows hook scheduling. No hardware property or laptop resolution was added to runtime defaults.
- Event acquisition is device-agnostic through the desktop low-level mouse hook; it has no physical-device ID, hardware polling-rate query, DPI/sensitivity configuration, or per-device profile. Move timestamps use `perf_counter()` and the filter computes actual `dt`; configured minimum/maximum intervals reject too-fast samples or reset on long gaps. Queue coalescing/overflow and stale-event fail-open remain the runtime's protection against rate bursts or worker lag. The core does not assume a fixed mouse polling rate.
- `ParameterPolicy` has caller-configurable bounds/profiles/base parameters, speed-dependent target Q/R and a 10% per-sample rate limit with 3-confirmation context hysteresis. RSA-KF adapts covariance using residuals within configured bounds. These are experimental hypotheses, not personal calibration: defaults do not define a universal tremor profile. No user settings persistence or calibration UI exists. Context-switch jump continuity has existing pipeline tests; it does not establish user-level benefit.
- The source requests per-monitor-v2 awareness and refuses startup when it cannot apply the context. Microsoft documents the PMv2 context from Windows 10 version 1703; the repository's stated Windows 10 version 1803 floor is conservative and remains a release-target decision. Real mixed-DPI behavior is unverified.
- 14 portable Stage 5 I/O mock/controller tests cover disabled startup, activation/re-enable reset, bypass, FIFO button behavior, overflow reconciliation, injected-loop guard, stale/delayed events, failure handling and shutdown. Seven additional portable lifecycle tests cover message-queue readiness, stop during startup, timeout cleanup, partial-hook cleanup, repeated stop, cleanup after an assertion failure, and attempting both unhooks when one fails. The native test now guarantees stop after successful start. **Native Windows behavior is NOT VERIFIED.**
- Mock timing measurement in this environment: Windows 10.0.22631.0, CPython 3.11, 120 events at 200 Hz, real `ContextAwareAdaptiveFilter`, mocked input/output. All 120 generated outputs completed; callback mean/max `39.65/193.6 µs`, queue wait mean `0.1114 ms`, filter mean `2.0239 ms`, input-to-output mean/max `2.2007/13.8473 ms`, max queue depth 1, no overflow/coalescing/stale/delay events. This is an in-process mock measurement, not native callback or hardware latency evidence.
- Output failure now disables filtering and latches `output_faulted`; future hook events pass through. The worker records primary and recovery failures separately, reports only successful raw restore calls as successful, makes one best-effort raw restore and synthetic button-release attempt, then discards/counts remaining intercepted queue events without further output. Reactivation requires `enable(acknowledge_output_recovery=True)` after the queue drains; uncertain button state blocks reactivation. This cannot guarantee recovery of an event if Windows rejects both the original and fallback calls.
- Out-of-order input now preserves the last monotonic position for worker recovery. Stale movement is dropped (consumed) to prevent cursor rewind; stale button transitions pass through and update observed button state, without replacing the ordered coordinate.
- Input sequence/timestamps are checked strictly at enqueue and sequence checked again by the worker. Event age is checked again after filter computation. Any bypass restores movement using only the latest observed raw point and reconciles queued button state to the latest native state; this can cancel click transitions, which are counted. An output gate serializes bypass against output calls without waiting for filter computation.
- New mock tests cover partial/rejected output, successful and failed raw restoration accounting, fault acknowledgement, uncertain button release, stale movement ordering, stale-in-worker events, button pressure, bypass during a blocked pipeline and shutdown during failure recovery. The complete portable suite passed **96/96** with CPython 3.12.14 after the stale-movement adjustment. No native hook/output test was run; mocks do not prove Windows acceptance, physical output recovery or button-state restoration. Stage 5 remains partial and controlled cursor testing is not approved by this test pass.

### Stage 6 — calibration and user personalization: implemented; synthetic validation only

- Added `CalibrationSession` states `created`, `collecting`, `completed` and `failed`, explicit baseline/precision/general/stationary tasks, configurable per-task sample requirements, optional duration gate, strict monotonic sample/sequence validation, injected-sample rejection, incomplete-task handling and progress reporting. Raw task samples are cleared after summary calculation and never enter the persisted profile.
- Added sample-domain kinematic and variability estimators plus sampling rate/jitter diagnostics. Baseline/general variability is residual RMS from a linear path; precision variability is RMS perpendicular error to the task chord; stationary variability is variance around the mean. Optional spectral analysis requires an explicit band and reuses Stage 4 quality checks; it is never interpreted clinically.
- Added bounded per-parameter personalization with safe-default fallback and provenance labels. Q uses reliable baseline median speed; R and initial position uncertainty may use stationary variance only when precision movement is reliable and under the configured fine-movement guard; initial velocity uncertainty uses reliable general p90 speed. The policy's context classification and RSA-KF residual adaptation remain independent. Applying a profile explicitly resets filter/policy state and keeps the first output at the first observed coordinate.
- Added schema-v1 JSON profiles with task metrics, UTC timestamps, quality/status/recalibration state and personalized values, excluding raw trajectories and direct identity fields. Loads validate schema and finite/ranged values and report missing/corrupt/incompatible/expired/recalibration-required distinctly. Writes use same-directory temporary files and `os.replace`.
- Added Stage 6 comparison methods for six paths on identical inputs, a synthetic fast path, a synthetic fine/subpixel path, parameter stability, deterministic same-fixture repeatability and insufficient-calibration default fallback. `experiments/CALIBRATION.md` documents measures and interpretation limits.
- Evidence: `tests/test_calibration.py` covers session transitions, invalid/order/injected samples, task/sampling/spectral quality gates, fallback/bounds, profile persistence/corruption/expiry/recalibration, explicit pipeline apply/reset, recorded-replay API compatibility and deterministic six-method replay. `run_stage6_personalization.py` produced 19 explicitly synthetic scenarios in `experiments/results/stage6_personalization_validation.json`; computational repeatability was exact for same-seed metrics/parameters. In the generated fast path, personalized RMS was 0.056 px versus default context-aware 2.753 px; in the fine path it was 0.164 px versus 0.188 px. These fixture-specific results are not user efficacy evidence. Existing Stage 2, Stage 3 and Stage 4 runners wrote 13, 18 and 19 reports respectively to temporary output paths. The complete Phase 06 suite passed **113/113** with CPython 3.12.14. No approved recorded dataset, real-user calibration or real-hardware validation was available/performed.

### Stage 7 — Desktop host and settings: in progress

The selected host is Python/PySide6 with Qt system tray APIs. Desktop code is organized under `07_DESKTOP_APPLICATION/src/tremorshield_desktop/`; it imports/reuses this phase's backend without duplicating it. The tray host, background runtime workers, calibration/profile services and calibration/profile views are implemented. Settings is implemented; diagnostics, About and packaging remain pending.

#### Sub-step 7.1 — runtime/settings foundation: implemented

- Added `07_DESKTOP_APPLICATION/src/tremorshield_desktop/runtime_controller.py`, an injected-factory lifecycle boundary over the existing `MouseIoRuntime` API. It starts in OFF without constructing native adapters, reports STARTING during explicit activation, and reports ON only after the backend confirms `enabled`. It exposes explicit OFF, BYPASS, ERROR and close paths; activation errors best-effort bypass and stop partial runtime resources. Reactivation after bypass requires an explicit activation call.
- Added `07_DESKTOP_APPLICATION/src/tremorshield_desktop/settings.py` with schema-versioned local JSON preferences, atomic replacement, per-user configuration path selection (Windows APPDATA, XDG, or user config fallback), validated bounded filter strength and enumerated settings. Runtime enabled state is deliberately not persisted. Startup launch defaults off.
- Added portable fake-runtime and temporary-directory tests for lazy construction, activation confirmation/failure cleanup, bypass/reactivation, shutdown status, settings defaults, validation, persistence and Windows config-path selection. A startup/bypass race test ensures a bypass request during hook startup prevents the later enable call.
- Evidence: desktop service tests passed **12/12** and the complete Phase 06 portable suite passed **113/113** using the shared root Python 3.12.14 environment. These tests use fake runtime objects; no Windows hook or cursor output was activated. PySide6 Essentials imports successfully from the shared environment. No tray GUI or executable build is implemented yet; PyInstaller packaging remains unverified.

Stage 7 proceeds with the Qt tray shell and then the remaining screens and services. Keep application startup OFF; no tray action may activate the backend without an explicit user command.

#### Sub-step 7.2 — Qt tray/runtime shell: implemented

- Added the desktop entry point, lazy Win32 runtime factory, state-colored Qt tray icon, right-click actions, left-click compact panel, overview dashboard and asynchronous Qt runtime workers. Runtime activation/deactivation, emergency bypass and explicit exit all call the existing Phase 06 controller; the dashboard close action hides the window by default while leaving the tray host alive.
- Startup creates no runtime and shows OFF. The tray/compact/dashboard ON controls show STARTING until the worker receives backend confirmation; activation exceptions are displayed as ERROR. Emergency bypass has its own worker so it can be requested while a runtime initialization worker is busy. Explicit Exit requests bypass/cleanup and only quits after an OFF/clean-shutdown result.
- The default factory imports the Phase 06 modules only when ON is requested. It constructs the existing context-aware pipeline with an empty scripted context provider, which means fallback behavior; it does not invent a label or call the ML pipeline. No Windows hook/output was activated during tests.
- Evidence: `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests -v` passed **21/21** on the shared root environment. Tests exercise entrypoint startup, tray action wiring, ON/OFF confirmation, error state, bypass and Exit during blocked initialization, context-menu bypass/dashboard actions, minimize-to-tray and explicit Exit using fake I/O. Offscreen Qt does not verify the native Windows notification area. The dashboard currently contains only the overview; other screens remain pending.

#### Sub-step 7.3 — calibration capture service: implemented; UI pending

- Added `07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/calibration_capture.py` as a lazy, injected-source adapter to the Phase 06 `CalibrationSession`. It constructs no input source until explicit `begin()`, disables the source hotkey in the default Win32 factory, sends events through (`False`) on every callback, rejects injected events from measurements, and processes accepted events on a bounded background queue.
- Added explicit task progression using Stage 6 task requirements, progress reporting, cancellation/finalization, sample and queue limits, startup cleanup after partial hook failure, and observable stop failures. Queue overflow stops capture and fails the session while keeping native events pass-through. This service does not construct or enable a filtering/output runtime and does not persist profiles.
- Evidence: `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests -p test_calibration_capture.py -v` passed **7/7** with fake sources. Coverage includes lazy source construction, pass-through and injected-event behavior, four task transitions/finalization, incomplete-task resume, queue overflow, startup/cancel cleanup and observable cleanup errors. No native hook was started; native callback, Windows hook cleanup and user calibration quality remain unverified.

#### Sub-step 7.4a — calibration/profile service orchestration: implemented; UI pending

- Added `07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/calibration_profiles.py`, which composes the pass-through capture service with Phase 06 `ProfileStore`, `create_profile`, `recalibrate_profile`, and validated `ProfileLoadResult`. It lists readable and malformed JSON records with explicit statuses, loads missing/corrupt/expired/recalibration-required states, creates/updates profiles through the existing schema, and exposes a configurable 365-day desktop expiry policy.
- Applying a successfully loaded profile is an explicit operation gated to OFF/BYPASS; it applies only to an existing disabled pipeline or retains the validated result for the next runtime factory call. Reset similarly only clears/applies to an OFF/BYPASS pipeline. Neither action constructs or activates runtime input/output. Updating preserves the existing profile ID and original creation timestamp through Phase 06 `recalibrate_profile`.
- Evidence: `test_calibration_profiles.py` passed **5/5** with temporary profile directories and fake runtime/pipelines. Tests cover create/update/list/load, invalid IDs, missing/expired/corrupt files, pending application without runtime construction, existing disabled-pipeline apply/reset, and rejection while filtering is ON. No native I/O was used.

#### Sub-step 7.4b — calibration and profile UI: implemented; broader desktop work pending

- Added dashboard tabs for Overview, Calibration and Profiles, plus direct tray menu navigation. The calibration view includes an introduction, baseline/precision/general/stationary task prompts, live sample counts from `CalibrationCaptureService`, task completion controls, quality summaries from Phase 06 metrics, and explicit profile ID create/update. Existing profiles require confirmation before recalibration replaces their contents; unfinished or unsaved calibration requires confirmation before Exit, and cancellation also asks before discarding.
- Added profile list/detail, calibration-date and quality display, explicit Load then Apply actions, recalibration navigation, and confirmed Reset personalization. Missing, invalid-ID, corrupt, expired and quality-recalibration-required statuses are surfaced. Desktop profiles use the Phase 06 JSON store under the per-user application data folder and a configurable 365-day expiry threshold. A loaded profile is only applied after a separate action; when no pipeline exists it is held for a later explicit runtime activation and applied before runtime start. Reset/apply never calls runtime activation.
- Calibration and profile persistence/runtime operations use Qt workers; a timer reads actual capture progress without blocking the UI. The existing SVG remains the application window icon. Application startup remains OFF, and merely opening either tab/tray command creates no input source.
- Evidence: full desktop suite passed **40/40** using `QT_QPA_PLATFORM=offscreen` and fake input/runtime adapters; full Phase 06 suite passed **113/113** using the shared root `.venv`. Tests cover navigation, task progression, measured progress/results, save/update, load/apply/reset, invalid/missing/expired/corrupt profiles, cancellation confirmation and cleanup, Exit confirmation, and pending-profile application only after explicit activation. No native Windows hook, real cursor, or physical input was used; offscreen tests do not establish native Windows UI behavior.

Next sub-step: build the settings and diagnostics screens and wire persisted preferences to bounded runtime configuration; then continue packaging and native verification gates.

#### Sub-step 7.5a — settings UI, persistence and runtime configuration: implemented

- Added a dashboard Settings tab and a tray shortcut. The page edits Windows sign-in launch, minimize-to-tray, notifications, filter mode, bounded filter strength, profile directory and log level. Saving runs off the GUI thread through the existing atomic `SettingsStore`; the application applies successful settings to the window, notifications, logger and profile path, and loads the same values on the next launch.
- Added per-user Windows Run-key registration using standard-library `winreg`, with no elevation and no automatic startup registration. Registry changes occur only after an explicit opt-in; if writing the settings file fails, the prior registry state is restored best-effort. On non-Windows builds the option is disabled. The source-run command targets the repository's `scripts/run_desktop.ps1` and shared `.venv`.
- Added a desktop adapter for the existing context-aware adaptive Kalman, RSA-KF, standard Kalman and EMA pipelines. The strength midpoint (50) preserves current defaults; the bounded range changes only the established Q/R/EMA parameter inputs. Profile application/reset remains supported and explicit across these modes. Changed runtime parameters take effect on the next explicit activation, not in the middle of a running session. No ML interface was added.
- Evidence: focused settings tests passed **5/5** and the desktop application lifecycle tests passed **11/11**. Coverage includes settings UI candidates, atomic persistence and reload through a newly constructed application, profile-directory application, mocked Windows Run-key enable/disable, command quoting, bounded parameter mapping and first-sample operation of each desktop mode. Registry behavior was mocked; no Windows startup entry or native cursor I/O was changed/tested.

#### Sub-step 7.5b — runtime Diagnostics: implemented; About pending

- Added a dashboard Diagnostics page and system tray shortcut. It uses a background worker to read only the current runtime's `diagnostics()` snapshot; the page never creates runtime or hook objects. It presents callback, queue, processing/latency, stale/overflow/button transition, native event, output recovery, worker and shutdown fields from the existing `MouseIoDiagnostics` record.
- When runtime is not initialized, the page explicitly reports native diagnostics unavailable. Runtime objects without a diagnostics API and exceptions from that API produce distinct error messages. Optional measurements with `None` values display “Unavailable”; no synthetic counters or timings are supplied.
- Evidence: `test_desktop_diagnostics.py` passed **4/4** with fake controller/runtime snapshots. It covers uninitialized no-factory behavior, exact supplied metrics, optional unavailable values, unsupported diagnostics API, read errors and tray navigation without runtime creation. Native Windows hook/output diagnostics remain unverified.

#### Sub-step 7.5c — About page and navigation: implemented

- Added an About dashboard page and tray entry. It shows the packaged application version, the existing `assets/tremorshield.svg` brand mark, the research/experimental status, OFF-at-start behavior and the current native Windows verification caveat.
- Evidence: `test_about_widget.py` passed **1/1**, confirming branding, version text and native verification status; `test_desktop_application.py` passed **11/11**, including all tray navigation routes and asserting no filter runtime or calibration capture starts from navigation.

The next desktop step after the complete Stage 7.5 verification is packaging and target-system verification planning. Native Windows tray, registry, input-hook and output behavior are not verified by the portable suites.

### Stage 8 — Live ML adapter (independent handoff gate)

Wait for the ML branch to publish the real-time input-feature and output contract, label/version semantics, cadence, error/stale behavior and any confidence calibration. Implement only the adapter to `InteractionContext`; do not change model/training code here or assume the existing batch CLI meets real-time requirements. Acceptance: schema/version compatibility and fallback contract tests using stubs plus an authorized, provenance-checked model bundle when available. Integration is not complete until actual interface and packaging are verified.

### Stage 9 — Windows packaging and release hardening

Package a minimal desktop build after runtime/API decisions. Verify clean-machine install/uninstall, offline model policy if applicable, code-signing/distribution requirements, configuration migration, permissions, crash logs/privacy and an immediate user bypass. Do not bundle current local model artifacts until provenance, manifest and distribution approval are established.

## Testing strategy

Use seeded synthetic calibration/tremor trajectories and approved recorded mouse movement in a timestamp-preserving replay harness. Include stationary, straight/diagonal, curved, slow/fast, fine movement, click/press/release, drag, irregular sampling, missing events, long pauses, abrupt jumps, queue overflow and context transitions. Compare raw, EMA, standard Kalman, RSA-KF, default context-aware and personalized context-aware methods with identical inputs when personalization is supplied. Track intended-path RMS error, lag, high-frequency residual energy, overshoot, settling, fast/fine movement preservation, parameter stability, calibration repeatability, button-event preservation, dropped samples and p50/p95/p99 processing/queue latency. Split unit, integration, replay and Windows hardware tests. Synthetic labels exercise policy only; record them as `source="simulated"`. Recorded movement needs explicit consent/source handling and must not be mistaken for ground truth tremor or ML output.

## Unresolved design decisions

1. Windows release support floor (current documentation says 1803+, though PMv2 awareness context exists from 1703), coordinate contract across physical vs logical pixels, whether individual monitor/DPI enumeration is needed, mixed-DPI layouts, hot-plug generation handling, and remote desktop.
2. Capture/output API and permissions; low-level hook lifecycle, injected-event detection and cursor-write failure behavior.
3. UI toolkit, accessibility requirements, startup behavior and packaging target (portable executable vs installer).
4. Stage 2 initial state/covariance and maximum sample gap are provisional; decide production initialization and reset policy on click/drag/display change.
5. Stage 2 scalar process/measurement settings are provisional; decide adaptive bounds, rate limits, hysteresis, and class-to-parameter defaults in Stage 3.
6. Whether the offline spectral descriptor should ever inform adaptation; band remains caller-selected and non-clinical, while runtime energy fields remain unavailable.
7. Meaning/calibration/user display of Interaction Confidence Score; deferred and unavailable pending target construct and independent calibration evidence.
8. Queue capacity and overflow policy, event ordering guarantees, latency budget, sampling limits and target hardware.
9. Whether filters are selectable modes or composed; EMA time-normalization and any evidence for a cascade.
10. Calibration task UX/instructions, collection thresholds across coordinate scales, profile retention and backup/deletion policy, whether to require a recalibration age by default, consent for recorded replay, and whether any samples ever leave-device. Profiles currently store plaintext derived summaries only in the caller-selected local directory.
11. ML live interface: event/window features, overlapping window update cadence, prediction freshness/TTL, fallback, model loading/versioning, process isolation and calibrated probability contract. The current batch CLI does not answer these.
12. Offline model packaging and trustworthy model provenance. Existing audits identify missing live-contract and provenance details; do not bundle unverified artifacts.

## Branch work boundary

Allowed on this branch: Phase 06 filtering/calibration/evaluation source, tests and documentation, plus future Phase 07 desktop work. Stage 6 calibration and personalization are implemented inside Phase 06; desktop host and live ML inference remain unimplemented. Do not modify `main`, ML source/data/results/model artifacts or ML requirements to force an interface. Coordinate future integration by consuming a versioned documented interface from the ML branch.
