# Adaptive filtering architecture and module interfaces

Status: design plus Stage 1 contracts/replay and Stage 2 reference baselines for `feature/adaptive-kalman-desktop` (2026-12-13). Adaptive filtering, ML inference integration and desktop runtime are not implemented. The ML pipeline remains owned by its separate branch.

## Existing code and reuse

- `01_DATA_COLLECTION/frontend/app.js` captures `clientX/clientY` and event/button state. These are browser viewport coordinates for the collection task, not global Windows desktop coordinates and not a desktop input API.
- `01_DATA_COLLECTION/backend/main.py` validates and timestamps event batches and derives `dt`, `dx/dy`, velocity and acceleration. It is a collector/server path, not an appropriate real-time cursor processing dependency.
- `03_SYNTHETIC_TREMOR_GENERATION/src/tremor_model.py` and `injection.py` generate perturbations for data experiments. `tremorshield_filter.synthetic.add_synthetic_tremor` lazily reuses `tremor_model._unit_normals` and `generate_tremor` for deterministic seeded fixtures; it is not a live tremor detector, labeler or filter. It requires the existing NumPy/pandas generator environment only when called.
- `05_ML_MODELS/common/windowing.py` defines trial-local, 500 ms windows, 100 ms stride, causal button features and the four-label mapping. Its extraction path is pandas-oriented and intended for offline features; do not put it on the per-mouse-event critical path without measured evidence.
- `05_ML_MODELS/scripts/predict_from_windows.py` is a batch CLI. It consumes feature CSVs plus a model and sibling `run_manifest.json`, returns hard labels only, and canonicalizes them to title-case labels. It does not yet define a live inference API, probabilities, calibrated confidence, update cadence or latency guarantee.
- `06_ADAPTIVE_KALMAN_FILTER/` and `07_DESKTOP_APPLICATION/` otherwise contain documentation/placeholders only. There is no existing filter, settings UI, visualization, desktop hook or shared Python runtime to reuse.
- Phase 06 now implements `MotionAnalyzer`, `StandardKalmanFilter`, `EmaFilter`, and a replay comparison harness under `src/tremorshield_filter/`. These are offline/testable components with no OS input/output or ML dependency.

## Proposed flow

```text
Windows input source -> timestamped raw sample -> bounded queue -> motion analysis
                                                         |               |
                                                         |               +-> tremor/motion metrics
                                                         |               +-> simulated label source now
                                                         |                   / future ML adapter
                                                         v
                                              context parameter policy
                                                         |
                                          filter strategy (Kalman / adaptive
                                           Kalman / EMA, selectable initially)
                                                         |
                                             output cursor writer
                                                         |
                                         diagnostics / UI event channel
```

The deterministic processing core receives samples and context and returns results; it does not read devices, load models, display UI or move the cursor. Initially labels are supplied by a deterministic simulator/test harness or an explicit manual/demo context setting. This is plumbing for exercising the filter and makes no prediction about real user activity. A later ML adapter may publish validated labels through the same context interface. No model artifacts, imports or inference calls belong in filter classes.

## Common data contracts

The Stage 1 records below are implemented as frozen dataclasses in `src/tremorshield_filter/types.py`. Replay/order validation is implemented in `replay.py`; the later analysis, context policy and filtering contracts remain designs. Records validate their own field ranges and `SampleSequenceValidator` validates cross-sample order.

