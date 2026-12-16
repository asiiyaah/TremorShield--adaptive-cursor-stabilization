# Adaptive filtering architecture and module interfaces

Current status at the integration audit: Phase 06 filter, context, calibration/profile, replay and optional Windows I/O source are present with portable tests; native Windows behavior is **NOT VERIFIED**. Phase 07 contains a tray UI, calibration/profile/settings/diagnostics/about views and packaging definitions, but built deployment is unverified. Production feature-window generation and live ML wiring are absent; coordinate/feature parity and trusted model bundle are unresolved. Synthetic evidence is not user efficacy; ICS remains unavailable.

## Existing code and reuse

- `01_DATA_COLLECTION/frontend/app.js` captures `clientX/clientY` and event/button state. These are browser viewport coordinates for the collection task, not global Windows desktop coordinates and not a desktop input API.
- `01_DATA_COLLECTION/backend/main.py` validates and timestamps event batches and derives `dt`, `dx/dy`, velocity and acceleration. It is a collector/server path, not an appropriate real-time cursor processing dependency.
- `03_SYNTHETIC_TREMOR_GENERATION/src/tremor_model.py` and `injection.py` generate perturbations for data experiments. `tremorshield_filter.synthetic.add_synthetic_tremor` lazily reuses `tremor_model._unit_normals` and `generate_tremor` for deterministic seeded fixtures; it is not a live tremor detector, labeler or filter. It requires the existing NumPy/pandas generator environment only when called.
- `05_ML_MODELS/common/windowing.py` defines trial-local, 500 ms windows, 100 ms stride, causal button features and the four-label mapping. Its extraction path is pandas-oriented and intended for offline features; do not put it on the per-mouse-event critical path without measured evidence.
- `05_ML_MODELS/scripts/predict_from_windows.py` is a batch CLI. It consumes feature CSVs plus a model and sibling `run_manifest.json`, returns hard labels only, and canonicalizes them to title-case labels. It does not yet define a live inference API, probabilities, calibrated confidence, update cadence or latency guarantee.
- `06_ADAPTIVE_KALMAN_FILTER/` contains the offline processing core plus an isolated optional Windows I/O prototype. The PySide6 desktop host is kept in `07_DESKTOP_APPLICATION/`; native tray/cursor behavior, remaining screens, installer and live model adapter are not verified/implemented yet.
- Phase 06 now implements `MotionAnalyzer`, `StandardKalmanFilter`, `EmaFilter`, and a replay comparison harness under `src/tremorshield_filter/`. These are offline/testable components with no OS input/output or ML dependency.
- Phase 06 also implements optional task-driven calibration in `calibration.py`, bounded parameter estimation in `personalization.py`, and versioned local JSON profiles in `profiles.py`. Calibration stores task summaries and derived parameters, never persistent raw traces. These modules have no GUI, Windows API or ML loading dependency.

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

The records below are implemented as frozen dataclasses in `src/tremorshield_filter/types.py`. Replay/order validation is implemented in `replay.py`; motion analysis, context policy, baseline and adaptive filters, and offline evaluation are implemented. Desktop input/output and live ML adapter remain designs.

