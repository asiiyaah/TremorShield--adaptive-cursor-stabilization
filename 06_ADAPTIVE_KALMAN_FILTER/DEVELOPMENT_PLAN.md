# Adaptive Kalman and desktop development plan

Branch: `feature/adaptive-kalman-desktop`  
Status: Stage 1 foundation implemented; later stages remain planned, 2026-12-13  
Scope: phase 06/07 development. No filtering runtime, desktop app, ML integration, or model prediction is implemented. Work in `05_ML_MODELS` is independent and must not be modified by this branch.

## Readiness and boundaries

This branch can build and validate the filter core using deterministic synthetic labels/trajectories without waiting on live inference. The current repository has no filter source or desktop runtime. Its ML phase presently exposes an offline CSV prediction CLI returning only hard labels. It does not yet offer a streaming inference interface or calibrated classifier confidence, and its model provenance/manifest availability is documented as unresolved in the audits. Therefore:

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

### Remaining stages

Stages 2–8 below are not implemented. Tests establish the Stage 1 contracts and replay behavior only; they do not establish filter quality, real-time performance, ML integration, or desktop safety.

## Recommended directory structure

```text
06_ADAPTIVE_KALMAN_FILTER/
  ARCHITECTURE.md
  DEVELOPMENT_PLAN.md
  src/tremorshield_filter/
    __init__.py
    types.py                 # samples, labels, metrics, parameters, results
    analysis.py              # causal motion metrics and tremor diagnostics
    confidence.py            # optional, only after score semantics are agreed
    context.py               # context-provider protocol and simulator adapter
    policy.py                # bounded label/metrics to parameter mapping
    pipeline.py              # deterministic coordinator
    filters/
      base.py
      kalman.py              # standard constant-velocity baseline
      adaptive_kalman.py
      ema.py
  configuration/
    defaults.toml            # after parameters and validation ranges are chosen
  tests/
    unit/
    integration/
    replay/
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

This is a target layout, not a request to create all these directories now. Keep the filter core independently importable and the desktop Windows adapters out of its package. The `src/` folder currently has a placeholder README; implementation can use a conventional `src` package layout when the first source is added.

## Dependency requirements

- Core first pass: Python standard library plus existing NumPy. NumPy is already pinned in the ML environment; the filter should not depend on that ML environment itself.
- Existing `scipy` may be used for offline spectral analysis only if needed. Keep it out of the runtime hot path unless profiling and implementation justify it.
- Do not add pandas, scikit-learn, joblib, Matplotlib, FastAPI, WebSockets, or Hugging Face dependencies to the filter core. The current prediction script's pandas/joblib/model loading belongs behind a future adapter/process boundary.
- Decide the Windows mouse hook/output mechanism and desktop UI toolkit before installing their dependencies. Evaluate stdlib `ctypes` against a maintained Windows API package for lifecycle reliability; select a UI with accessibility and packaging support. Keep desktop requirements separate from `05_ML_MODELS/requirements-lock.txt`.
- Avoid a process/network service boundary until target latency and packaging constraints establish a need; the module interface already allows an adapter to live in-process or across a worker boundary.

## Implementation sequence and acceptance evidence

### 0. Resolve core conventions

Confirm coordinate units/DPI/multi-monitor origin, monotonic clock and reset semantics, allowed mouse events/buttons, supported Python/Windows versions, and safety/bypass behavior. Record parameter units and decide which diagnostics are observable. No classifier dependency is needed.

### 1. Typed records and deterministic replay — implemented

Evidence is listed above. Follow-up: decide a coordinate-jump policy and whether sequence values may wrap within a device session.

### 2. Motion analysis and reference filters

Implement causal `MotionAnalyzer`, standard constant-velocity Kalman baseline, and EMA strategy. Specify irregular-dt equations and covariance initialization. Compare both to unfiltered replay. Acceptance: matrix/state tests, no NaN/negative covariance on supported inputs, stable reset behavior, and recorded metrics for lag and attenuation.

### 3. Adaptive policy and adaptive Kalman

Implement `ContextProvider` protocol plus scripted `SimulatedContextProvider`; then bounded `ParameterPolicy` and adaptive filter. Evaluate per-label behavior, missing/stale fallback, transition hysteresis and rapid label flips. Acceptance: all four labels and fallback covered; responsiveness/stability tradeoff measured against the baseline on shared trajectories. The simulator is explicitly test/demo-only and is not an inferred label source.

### 4. Filter comparison, recorded replay and score decision

Replay approved, consented recorded movement alongside simulated paths. Report lag, RMS error, high-frequency attenuation, overshoot/settling, and event timing. Agree on an Interaction Confidence Score definition and validation before enabling it; until then expose `None`. Choose whether EMA remains a standalone mode or merits an independently evaluated cascade.

### 5. Windows I/O prototype

Select capture/output API; implement minimal input and cursor-output adapters behind the documented interfaces. Keep native callback work to timestamp+enqueue; use a bounded queue and preserve button transitions while coalescing/dropping stale movement according to an explicit policy. Add injected-event loop protection, output disable/bypass and failure shutdown. Acceptance: hook lifecycle, no self-feedback, UI/input remains responsive under load, and target-machine latency/queue-age measurements within an agreed budget.

### 6. Desktop host and settings

Choose UI toolkit and package layout; add start/stop, enabled/bypass, filter mode, validated parameters and diagnostics without blocking processing. The UI consumes coalesced results and sends settings changes through a thread-safe control channel. Acceptance: lifecycle cleanup, accessible controls, bounded memory and recoverable adapter failure.

### 7. Live ML adapter (independent handoff gate)

Wait for the ML branch to publish the real-time input-feature and output contract, label/version semantics, cadence, error/stale behavior and any confidence calibration. Implement only the adapter to `InteractionContext`; do not change model/training code here or assume the existing batch CLI meets real-time requirements. Acceptance: schema/version compatibility and fallback contract tests using stubs plus an authorized, provenance-checked model bundle when available. Integration is not complete until actual interface and packaging are verified.

### 8. Windows packaging and release hardening

Package a minimal desktop build after runtime/API decisions. Verify clean-machine install/uninstall, offline model policy if applicable, code-signing/distribution requirements, configuration migration, permissions, crash logs/privacy and an immediate user bypass. Do not bundle current local model artifacts until provenance, manifest and distribution approval are established.

## Testing strategy

Use seeded synthetic tremor trajectories and recorded mouse movement in a timestamp-preserving replay harness. Include stationary, straight/diagonal, curved, slow/fast, click/press/release, drag, tremor frequency/amplitude sweep, irregular sampling, missing events, long pauses, abrupt jumps, queue overflow and context transitions. Compare raw, EMA, standard Kalman and adaptive Kalman with identical inputs. Track intended-path RMS error, lag/cross-correlation, high-frequency residual energy, overshoot, settling time, button-event preservation, dropped samples and p50/p95/p99 processing/queue latency. Split unit, integration, replay and Windows hardware tests. Synthetic labels exercise policy only; record them as `source="simulated"`. Recorded movement needs explicit consent/source handling and must not be mistaken for ground truth tremor or ML output.

## Unresolved design decisions

1. Windows support baseline and coordinate convention: per-monitor DPI awareness, physical vs logical pixels, virtual desktop origin, multiple displays and remote desktop.
2. Capture/output API and permissions; low-level hook lifecycle, injected-event detection and cursor-write failure behavior.
3. UI toolkit, accessibility requirements, startup behavior and packaging target (portable executable vs installer).
4. State initialization, maximum supported sample gap, timestamp reset and filter reset policy on click/drag/display change.
5. Kalman process/measurement covariance model and units; adaptive bounds, rate limits, hysteresis, and class-to-parameter defaults.
6. Tremor diagnostics frequency band/window/normalization and whether they are needed for initial adaptation.
7. Meaning, formula, calibration and user-facing display of Interaction Confidence Score; currently unspecified and therefore unavailable.
8. Queue capacity and overflow policy, event ordering guarantees, latency budget, sampling limits and target hardware.
9. Whether filters are selectable modes or composed; EMA time-normalization and any evidence for a cascade.
10. User privacy, local log retention, consent for recorded replay, and whether samples ever leave-device.
11. ML live interface: event/window features, overlapping window update cadence, prediction freshness/TTL, fallback, model loading/versioning, process isolation and calibrated probability contract. The current batch CLI does not answer these.
12. Offline model packaging and trustworthy model provenance. Existing audits identify missing live-contract and provenance details; do not bundle unverified artifacts.

## Branch work boundary

Allowed in this plan: phase 06/07 design docs and later filter/desktop source/tests created on `feature/adaptive-kalman-desktop`. Do not modify `main`, ML source/data/results/model artifacts or ML requirements to force an interface. Coordinate future integration by consuming a versioned documented interface from the ML branch. No runtime implementation or inference integration is claimed by this planning change.