```text
MouseSample:
  timestamp_s: float       # monotonic clock, seconds
  x_px, y_px: float        # desktop physical-coordinate convention to be selected
  sequence: int             # increasing within capture session
  buttons: frozenset[str]   # pressed buttons; empty when none
  injected: bool            # source marks synthetic/injected events when possible

InteractionLabel = Literal["navigation", "clicking", "dragging", "idle"]
InteractionContext:
  label: InteractionLabel | None
  source: Literal["simulated", "manual", "ml", "fallback"]
  observed_at_s: float
  valid_until_s: float | None

MotionMetrics:
  dt_s, dx_px, dy_px, speed_px_s, acceleration_px_s2: float
  tremor_energy: float | None
  tremor_band_energy: float | None
  sample_count: int

FilterParameters:
  process_noise: float          # Stage 1 scalar intensity; covariance form is deferred
  measurement_noise_px2: float
  ema_alpha: float
  min_dt_s, max_dt_s: float

FilterResult:
  timestamp_s: float
  x_px, y_px: float
  interaction_label: InteractionLabel | None
  interaction_source: str
  confidence_score: float | None
  metrics: MotionMetrics
  parameters: FilterParameters
  reset_reason: str | None
```

Reject nonfinite timestamps/coordinates, nonincreasing sequence, invalid parameter ranges and unknown labels. `SampleSequenceValidator(max_gap_s=...)` reports gaps as `TIMESTAMP_GAP` on the first sample of a fresh segment; explicit `reset(reason)` reports caller-requested resets and clears the session baseline. Duplicate/backward timestamps and repeated/backward sequence numbers are errors. Coordinate discontinuity is not auto-detected because its threshold is unresolved; the caller can request `COORDINATE_RESET`. Monotonic time is required; wall-clock time is for logs/UI only. Coordinate units, DPI scaling, multi-monitor virtual origin and whether samples are physical or logical pixels must be normalized by the input adapter and settled before runtime implementation.

`ReplayTrajectory` is an immutable, repeatable source for manually constructed samples or CSV records. Its CSV schema requires `timestamp_s,x_px,y_px,sequence`; `buttons` (comma-separated) and `injected` are optional. It preserves coordinate values and makes no browser-to-desktop coordinate assumption. Every call to `replay()` yields the same frames and reset annotations.

Stage 1 currently represents process noise as a positive finite scalar and measurement noise as positive `px²`; covariance matrix shape/PSD validation is deferred until the selected Kalman state model. The optional confidence field is normalized if supplied but no score is computed or inferred in Stage 1.

## Module responsibilities and interfaces

### Coordinate input: `input.MouseInputSource`

```text
start(on_sample: Callable[[MouseSample], None]) -> None
stop() -> None
```

Owns Windows capture, timestamp assignment and native-to-project coordinate conversion. The callback should only enqueue a small immutable record; it must not run feature extraction, ML inference, UI work or filtering. Capture and output interfaces are separate. The Windows source implementation/library is undecided; evaluate a low-level Windows hook through a small adapter (stdlib `ctypes` can avoid a package, while pywin32 is a candidate if it materially simplifies stable hook lifecycle). Do not assume the browser collector can capture system-wide movement.

### Motion analysis: `analysis.MotionAnalyzer` — implemented

```text
update(sample: MouseSample) -> MotionMetrics
reset() -> None
```

Computes causal deltas/speed/signed acceleration and maintains a bounded rolling window. It does not infer interaction labels. Both tremor energy fields currently remain `None`: a frequency band and defensible irregular-sampling estimator have not been selected. This avoids labeling intentional turns as tremor. The analyzer reports a `TIMESTAMP_GAP` reset when the caller-supplied maximum interval is exceeded.

### Filter strategies: `filters.*` — Stage 2 baselines implemented

Common interface:

```text
reset(sample: MouseSample | None = None) -> None
update(sample: MouseSample, parameters: FilterParameters) -> FilterResult
```

- `StandardKalmanFilter`: state `[x, y, vx, vy]`, observation matrix `H=[[1,0,0,0],[0,1,0,0]]`, actual-`dt` transition, white-acceleration process covariance and isotropic position noise. It solves the innovation system without forming an inverse and uses the Joseph covariance update. It validates covariance symmetry and PSD and raises a controlled numerical error/reset on failure.
- `AdaptiveKalmanFilter`: same state and result contract; implements the residual-adaptive RSA-KF update documented below. It has no label/provider/ML dependency. Context policy selects base parameters in the pipeline and the numerical filter adapts its Q/R covariance separately.
- `EmaFilter`: independent coordinate EMA. `ema_alpha` is the new-observation weight at a reference interval (default 1/60 s); for actual interval `dt`, use `alpha_eff=1-(1-alpha)^(dt/reference_dt)`. It is not chained after Kalman.