```text
MouseSample:
  timestamp_s: float       # monotonic clock, seconds
  x_px, y_px: float        # caller-defined; Win32 adapter uses signed virtual-screen physical pixels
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

Reject nonfinite timestamps/coordinates, nonincreasing sequence, invalid parameter ranges and unknown labels. `SampleSequenceValidator(max_gap_s=...)` reports gaps as `TIMESTAMP_GAP` on the first sample of a fresh segment; explicit `reset(reason)` reports caller-requested resets and clears the session baseline. Duplicate/backward timestamps and repeated/backward sequence numbers are errors. Coordinate discontinuity is not auto-detected because its threshold is unresolved; the caller can request `COORDINATE_RESET`. Monotonic time is required; wall-clock time is for logs/UI only. Core coordinates remain caller-defined. The Stage 5 Win32 adapter selects signed virtual-screen physical pixels under per-monitor-v2 thread awareness and converts to virtual-desktop absolute SendInput coordinates. Other coordinate frames, DPI topologies, Windows versions below the required API baseline, and remote desktop behavior remain unsupported or unverified; there is no browser-to-desktop transform.

`ReplayTrajectory` is an immutable, repeatable source for manually constructed samples or CSV records. Its CSV schema requires `timestamp_s,x_px,y_px,sequence`; `buttons` (comma-separated), `injected`, `reset_reason`, and paired `intended_x_px,intended_y_px` are optional. It preserves timestamps/coordinates and makes no browser-to-desktop coordinate assumption. Every call to `replay()` yields the same frames and reset annotations.

`RecordedTrajectory.from_csv(csv_path, provenance)` is the consent/provenance-gated recorded-data wrapper. Its JSON sidecar requires dataset/source description and reference, distinct privacy-preserving participant/session pseudonyms, `consent_confirmed: true`, permitted use, coordinate-space description and monotonic-clock description; an expected SHA-256 digest is optional. It computes a content digest, checks a supplied digest, validates CSV coordinates/order/resets, and counts rows with explicitly supplied intended coordinates. It never promotes observed coordinates to intent. No recorded participant data is committed; the validation status is blocked until an approved dataset is supplied. Do not put names, contact details or other direct identifiers in pseudonym or provenance fields.

Stage 1 currently represents process noise as a positive finite scalar and measurement noise as positive `px²`; covariance matrix shape/PSD validation is deferred until the selected Kalman state model. The optional confidence field is normalized if supplied but no score is computed or inferred in Stage 1.

## Module responsibilities and interfaces

### Coordinate input: `windows_io.Win32MouseInputSource` — Stage 5 prototype, native behavior unverified

```text
start(on_sample: Callable[[MouseSample], None]) -> None
stop() -> None
```

Uses `ctypes` with `SetWindowsHookExW(WH_MOUSE_LL)` and a message pump on a dedicated thread. It supports move and left/right/middle transitions; wheel and X buttons pass through. `MSLLHOOKSTRUCT.pt` is interpreted as signed virtual-screen physical pixels after the hook thread switches to per-monitor-v2 DPI awareness. Injected flag/tag events are passed through and never enqueued. The callback only creates a small record, invokes the bounded enqueue controller and returns; it does not filter, log to disk, infer ML or touch UI. No device identifier or per-device DPI/sensitivity is acquired. This implementation is native code but has not been run against an interactive Windows desktop in this work.

### Cursor output: `windows_io.Win32CursorOutput` — Stage 5 prototype, native behavior unverified

Uses `SendInput` with `MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK`, signed virtual desktop bounds queried using `GetSystemMetrics(SM_X/Y/CX/CYVIRTUALSCREEN)` on every move, and a per-monitor-aware output worker thread. It does not enumerate individual monitors, query primary-monitor identity, or query each monitor's DPI scale. The current mapping needs only the virtual bounding rectangle and preserves negative origins, rounds half-up, and rejects out-of-rectangle coordinates without clamping. It maps through the entire bounding rectangle, including any gaps between displays. `dwExtraInfo` carries a private tag in addition to Windows injected flags. `SendInput` may be blocked by UIPI or other system conditions; runtime errors force bypass, and native delivery remains unverified.

The current coordinate path is contract-consistent by API design: Windows documents `MSLLHOOKSTRUCT.pt` in per-monitor-aware screen coordinates; the hook applies PMv2 before installing the hook, preserves signed x/y through `MouseIoEvent` and `MouseSample`, and performs no axis inversion or resolution scaling in the filter. Output switches the processing thread to PMv2 before reading virtual bounds and converts filtered screen pixels to normalized 0–65535 coordinates with `MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK`. This avoids assumptions of a `(0,0)` primary origin, one display, fixed dimensions, or positive-only coordinates. It is not native proof that capture/output coordinates agree on the target laptop or mixed-DPI topologies. Metrics refresh on each output move, but there is no `WM_DISPLAYCHANGE` handling, per-monitor topology map, or coordinate-frame generation. If topology changes between capture and output, an out-of-range point causes output failure/bypass; an in-range point could still be interpreted against the new layout. Individual monitor bounds/primary status are not needed by the current bounding-box transform, but topology-specific validation remains future work.

The runtime currently reads only `SM_X/Y/CX/CYVIRTUALSCREEN`. Individual display enumeration could use `EnumDisplayMonitors` plus `GetMonitorInfo` (including primary status); per-monitor DPI can be investigated with Windows DPI APIs after the coordinate contract is confirmed. Neither is implemented. PMv2 awareness context is available from Windows 10 version 1703; the repository's stated 1803+ floor is conservative pending a release-target decision.

### Windows orchestration: `windows_io.MouseIoRuntime` — portable/controller tested

The runtime uses the real `ContextAwareAdaptiveFilter.update(sample, parameters)` boundary; the repository does not define a class named `CursorPipeline`. It starts disabled, supports explicit enable/disable and emergency bypass through application controls and safety paths, queues captured events, runs filtering on a worker and sends output through a separate interface. The desktop application owns global Ctrl+Alt+S (ON) and Ctrl+Alt+D (OFF) shortcuts; no emergency-bypass shortcut is registered. Enabling resets stateful pipeline state and is refused while bypass work remains pending. Bypass is serialized against the short output call, not filter computation, so no filtered position can be emitted after bypass returns. It rejects non-increasing sequence/timestamps at input and checks worker ordering independently. Sample age is rechecked after filtering; stale queued events use the latest raw position, while transitions reconcile to the latest button state. Output failure latches a fault, disables filtering, reports whether best-effort raw restoration actually returned, discards remaining queued events without repeated output, and requires explicit output-recovery acknowledgment to re-enable. Uncertain synthetic button state blocks reactivation. Native restoration remains best-effort; no completion is claimed when the output call raises. No UI starts or enables it.

The event queue is hard-bounded (default 512). Adjacent moves coalesce to the latest; button events separate runs and are not silently removed. If pressure remains, the current event fails open to Windows and filtering disables. A rejected button transition is counted; queued transitions are reconciled against the latest observed native button state. Out-of-order movement records are consumed and dropped to prevent a stale coordinate rewind, while button transitions pass through and cannot replace the last ordered restore coordinate. This maintains final state where native output succeeds but can cancel a click under saturation. Stale samples default to 100 ms and filter work to 25 ms; both are configurable and provisional. A worker output failure cannot guarantee restoration of the current swallowed event; future input passes through. The output fault, raw restoration outcome, dropped queue count and uncertain button state are observable in diagnostics.

The repository currently targets Windows 10 version 1803+ conservatively; the PMv2 context itself is documented from version 1703, so the release floor remains a decision. Hook startup now creates and signals the message queue before readiness, reports ready only after installation, and coordinates stop-during-startup through events/condition synchronization. Handles are always unhooked in `finally`; both unhooks are attempted and failures are surfaced. Shutdown joins the hook thread and repeated stop is safe. Portable lifecycle mocks cover these control paths, but do not verify hook callback dispatch, DPI virtualization, `SendInput`, hotkey response, or target-machine latency. The opt-in native install/uninstall smoke test remains unrun.

### Motion analysis: `analysis.MotionAnalyzer` — implemented

```text
update(sample: MouseSample) -> MotionMetrics
reset() -> None
```

Computes causal deltas/speed/signed acceleration and maintains a bounded rolling window. It does not infer interaction labels. Real-time `MotionMetrics` tremor energy fields remain `None`; an offline diagnostic exists separately in `spectral.py` and is never called by the filter hot path. The analyzer reports a `TIMESTAMP_GAP` reset when the caller-supplied maximum interval is exceeded.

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

Stage 4 adds per-scenario and equal-weight scenario aggregate mean/median summaries for available metrics; null values are omitted and scenario count is retained. Adaptive reports also summarize Q-scale range, adaptive-factor mean, covariance validity counts and minimum covariance eigenvalues. Timing is machine-dependent and not treated as a deterministic expected value. Reports identify source as `synthetic`, `manual` or `recorded`.

### Stage 3 residual adaptation and context policy — implemented, experimental

`AdaptiveKalmanFilter` follows the robust self-adaptive Kalman method of Chen and Tu (2022): the pre-fit innovation magnitude and previous measurement scale set `Omega`; the measurement covariance update uses the **previous post-fit residual** and previous corrected observation covariance; after correction, the current post-fit residual contributes to process covariance adaptation. See [the paper (DOI 10.1177/00202940221083548)](https://doi.org/10.1177/00202940221083548). The paper's target-tracking model is not cursor validation.

This repository retains its 2D constant-velocity cursor state, uses actual sample `dt`, and projects the paper's matrix Q update onto the existing continuous-white-acceleration Q template by scalar trace ratio. That projection, Euclidean 2D innovation norm/RMS per-axis sigma, initial conditions and configured Q/R bounds are explicit implementation choices requiring further evaluation; they are not claims made by the paper. R is checked for symmetry/PSD before configured eigenvalue bounds are applied. State covariance correction uses Joseph form. Numerical failures reset filter state.

`ContextProvider.latest(now_s)` supplies only a validated, fresh context record. `ScriptedContextProvider` accepts simulated/manual records for experiments; it does not infer or represent ML predictions. `ParameterPolicy.choose(metrics, context, base)` centrally maps the four labels to provisional profiles, applies parameter bounds, 10% per-sample rate limits and three-observation switch confirmation. Missing/expired contexts target the fallback profile; EMA alpha is not changed. Idle and navigation currently use neutral multipliers because this experiment provided no basis for stronger idle smoothing.

Policy bounds, profiles and base filter parameters remain configurable constructor inputs. Stage 6 adds local user calibration and profile persistence, but no device-specific model or universal tremor profile. Motion speed adjusts policy target Q/R, personalized values provide bounded initialization, and RSA-KF residuals adjust covariance within configured bounds. Event timing uses timestamps rather than a fixed device polling rate; synthetic tests cover 60/125/500 Hz and irregular intervals, not OS hook scheduling.

`ContextAwareAdaptiveFilter` composes analysis, provider, policy and RSA-KF while preserving context status/source metadata. The Stage 3 comparison executes five base paths over the same 18 seeded scenarios; when personalized parameters are supplied, it adds a sixth personalized-context path using an independent provider with the same context script. The report is `experiments/results/stage3_reference_comparison.json`; it includes per-sample Q/R/covariance diagnostics and local timing. Results show scenario-dependent stability/responsiveness tradeoffs; fixture results do not establish universal improvement, cursor efficacy, or target-machine real-time performance. Simulated labels remain explicitly marked `source="simulated"`.

### Stage 4 recorded replay and spectral diagnostics

`experiments/run_recorded_comparison.py` accepts a recorded CSV and provenance JSON, optionally plus a JSON script of manual/simulated contexts. It runs raw, EMA, standard Kalman, RSA-KF and context-aware adaptive paths against the same immutable timestamped frames. The output includes source/hash/count/timestamp range, filter settings, gap threshold and context script. Metric values requiring intended coordinates remain null unless both intended columns were actually present; no score is inferred from observed movement.

`spectral.sampling_diagnostics` reports median interval, sample rate, maximum relative interval deviation, Nyquist frequency and DFT-bin spacing `sample_rate / sample_count`. `analyze_tremor_band` requires a caller-supplied `(low_hz, high_hz)`; there is no default or clinical band. The caller must supply one continuous segment; comparison diagnostics are withheld for replays that contain segment resets. It requires at least 64 points by default, strictly increasing timestamps/sequences, maximum interval deviation within a configurable tolerance (default 5%), a band within Nyquist, and band width at least one frequency bin. Irregular sampling is marked unavailable; no interpolation/resampling is silently applied. Suitable x/y coordinates are independently detrended with least-squares linear trends, multiplied by a Hann window and transformed with a window-power-normalized one-sided periodogram; integrated axis energies and their sum are reported in px². The Hann window reduces but does not remove leakage; DFT-bin spacing is duration-limited and detrending can remove low-frequency intentional movement. Cross-axis phase/covariance is not modeled. This is a descriptive offline coordinate-energy diagnostic, not a clinically meaningful tremor estimate. NumPy is reused; SciPy is not required.

`run_stage4_validation.py` writes the 18 Stage 3 scenarios plus an additional curved path (19 total), aggregate metrics, explicit 6 Hz synthetic-fixture spectral-residual comparison and status decisions to `experiments/results/stage4_validation.json`. Its `(5,7) Hz` band only inspects the generated 6 Hz fixture; it is not a selected human/clinical range. Generated trajectories and simulated labels do not establish real-user efficacy.

In the seeded reference run, synthetic-tremor RMS error (px, raw/EMA/standard Kalman/RSA-KF/context-aware) was `0.672/4.496/0.351/0.378/0.410`; fast intentional motion was `0.000/18.679/0.796/3.319/2.753`; sudden movement-and-hold was `0.000/12.550/14.745/19.847/17.291`. These values include intentionally clean paths where raw equals supplied intent and therefore has zero error. In the 6 Hz fixture, the explicit offline diagnostic was available for all five output residuals; observed input combined 5–7 Hz energy was `0.499 px²`, while residual energy varied by method (standard Kalman `0.066 px²`, RSA-KF/context-aware `0.092 px²`, EMA `0.123 px²`, raw `0.499 px²`). The one-second fixture has about 0.984 Hz DFT-bin spacing and illustrates a generated signal only. All 1,198 covariance snapshots per adaptive path were valid under implemented numerical checks; Q scale hit its configured upper bound in some cases. Per-scenario results and machine-local timings are in the JSON. Scenario means do not make the methods interchangeable or rank them universally.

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

### Calibration and personalization: Stage 6 implemented, synthetic-only validation

`CalibrationSession` is a GUI-independent state manager with `created`, `collecting`, `ready`, `completed` and `failed` states. It requires explicit baseline movement, precision movement, general movement and stationary observation tasks; minimum sample counts are configurable per task and a minimum duration is optional. Configurable task checks distinguish nonzero intentional baseline/general movement, adequate precision path length and excessive movement in stationary observation; these are collection-quality checks, not tremor thresholds. Sequence/timestamp order is strict across a session, injected samples are rejected, invalid task transitions raise typed errors, incomplete tasks remain collectable, and cancellation can move the session to `FAILED`. Session raw samples are held only in memory and cleared after each task; a finalized `CalibrationResult` contains summaries only.

`CalibrationMetrics` report mean/median/p90 speed, mean/p90 absolute acceleration, directional consistency, direction-change count, task-specific positional variability, stationary x/y variance, mean/median interval, sample rate, maximum relative interval jitter and sample-domain second-difference energy. Baseline/general variability is residual RMS around a least-squares linear path; precision variability is perpendicular RMS from the endpoint chord; stationary variability is RMS about the task mean. These are descriptive task-conditioned measures, not tremor diagnoses. Optional spectral energy reuses `spectral.analyze_tremor_band`, and is attempted only when a caller explicitly supplies a band; its own sample-count, regularity, Nyquist and frequency-resolution gates can report unavailable.

`estimate_personalized_parameters(result, defaults, policy_defaults, bounds)` uses reliable baseline median speed for a bounded Q responsiveness adjustment; reliable general p90 speed squared for initial velocity uncertainty; and stationary coordinate variance for R/initial position uncertainty only when precision movement is reliable and below a configurable variability guard. Otherwise each affected parameter keeps its safe default. Fine-movement variability never increases R; stationary variance can only reduce R to the configured lower bound and never above default. Estimates are clipped to the intersection of declared personalization and context-policy Q/R bounds. Parameter source labels make fallback choices observable. Context labels remain an independent `ParameterPolicy` input; RSA-KF residual Q/R adaptation remains the numerical filter's responsibility.

`UserCalibrationProfile` schema v1 stores UTC creation/calibration metadata, task summaries/quality, parameter provenance, status and recalibration indicators, without raw samples or direct identifiers. `ProfileStore` uses strict JSON validation and same-directory atomic replace. Missing/corrupt/incompatible/expired/recalibration-required states are explicit. Expiration is checked only when a consumer configures `max_age_days`; no silent default expiry is assumed. A complete but low-quality session can produce `ready_with_fallbacks`: unreliable estimates use safe defaults and their reasons are retained, while the caller may prompt for recalibration. Applying a profile requires an explicit `ProfileLoadResult(status="loaded")` through `ContextAwareAdaptiveFilter.apply_profile`; reset is explicit through `reset_personalization`. Application resets filter/policy state so the next filter output initializes at its observed coordinate; it does not start or enable Windows I/O. The desktop caller must serialize profile changes on the pipeline's owner/control boundary.

`experiments/run_stage6_personalization.py` creates only seeded synthetic calibration trajectories and compares six methods over identical replay frames: raw, EMA, standard Kalman, RSA-KF, context-aware default and personalized context-aware. It includes synthetic fast and subpixel fine-movement paths, parameter stability, same-fixture computational repeatability and an insufficient-calibration fallback case. Results are engineering fixtures, not participant evidence or efficacy claims. Recorded trajectories can use the comparison API when approved inputs become available; no recorded user dataset is currently present.

### Interaction Confidence Score: deferred, unavailable

```text
update(metrics: MotionMetrics, context: InteractionContext | None,
       result: FilterResult) -> float | None
```

The score is currently unavailable (`FilterResult.confidence_score=None`). There is no established target construct, independently annotated reference outcome, or calibration set. Combining motion consistency, sample regularity, residuals, context freshness or prediction quality with guessed weights would produce a number without a validated interpretation; residual magnitude, RSA-KF `Omega`, and classifier confidence are not ICS. A future calibration plan must first define what the score means, obtain consented independent annotations/outcomes, pre-register candidate indicators, fit/calibrate on training participants/sessions, and report calibration/generalization on held-out participants/sessions. Keep any future classifier probability separate and document its own calibration.

### Pipeline coordinator: `pipeline.ContextAwareAdaptiveFilter`

```text
process(sample: MouseSample) -> FilterResult
reset(reason: str) -> None
```

`ContextAwareAdaptiveFilter.update(sample, base_parameters) -> FilterResult` coordinates motion analysis → latest context → parameter policy → RSA-KF. It owns no OS handles or UI. `apply_profile(ProfileLoadResult)` and `reset_personalization()` are explicit, reset stateful components and do not control the native runtime. The offline `compare_stage3_trajectory` runs raw/EMA/Kalman/RSA-KF/context-aware paths, plus personalized context-aware when requested, over identical replay frames. ICS remains unavailable, so `FilterResult.confidence_score` is `None`. Results can be sent to a future output consumer/diagnostics queue. Stateful modules expose explicit reset behavior.

### Desktop host: `07_DESKTOP_APPLICATION`

Separate services: Windows input adapter, bounded sample queue, processing worker, cursor output adapter, UI/settings controller and logging/diagnostics observer. User settings are parsed/validated in the host and passed as configuration; UI thread never performs sample processing. Start/stop and filter enable/bypass should be explicit lifecycle states. UI updates are coalesced so rendering cannot back up the sample queue.

## Future ML prediction boundary

The filter consumes only `InteractionContext` (`label`, source, freshness/expiry), never model objects or feature frames. The agreed label vocabulary is lowercase at the adapter boundary: `navigation`, `clicking`, `dragging`, `idle` (canonicalized from the existing CLI's title-case outputs). Do not add a fifth class or silently map unknown labels. Current inference code is offline CSV-based with 500 ms windows/100 ms stride and hard labels. Its `predict_from_windows.py` cannot yet be called as a live streaming service. The ML branch should separately define the live feature adapter, model loading/version checks, prediction cadence, timing, error behavior and any calibrated confidence contract. When that interface is published, implement only an adapter in the desktop integration layer and validate schema/version at startup. Until then use explicit simulated labels for filter development.

## Real-time and input-safety design

The Stage 5 prototype has a bounded queue, adjacent-move coalescing, transition accounting, injected-event guard, worker, configurable stale/processing timeout, fail-open behavior and emergency bypass. It uses Win32 low-level hooks and SendInput through `ctypes`, behind a platform-specific module. The portable runtime tests use mocks. Native dispatch, output, DPI, global hotkey and hardware latency remain unverified until the opt-in passive native smoke test and a controlled cursor test are run on supported Windows hardware. No target sampling rate or real-time guarantee is claimed.

## Dependencies and compatibility

- Reuse existing Python conventions. `numpy` is sufficient for core state math. Stage 5 adds no package dependency; Windows APIs are called through the standard-library `ctypes` module, imported only in the explicitly used Win32 adapter. The native prototype requires the PMv2 `SetThreadDpiAwarenessContext` behavior (available from Windows 10 version 1703); the currently documented 1803+ target is conservative and remains a release decision. Native behavior remains unverified. Do not make the filter depend on scikit-learn, pandas, joblib or model files.
- `scipy` is already listed in the ML requirements and may be useful for offline spectral diagnostics, but keep it optional and outside the real-time core unless a concrete estimator requires it. Do not add a visualization dependency for the runtime.
- Desktop framework: Python/PySide6 Essentials with Qt tray APIs. Desktop code is owned by `07_DESKTOP_APPLICATION/`; the filtering core remains independent of Qt and Windows APIs. Root `requirements/` files keep module dependency groups organized while one repository-root `.venv` is used for development and tests. Model-compatible NumPy/scikit-learn pins remain shared; production packaging may later split binaries without changing this development environment.
- The ML branch may change inference packaging independently. The stable boundary is the small prediction/context record, not shared imports from its training scripts.

## Test approach

Stage 4 tests exercise consent/provenance/pseudonym/hash validation, timestamp/coordinate/reset replay, absence of unsupplied intent, sampling regularity/Nyquist/resolution and known-sinusoid spectral behavior, metric aggregation, all five methods on identical frames, context transitions/fallback/hysteresis, reproducibility and covariance validity. A tiny generated temporary fixture tests the loader contract; it is not participant data. The suite reports 18 synthetic scenarios. No approved recorded dataset is present, so real-recording validation is explicitly **BLOCKED**. Windows queue/hardware timing and ML adapter tests remain future work. Existing root tests concern collection/data/artifacts; do not use them as evidence that desktop runtime works.

Suggested layers: unit tests for matrices, covariance symmetry/positive definiteness, EMA time response, reset and invalid samples; policy tests for every label, stale/unknown fallback, parameter bounds and transition smoothing; deterministic integration tests for the pipeline; replay/performance tests for queue saturation and bounded processing. ML adapter contract tests should use stubbed prediction records and verify vocabulary/freshness, without loading or modifying the other branch's artifacts. The repository's existing root tests concern collection/data/artifacts; do not use them as evidence that this proposed runtime works.