The comparison harness runs raw, EMA, and standard Kalman paths separately on identical replay samples. Avoid stacking EMA after Kalman by default: that adds lag and makes attribution difficult. A later explicitly named cascade can be evaluated as a separate strategy.

### Numerical model and defaults

For `dt` seconds, `F=[[1,0,dt,0],[0,1,0,dt],[0,0,1,0],[0,0,0,1]]`. Per axis position/velocity block, `Q=q*[[dt^3/3,dt^2/2],[dt^2/2,dt]]`; state indices are `(x,vx)` and `(y,vy)`. `R=r*I_2`, `H` selects x/y, `x0=[sample_x,sample_y,0,0]`, and `P0=diag(25 px²,25 px²,10000 px²/s²,10000 px²/s²)`. Prediction is `x_pred=F x`, `P_pred=F P F'+Q`; correction uses innovation `z-Hx_pred`, solves `S K'=H P_pred`, then `x_new=x_pred+K innovation` and Joseph form `P_new=(I-KH)P_pred(I-KH)'+KRK'`. Roundoff asymmetry is checked against tolerance before symmetrizing storage. Material symmetry/PSD violations, nonfinite values, or singular innovation raise `NumericalStabilityError` and reset the filter for the next sample.

The comparison defaults are provisional: `q=600 px²/s³`, `r=4 px²`, EMA alpha `0.30` at `1/60 s`, accepted interval `[0.001,0.20] s`. They are experiment settings, not user-tuned or validated clinical settings. An interval above max resets velocity/covariance and initializes at that observed point; too-small/non-increasing timestamps are rejected. Initial state/covariance can be configured on the Kalman constructor.

### Replay metrics and evidence

`experiments/run_comparison.py` writes `experiments/results/stage2_reference_comparison.json`. `ReplayObservation` and CSV optional `intended_x_px,intended_y_px` preserve known intent separately from observed coordinates. Metric definitions are embedded in JSON: RMS and max Euclidean position error against supplied intent; sample-domain second-difference energy of output-minus-intent residual (a high-frequency proxy, not a spectral band); tracking lag from the nonnegative shift minimizing path MSE; endpoint overshoot/settling only when the intended path ends in a hold; measured mean/p95 update durations. Timing is machine-dependent. For irregular sampling, the second-difference metric is sample-domain only and lag uses timestamp interpolation.

The seeded 13-scenario run uses the documented provisional settings. Example RMS position errors (px): stationary noise raw `1.24`, EMA `0.60`, Kalman `0.65`; synthetic tremor raw `0.67`, EMA `4.50`, Kalman `0.35`; fast intentional motion raw `0.00`, EMA `18.68`, Kalman `0.80`; sudden step-and-hold raw `0.00`, EMA `12.55`, Kalman `14.75`. These illustrate the stability/responsiveness tradeoff on generated fixtures, not real-user efficacy or a universal winner. Local measured Kalman mean update time ranged roughly `0.26–0.94 ms/sample` across scenarios in Python 3.11/NumPy 2.4; one scenario had a timing outlier. This is not a target-Windows real-time guarantee.

### Stage 3 residual adaptation and context policy — implemented, experimental

`AdaptiveKalmanFilter` follows the robust self-adaptive Kalman method of Chen and Tu (2022): the pre-fit innovation magnitude and previous measurement scale set `Omega`; the measurement covariance update uses the **previous post-fit residual** and previous corrected observation covariance; after correction, the current post-fit residual contributes to process covariance adaptation. See [the paper (DOI 10.1177/00202940221083548)](https://doi.org/10.1177/00202940221083548). The paper's target-tracking model is not cursor validation.

This repository retains its 2D constant-velocity cursor state, uses actual sample `dt`, and projects the paper's matrix Q update onto the existing continuous-white-acceleration Q template by scalar trace ratio. That projection, Euclidean 2D innovation norm/RMS per-axis sigma, initial conditions and configured Q/R bounds are explicit implementation choices requiring further evaluation; they are not claims made by the paper. R is checked for symmetry/PSD before configured eigenvalue bounds are applied. State covariance correction uses Joseph form. Numerical failures reset filter state.

`ContextProvider.latest(now_s)` supplies only a validated, fresh context record. `ScriptedContextProvider` accepts simulated/manual records for experiments; it does not infer or represent ML predictions. `ParameterPolicy.choose(metrics, context, base)` centrally maps the four labels to provisional profiles, applies parameter bounds, 10% per-sample rate limits and three-observation switch confirmation. Missing/expired contexts target the fallback profile; EMA alpha is not changed. Idle and navigation currently use neutral multipliers because this experiment provided no basis for stronger idle smoothing.

`ContextAwareAdaptiveFilter` composes analysis, provider, policy and RSA-KF while preserving context status/source metadata. The Stage 3 comparison executes raw, EMA, standard Kalman, RSA-KF and context-aware adaptive paths over the same 18 seeded scenarios, including context expiry/missing/incorrect-label/rapid-flip cases. The report is `experiments/results/stage3_reference_comparison.json`; it includes per-sample Q/R/covariance diagnostics and local timing. Results show scenario-dependent stability/responsiveness tradeoffs; context gains in selected fixtures do not establish universal improvement, cursor efficacy, or target-machine real-time performance. Simulated labels remain explicitly marked `source="simulated"`.

### Context policy: `context.ContextProvider` and `policy.ParameterPolicy` — Stage 3 implemented

```text
ContextProvider.latest(now_s: float) -> InteractionContext | None
ParameterPolicy.choose(
    metrics: MotionMetrics,
    context: InteractionContext | None,
    base: FilterParameters,
) -> FilterParameters
```

`ScriptedContextProvider` belongs to test/demo support and supplies scripted labels with timestamps and expiry. It does not claim inference. Future ML integration is a separate adapter that validates an external prediction and publishes the latest context; it may not call into filter implementation. Missing, expired, unknown or delayed context uses the configured fallback profile and is exposed as fallback. The implemented policy maps simulated/manual labels to bounded process and measurement noise parameters; it does not alter EMA alpha or assume classifier confidence exists.

Initial hypotheses to evaluate, not approved tuning: preserve responsiveness during dragging/clicking and permit stronger attenuation during idle or low-speed navigation; use measured tremor metrics only after defining robust units. A wrong or stale class must not cause an unbounded freeze. Context transitions should be rate-limited/hysteretic to avoid parameter chatter.

### Interaction Confidence Score: `analysis.ConfidenceEstimator`

```text
update(metrics: MotionMetrics, context: InteractionContext | None,
       result: FilterResult) -> float | None
```

This is a proposed application/filter confidence diagnostic, distinct from ML class confidence. Its meaning and formula are unresolved; candidates include motion-estimate quality, freshness/regularity, and residual consistency. Do not call classifier hard labels “confidence,” and do not fabricate a probability from them. Return unavailable until a transparent score is specified and validated. Keep any later classifier confidence as a separate optional field supplied by an inference adapter with documented calibration.

### Pipeline coordinator: `pipeline.CursorPipeline`

```text
process(sample: MouseSample) -> FilterResult
reset(reason: str) -> None
```

Coordinates analyzer → latest context → parameter policy → selected filter → optional confidence estimator. It owns no OS handles or UI. Results are immutable and can be sent to an output consumer/diagnostics queue. All modules expose explicit reset/close lifecycle where they own state.

### Desktop host: `07_DESKTOP_APPLICATION`

Separate services: Windows input adapter, bounded sample queue, processing worker, cursor output adapter, UI/settings controller and logging/diagnostics observer. User settings are parsed/validated in the host and passed as configuration; UI thread never performs sample processing. Start/stop and filter enable/bypass should be explicit lifecycle states. UI updates are coalesced so rendering cannot back up the sample queue.

## Future ML prediction boundary

The filter consumes only `InteractionContext` (`label`, source, freshness/expiry), never model objects or feature frames. The agreed label vocabulary is lowercase at the adapter boundary: `navigation`, `clicking`, `dragging`, `idle` (canonicalized from the existing CLI's title-case outputs). Do not add a fifth class or silently map unknown labels. Current inference code is offline CSV-based with 500 ms windows/100 ms stride and hard labels. Its `predict_from_windows.py` cannot yet be called as a live streaming service. The ML branch should separately define the live feature adapter, model loading/version checks, prediction cadence, timing, error behavior and any calibrated confidence contract. When that interface is published, implement only an adapter in the desktop integration layer and validate schema/version at startup. Until then use explicit simulated labels for filter development.

## Real-time and input-safety design

The native capture callback should timestamp and enqueue only. Use a bounded queue and define overflow behavior (prefer dropping/coalescing obsolete move samples while preserving button transitions); record dropped counts. A dedicated processing worker handles one sample at a time with bounded work and no disk/network/model loading on the hot path. Do not block the native hook waiting for UI, logging or inference. Output cursor movement is performed by a separate adapter. If native APIs mark injected events, ignore them during capture; otherwise implement and verify a loop guard before enabling cursor output. Keep an immediate bypass/stop path and a stale-input timeout. Measure callback duration, queue age/depth, processing latency and output lag on target Windows hardware before selecting a sampling rate or latency claim.

## Dependencies and compatibility

- Reuse the existing Python runtime conventions. `numpy` is sufficient for core array/state math; no new dependency is required for an initial filter core. Existing ML lock pins NumPy 2.4.6 and scikit-learn 1.6.1; do not make the filter depend on scikit-learn, pandas, joblib or model files.
- `scipy` is already listed in the ML requirements and may be useful for offline spectral diagnostics, but keep it optional and outside the real-time core unless a concrete estimator requires it. Do not add a visualization dependency for the runtime.
- Desktop capture/output library and UI framework are not selected. Prefer a narrow adapter and evaluate Windows-only API/library tradeoffs before adding dependencies. Keep desktop-only requirements separate from `05_ML_MODELS/requirements-lock.txt` so a small filter/runtime install does not inherit training/reporting/Hub dependencies.
- The ML branch may change inference packaging independently. The stable boundary is the small prediction/context record, not shared imports from its training scripts.

## Test approach

Build deterministic, seeded trajectories with a known intended path plus configurable tremor oscillation/noise using concepts and fixtures from `03_SYNTHETIC_TREMOR_GENERATION/src/tremor_model.py`. Include stationary idle, constant/diagonal motion, slow/fast movement, direction changes, click pauses, sustained drag, irregular timestamps, jitter, long gaps, coordinate jumps, and button transitions. Record raw/filtered trajectory, lag, RMS position error to intended path, high-frequency residual energy, settling time, peak error and dropped/late sample counts. Compare unfiltered, EMA, standard Kalman and adaptive Kalman on the same inputs. Do not tune solely on synthetic input; add anonymized consented recorded mouse paths with an explicit source/license and replay harness. Replays must preserve timestamps or document resampling.

Suggested layers: unit tests for matrices, covariance symmetry/positive definiteness, EMA time response, reset and invalid samples; policy tests for every label, stale/unknown fallback, parameter bounds and transition smoothing; deterministic integration tests for the pipeline; replay/performance tests for queue saturation and bounded processing. ML adapter contract tests should use stubbed prediction records and verify vocabulary/freshness, without loading or modifying the other branch's artifacts. The repository's existing root tests concern collection/data/artifacts; do not use them as evidence that this proposed runtime works.
