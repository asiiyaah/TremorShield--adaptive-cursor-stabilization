# Adaptive Kalman and Windows Desktop Technical Audit

Audit date: 2026-12-16
Repository: `[local path removed] (2)/tremorshield`
Branch: `integration/ml-adaptive-kalman`
HEAD: `38d6e59ef2fb8281342f1d9fbadc2133645b8812`

## Executive assessment

The branch is synchronized with `origin/integration/ml-adaptive-kalman`; the worktree was clean before the report was created. The Adaptive Kalman implementation is a substantial, unit-tested 2D cursor filter, and the desktop application contains an actual optional Windows hook, bounded event queue, worker, filter adapter, and `SendInput` output path. Those facts establish implementation and portable behavior, not correctness or safety on a live Windows desktop: no native end-to-end cursor test was run.

The desktop ML integration is not connected. There is no live feature-window producer and no production inference backend. The service interfaces and artifact checks are scaffolding that are exercised with fakes. The offline 46-feature names are mirrored in the desktop contract, but numerical parity cannot be established because event semantics and coordinate units differ and there are no shared-extractor golden fixtures.

| Readiness area | Verdict | Evidence-based summary |
|---|---|---|
| Adaptive Kalman implementation | **PARTIALLY READY (core implementation)** | Executable variable-dt 2D RSA-KF with covariance checks and 130 Phase 06 tests passing. A possible equation/design mismatch in Q adaptation needs mathematical review; native-input behavior is not validated. |
| Windows desktop application | **PARTIALLY READY (implementation; live operation unverified)** | Qt tray/dashboard and explicit OFF/ON/BYPASS lifecycle; native hook and cursor-output adapters exist. Five GUI test modules could not import because PySide6 is missing, and native hook/output was not exercised. |
| Live ML feature generation | **NOT READY** | No producer/window builder; event mapping, units, normalization and feature parity are unresolved. |
| End-to-end ML runtime integration | **NOT READY** | Async interfaces and trust checks exist, but no approved deployment is wired, no concrete backend exists, and runtime factory supplies an empty scripted context provider. |

These readiness labels describe software implementation evidence only. They are not production, efficacy, or clinical validation.

## 1. Repository and branch verification

- Repository root: `[local path removed] (2)/tremorshield`.
- Current branch: `integration/ml-adaptive-kalman`.
- HEAD: `38d6e59ef2fb8281342f1d9fbadc2133645b8812`.
- Upstream: `origin/integration/ml-adaptive-kalman`.
- `git rev-list --left-right --count HEAD...@{u}` returned `0 0`.
- `git status --short --branch` showed only the branch/upstream header and no changes before creating this report. No source, data, model, or test file was edited.
- The corrected generation directory `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/` and `05_ML_MODELS/models/ml_schema.json` are present in this checkout. The generation directory contains feature CSVs, window indexes, windowed-event CSVs and `generation_manifest.json`; this audit did not regenerate or alter them.

## 2. Application architecture and event path

### Main components

| File | Actual responsibility and status |
|---|---|
| `07_DESKTOP_APPLICATION/src/tremorshield_desktop/__main__.py` | Desktop entry point; delegates to the application launch routine. |
| `07_DESKTOP_APPLICATION/src/tremorshield_desktop/application.py` | Implemented PySide6 `DesktopApplication`: creates the tray/dashboard, settings and diagnostics services, configures per-user logging, creates `RuntimeController`, and runs runtime actions on `QThread` workers. The runtime factory is lazy, so normal startup does not install hooks. |
| `07_DESKTOP_APPLICATION/src/tremorshield_desktop/runtime_controller.py` | Implemented synchronized OFF/STARTING/ON/BYPASS/ERROR lifecycle. Activation starts then enables the backend; bypass/deactivation/close disable filtering and stop resources. |
| `07_DESKTOP_APPLICATION/src/tremorshield_desktop/runtime_factory.py` | Implemented adapter that imports Phase 06 lazily, selects context-aware/adaptive-Kalman/Kalman/EMA filter, maps filter-strength settings to bounded Q/R/EMA parameters, and creates Win32 runtime on demand. `context_aware` uses `ScriptedContextProvider(())`, an empty provider, not ML. |
| `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/win32.py` | Implemented ctypes low-level mouse/keyboard hooks and `SendInput` output adapter. Native APIs are constructed only on Windows and when runtime activation occurs. |
| `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/events.py` | Implemented immutable `MouseIoEvent` record and conversion to Phase 06 `MouseSample`. |
| `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/queue.py` | Implemented bounded event queue; adjacent movements can coalesce, button transitions are preserved or cause explicit rejection/overflow. |
| `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/runtime.py` | Implemented disabled-by-default producer/worker/filter/output controller, diagnostics, stale/slow/overflow fail-open behavior, bypass, and output-fault handling. |
| `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/pipeline.py` | Implemented `ContextAwareAdaptiveFilter`: queries a context provider, applies `ParameterPolicy`, then calls `AdaptiveKalmanFilter`; absent context follows policy fallback. |
| `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/filters/adaptive_kalman.py` | Implemented adaptive 2D constant-velocity filter (details below). |
| `07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/ml_contract.py` | Implemented data contracts, 46 ordered feature names, deployment metadata structures, `FeatureVector`, and an `InferenceBackend` protocol. It does not provide a classifier or feature producer. |
| `07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/model_manager.py` | Implemented pinned-revision artifact retrieval/cache and configured SHA-256 verification. Caller-supplied digests are not publisher-authenticated by this component; it does not deserialize models. |
| `07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/inference_service.py` | Implemented async service infrastructure. A dedicated worker loads an injected backend and handles a one-pending-window queue; a new pending feature replaces the older pending one. It has no cursor reference. |
| `07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/prediction_adapter.py` | Implemented version/label/sequence/time validation and conversion of accepted model labels into Phase 06 `InteractionContext`. |

Settings/profile/calibration services and the tray/dashboard widgets are implemented separately. Settings and diagnostics do not supply the live ML feature stream. Logs/settings are written under the per-user application configuration directory, not the repository. No application launch was performed in this audit.

### One event from capture to output

1. On explicit runtime activation, `DesktopApplication` calls `RuntimeController.activate()` from a worker. `create_default_runtime()` creates the `DesktopFilterPipeline` and Win32 adapters; `MouseIoRuntime.start()` starts its worker and then starts `Win32MouseInputSource`. Runtime starts disabled and is enabled only after successful startup.
2. `Win32MouseInputSource._message_thread()` sets per-thread Per-Monitor-V2 DPI awareness and installs `WH_MOUSE_LL` (and, when enabled, keyboard hook). Its mouse callback converts supported move/left/right/middle transitions to a `MouseIoEvent`, timestamps with `perf_counter()`, assigns an increasing sequence and tracks pressed buttons. Injected events are forwarded as injected and passed through. Wheel and X-button messages are not consumed by the current mapping.
3. The hook calls `MouseIoRuntime.handle_native_event()`. While enabled, valid events enter `BoundedMouseEventQueue`; the hook does not run filtering. Events that are stale in order, queue-rejected, or received while bypassed fail open/pass through. The queue can coalesce adjacent moves.
4. `MouseIoRuntime._worker_main()` converts the record to `MouseSample` and calls `DesktopFilterPipeline.update()`. The selected Phase 06 filter returns a new position. A context-aware mode queries the empty scripted provider in the current default factory, so its current context is missing/fallback.
5. Before output the worker rechecks the enabled/bypass state and timing. `Win32CursorOutput.move_to()` reads current virtual-screen bounds, converts signed screen pixel coordinates to SendInput absolute virtual-desktop coordinates, and calls `SendInput`. Supported button transitions are replayed in the filtered path. If bypassed, the runtime restores the latest raw position and reconciles button state. The injection tag/OS injected flag prevent feedback reprocessing.
6. Queue overflow, stale/slow processing, filter exceptions or output failures invoke bypass/fail-open or latch an output fault. A Ctrl+Alt+F12 low-level keyboard callback requests emergency bypass.

The pipeline runs the filter in its worker. Defaults in `runtime_factory.py` are Q `600.0`, measurement variance `4.0 px²`, EMA alpha `0.30`, minimum dt `0.001 s`, and maximum dt `0.20 s`. Runtime defaults are a 512-event queue, maximum sample age `0.10 s`, and processing budget `0.025 s`. These are configured bounds/guards, not measured production latency guarantees.

## 3. Adaptive Kalman mathematical review

### State and equations in executable code

`StandardKalmanFilter` and `AdaptiveKalmanFilter` use state `x = [x, y, vx, vy]ᵀ` and observe position only, with `H = [[1,0,0,0],[0,1,0,0]]`. For actual elapsed interval `dt`, transition matrix is constant-velocity:

```text
F = [[1,0,dt,0], [0,1,0,dt], [0,0,1,0], [0,0,0,1]]
```

For scalar continuous white-acceleration spectral density `q`, Q contains independent x/y blocks `q * [[dt³/3, dt²/2], [dt²/2, dt]]` placed at each position/velocity pair. Prediction is `x⁻ = F x`, `P⁻ = F P Fᵀ + Q`. Innovation is `ν = z − H x⁻`; `S = H P⁻ Hᵀ + R`; gain is solved as `K = P⁻ Hᵀ S⁻¹` using a linear solve. Correction is `x = x⁻ + Kν`. Covariance uses Joseph form `(I−KH)P⁻(I−KH)ᵀ + KRKᵀ`, then symmetrizes after validation.

The standard filter uses isotropic fixed `R = measurement_noise_px2 * I`. Both filters initialize position from the first sample and velocity to zero. Standard Kalman initializes position covariance at configured `25 px²`, velocity variance at `10,000 px²/s²`; adaptive defaults position variance to measurement noise and the same velocity variance. Adaptive `R` starts as the configured measurement variance.

### Adaptive behavior, timestamps, faults and limits

- `MotionAnalyzer` enforces finite sample values via `MouseSample`, strictly increasing sequence and timestamp, and positive `dt`; it rejects `dt < min_dt_s`. If `dt > max_dt_s`, it clears motion history and the adaptive filter reinitializes from the current position rather than predicting across the gap.
- `Omega = 1` when Euclidean innovation norm is within the RMS per-axis measurement sigma, else `sigma / innovation_norm`. Adaptive R combines rescaled prior R with an outer product of the previous posterior residual plus previous corrected observation covariance, then eigenvalue-bounds it to configured multiples of base measurement noise (`0.25–25` by default).
- Adaptive Q starts with the CV Q(dt) template times prior scalar q scale. A matrix proposal is formed from `Omega * Qcandidate + (1−Omega) * K * residual * residualᵀ * Kᵀ` and projected back to a scalar multiple of Q(dt), clamped to `0.05–20` by default. The resulting Q/R and minimum covariance eigenvalues are exposed through `AdaptationSnapshot`.
- State/covariance dimensions, finiteness, symmetry and PSD tolerance are checked. Singular solves or invalid values reset the filter and raise `NumericalStabilityError`; no explicit measurement outlier rejection or coordinate-jump detector is present. Large innovations influence adaptive noise rather than being discarded.
- `MotionAnalyzer` acceleration is signed finite difference of speed; it exposes no frequency-domain tremor energy (`None`). Its bounded history is diagnostic state, not a robust estimator/outlier filter.
- Complexity per event is a few small (2x2/4x4) matrix operations and eigensolver checks; no target-machine timing evidence was obtained. Runtime limits filter work to 25 ms by default and fails open if exceeded, but does not prove sustained real-time performance.

### Mathematical design discrepancy requiring review

`AdaptiveKalmanFilter.update()` labels the Q update “Eq. (32)” and describes `mu_k`; however `_step()` returns `posterior_residual = measurement − H * corrected_state`, and that returned residual is passed into `adaptive_component = K @ outer(residual,residual) @ K.T`. This is the post-correction residual, not the predicted innovation `nu` computed earlier in `_step()`. The source docstring also explicitly says the repository projects the paper’s fixed-step 3D equations onto a variable-dt 2D CV model. The code is therefore a documented adaptation, not a literal reproduction of the referenced paper. A domain/mathematical owner should decide whether the posterior residual is intended before claiming equation-level equivalence. This audit did not change the algorithm or assert that it is incorrect.

Filter input comes from live hook events in the configured default runtime; it is not inherently simulated. The test suites also exercise synthetic/replay samples. Native event capture itself was not run here.

## 4. Coordinates and desktop-to-training compatibility

`MouseIoEvent` uses integer Windows screen coordinates. The hook copies `MSLLHOOKSTRUCT.pt` and configures its thread as Per-Monitor-V2 DPI-aware. These are signed physical desktop pixel positions; negative x/y values are possible on monitors left/above the primary display. `MouseSample` stores them as floating-point pixel values without normalization. The filter operates in those caller-defined pixel units.

For output, `Win32CursorOutput` obtains virtual desktop origin and dimensions and maps `(x−left, y−top)` to inclusive 0–65535 SendInput values. Mapping uses round-half-up and rejects out-of-desktop coordinates instead of clamping. This is output encoding, not feature normalization. The Windows layout can include negative origins; the mapping uses the virtual screen origin and size. Display topology is queried for output; there is no learned scale conversion to the training coordinate system.

The collection/ML contract describes browser `clientX/clientY` (viewport-relative CSS/client coordinates), without normalization in the checked-in 46-feature extraction path. The model does not use absolute position means, so a pure translation alone leaves difference/spread features invariant. Scale-sensitive values include dx/dy, velocity, vx/vy, acceleration, path length, net displacement, x/y standard deviation/range and path while held. Browser zoom/device-pixel ratio, CSS vs physical pixels, event sampling and multi-monitor layout can alter these values. No approved or verified browser-to-Windows conversion exists; compatibility remains **UNVERIFIED**. Do not divide by screen size or apply a scale based only on matching feature names.

## 5. Offline 46-feature contract and live parity

The current reference files are `05_ML_MODELS/models/feature_columns.json`, `05_ML_MODELS/models/ml_schema.json`, and the offline implementation `05_ML_MODELS/common/windowing.py`. The corrected generation folder specified by the task is present. Schema declares 46 ordered numeric columns, four labels `Navigation`, `Clicking`, `Dragging`, `Idle`, and window settings 500 ms, 100 ms stride, minimum 5 events and minimum 200 ms observed span. These facts do not prove live feature equivalence. The offline extraction receives event-derived/state-enriched columns; the Windows hook currently provides coordinates, monotonic timestamps, move/button transition kind, button state, sequence and injected flag.

No jerk or curvature feature exists in the current 46-column schema. “Acceleration” means the existing offline `acceleration_observed` series, not a new Kalman-state acceleration estimate. Direction-change features summarize the existing offline angle series. The standard/adaptive Kalman output is filtered position; it is not used as the offline extractor's observed trajectory. The offline extractor builds event-derived kinematics and binary held-state history before slicing features into windows.

Compatibility statuses below indicate whether equivalence is established today. Since a live builder/shared public extractor is absent, no feature is marked **EXACT MATCH**.

| Feature(s) | Offline calculation | Live desktop source available? | Compatibility | Missing information |
|---|---|---|---|---|
| `window_duration_sec` | Window end minus start in elapsed seconds. | Monotonic event timestamp (`perf_counter`). | IMPLEMENTABLE WITH DOCUMENTED CONVERSION | Window producer, origin/partial-window policy and matching start/end convention. |
| `n_events` | Number of event rows in accepted window. | Supported native move and left/right/middle transitions. | PARTIAL | Offline event inclusion rules and queue move-coalescing means event counts can differ. |
| `n_move_events` | Count event type `move`. | `MouseIoEvent.kind == move`. | PARTIAL | Queue coalescing changes observed move count; no feature builder consumes the raw stream. |
| `n_press_events` | Count generic `press`. | Native left/right/middle down events. | PARTIAL | Map multiple physical buttons to one generic event consistently. |
| `n_release_events` | Count generic `release`. | Native left/right/middle up events. | PARTIAL | Same generic mapping and interrupted/missing-button transition behavior. |
| `n_double_click_events` | Count explicit offline `double_click` event. | No corresponding native event; down/up are available. | UNAVAILABLE | Offline double-click is task/heuristic-specific; a global native equivalent is not defined. |
| `velocity_mean`, `velocity_std`, `velocity_median`, `velocity_p10`, `velocity_p90`, `velocity_max` | Aggregates of per-event `velocity_observed`; population std/percentiles per offline helpers. | Timestamped x/y positions permit speed calculation. | UNVERIFIED | Sampling, equal-time handling, coalescing, coordinate units and exact offline derivation parity. |
| `vx_mean`, `vx_std`, `vy_mean`, `vy_std` | Aggregates of offline per-event observed velocity components. | Timestamped x/y positions permit component differences/rates. | UNVERIFIED | Same timing and coordinate issues; no shared derived-kinematics implementation. |
| `dx_mean`, `dx_std`, `dy_mean`, `dy_std` | Aggregates of per-event `dx_observed`/`dy_observed`. | Consecutive hook positions permit deltas. | UNVERIFIED | Queue may coalesce intermediate moves; segment/gap and coordinate transforms are unsettled. |
| `acceleration_mean`, `acceleration_std`, `acceleration_median`, `acceleration_p90`, `acceleration_max` | Aggregate of offline `acceleration_observed` (derived from event stream). | Position/time are available to derive a speed derivative. | UNVERIFIED | Exact offline handling at first event, duplicate timestamps, missing/coalesced events and gaps. Kalman output is not a substitute. |
| `direction_change_mean`, `direction_change_std`, `direction_change_median`, `direction_change_p90` | Aggregate of offline `direction_change_observed`. | Position deltas permit angles. | UNVERIFIED | Angle convention, wraparound, zero-displacement and missing-event behavior must be shared. |
| `path_length` | Sum of paired step magnitudes `sqrt(dx²+dy²)`. | Ordered positions permit step lengths. | UNVERIFIED | Missing/coalesced moves and coordinate scale alter value; shared parity fixture required. |
| `net_displacement` | Magnitude of summed dx/dy. | Ordered positions permit endpoint displacement. | UNVERIFIED | Same event and coordinate semantics required. |
| `path_straightness` | Net displacement / path length; NaN if path length is zero. | Derivable from positions. | UNVERIFIED | Must match path pairing, zero-path and missing-value behavior. |
| `pause_ratio` | Fraction of speeds ≤ 10% of positive-speed median; 1 if no positive speeds. | Derivable if live speed series matches offline series. | UNVERIFIED | Speed-series parity, NaN policy and window boundary semantics. |
| `x_std`, `y_std`, `x_range`, `y_range` | Population coordinate standard deviation and max–min over event positions. | Absolute hook x/y positions available. | UNVERIFIED | Training browser client pixels vs Windows physical pixels and event sampling. Translation cancels for these spread statistics but scale does not. |
| `held_fraction` | Mean offline binary `button_down` state across events. | Current pressed-button set available for supported buttons. | PARTIAL | Offline is one generic held bit; native has several buttons; coalesced events and initial state need defined mapping. |
| `held_at_start`, `held_at_end` | First/last generic binary held state in window. | Current pressed-button set available. | PARTIAL | Same binary mapping plus exact inclusive/exclusive boundary and cross-window state semantics. |
| `n_button_changes` | Sum of absolute differences in generic binary held state. | Native transitions are emitted. | PARTIAL | Multi-button-to-one-bit policy, transition loss/recovery and event mapping. |
| `hold_duration_end` | Offline stateful hold-duration value on last event. | Transition timestamps can support a duration. | UNVERIFIED | Whether overlapping button holds combine, window start vs trial start state, reset semantics. |
| `time_since_press_end`, `time_since_release_end` | Offline elapsed time since last generic press/release, capped at 5 s. | Native transition times are available. | UNVERIFIED | Initial-state rule, history across windows/trials/gaps and generic button mapping. |
| `path_while_held` | Sum of coordinate step lengths whose destination event has held state. | Position and button state available. | UNVERIFIED | Training-vs-desktop units, destination-event convention, coalescing and button aggregation. |
| `held_move_ratio` | Held movement path / total path, with extractor-defined zero-path handling. | Position and button state available. | UNVERIFIED | Same held-state and step-pair semantics; zero-path behavior must be golden-tested. |

The schema contains no “drag feature” as a separate numeric column; dragging is a target class inferred from event-derived features. Jerk and curvature are not in the list. The desktop's `FeatureVector` validates tuple length, numeric values and rejects infinities (NaN is permitted), but that contract does not generate or impute values. Offline model preprocessing must remain the saved training pipeline's responsibility.

## 6. Integration documents compared with source

- `AUDIT/ML_INTEGRATION_PLAN.md` accurately says the integration is blocked on coordinate/event semantics, model handoff and feature producer; it accurately identifies the empty scripted provider and missing end-to-end wiring.
- `07_DESKTOP_APPLICATION/ML_INTEGRATION_CONTRACT.md` accurately distinguishes implemented interfaces from pending feature generation/backend/runtime work, and records the 46 feature names, browser-vs-Windows coordinate mismatch and need for golden parity fixtures. Its documented pipeline is an intended future flow, not current wiring.
- `07_DESKTOP_APPLICATION/DEVELOPER_SETUP.md` is stale at section B: it tells users the current integration branch is `feature/adaptive-kalman-desktop` and provides switch/pull commands for that name. Current checkout is `integration/ml-adaptive-kalman`.
- Git history resolves the branch discrepancy as stale branch guidance, not evidence of separate missing implementation: commit `8aa749590ec414035c7bf51935a86a6a2b16f930` is titled “Merge adaptive Kalman desktop into ML integration” and has the feature branch commit `a64133da89ba535c8e134755ade8387bae62bd5a` as a parent. `git merge-base --is-ancestor origin/feature/adaptive-kalman-desktop integration/ml-adaptive-kalman` succeeded. The integration branch also has later commits. Thus the feature branch history was integrated, while the setup paragraph did not get updated. The file was not changed in this audit.
- The task named `TREMORSHIELD_MASTER_PROJECT_DOCUMENTATION.md`; that exact root path is not present in this checkout. The focused integration plan/contract were available and inspected.
- Paths cited by older handoff text such as `05_ML_MODELS/feature_columns.json` are inaccurate in this tree; actual schema files are under `05_ML_MODELS/models/`. Current integration documents already identify that correction.

## 7. Tests and execution evidence

### Commands run

```powershell
.\venv\Scripts\python.exe -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER\tests -v
.\venv\Scripts\python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION\tests -v
```

Both used `-B`. Phase 06 completed **130 tests in 5.681 s: OK**. It covers contracts/replay, motion analysis, EMA/standard/adaptive Kalman, context policy/fallback, covariance diagnostics, calibration, mocked I/O queue/runtime lifecycle, and coordinate conversion. It does not verify actual native hooks or physical cursor output.

Desktop discovery reported **56 tests run, with 5 module import errors**. The 5 GUI-containing modules (`test_about_widget`, `test_calibration_profile_widgets`, `test_desktop_application`, `test_desktop_diagnostics`, `test_desktop_settings`) could not import because `PySide6` is not installed in the active `venv`. The other discovered tests passed, including ML integration fake-backend/model-manager tests, runtime controller, profile services and packaging resource tests. No installation was attempted. Test README also describes native hook checks as opt-in; none was invoked.

### What the tests establish and do not establish

The Phase 06 suite provides strong deterministic unit/mock coverage of equations, resets and fail-open logic. Desktop tests exercise interfaces and fake model backends, not actual joblib model loading or real inference. These tests do not establish 46-feature parity, Windows hook delivery under load, cursor movement under multi-monitor/DPI configurations, GUI behavior in this environment, sustained latency, or safety/usability with a person.

## 8. ML integration readiness matrix

| Capability | Status | Evidence / source | Blocking requirement |
|---|---|---|---|
| Mouse event capture | PARTIALLY VERIFIED | `windows_io/win32.py` hook code; mocked hook lifecycle tests | Native hook not run on target Windows session; live OS/input compatibility and load behavior unknown. |
| Event representation | PARTIALLY VERIFIED | `windows_io/events.py`, `queue.py`, runtime diagnostics | Captures supported movement and three buttons; wheel/X buttons pass through; queue coalesces movement, which changes event density. Align event semantics with training. |
| Coordinate compatibility | BLOCKED | Win32 hook/output and offline collection contract | Agree and validate browser client CSS units versus physical desktop pixels, scale/DPI, multi-monitor and sampling behavior. |
| Adaptive Kalman correctness | PARTIALLY VERIFIED | `filters/adaptive_kalman.py`, 130 passing Phase 06 tests | Resolve intended residual in Q adaptation with mathematical owner; collect target runtime evidence; no native integration validation. |
| Live feature-window generation | BLOCKED | No builder in desktop source; offline extractor in `05_ML_MODELS/common/windowing.py` | Publish shared extractor API and bounded stream window producer with matching reset/gap/boundary semantics. |
| 46-feature parity | BLOCKED | Name order in `services/ml_contract.py` mirrors `models/feature_columns.json`; no parity fixture | Need shared code, approved event/coordinate mapping, golden feature vectors and explicit tolerance across edge cases. |
| Prediction scheduling | PARTIALLY VERIFIED (infrastructure) | `AsyncInferenceService` worker and one-item queue, fake-backend tests | No feature producer feeding it; queue replacement/drop policy and inference timing need operational acceptance. |
| Model runtime interface | PARTIALLY VERIFIED (contract only) | `ml_contract.py`, `model_manager.py`, `inference_service.py` | No concrete production sklearn/joblib backend or approved deployment config; hash trust source/authentication and runtime pins need release evidence. |
| Prediction output handling | PARTIALLY VERIFIED (adapter only) | `PredictionAdapter` validates label/model/schema/sequence/time and yields `InteractionContext` | Not wired into default runtime/policy provider. No probability/calibration interface. |
| Context-policy integration | PARTIALLY VERIFIED | `pipeline.py`, policy tests; default factory's empty provider | Production prediction provider/service is not connected to `DesktopFilterPipeline`. |
| Error handling | PARTIALLY VERIFIED | Runtime bypass/fault latch and tests; inference states/errors | Native and real-backend failures not exercised. Define operational recovery/telemetry for actual backend. |
| Real-time latency | BLOCKED | Configured 25 ms worker limit and timing diagnostics | No target-hardware load, queueing, model inference or p50/p95/p99 measurements. |
| Test coverage | PARTIALLY VERIFIED | 130 Phase 06 pass; 51 desktop tests pass, 5 GUI imports fail | Install pinned desktop dependency in a supported environment; add shared feature parity and safe native integration validation. |

## 9. Recommended implementation order

1. Ask the filter/math owner to review the adaptive Q update residual described above; record the intended equation before changing code.
2. Complete ML handoff gates: immutable approved model bundle and authenticated hashes, runtime/dependency pins, label order, preprocessing behavior, coordinate units, native-to-training event mapping, timing/gap rules and model result expiry semantics.
3. Publish one versioned, importable feature extractor shared by offline training and runtime, with non-sensitive golden ordered events and expected 46-feature output. Define numeric tolerance and edge cases (buttons, zero path, gaps, missing movement, scale, boundaries).
4. Add a bounded feature-window service outside both the native hook callback and cursor filter worker; explicitly handle move coalescing, queue overflow, sequence/time, discontinuities and windows invalidated by loss. Connect its output to the existing async service only after parity passes.
5. Implement and validate the concrete model backend using the trusted deployment bundle. Keep approval/provenance fail-closed; exercise cache, load, predict and close using the actual artifact only after release approval.
6. Connect `PredictionAdapter` to the context provider used by the runtime. Verify freshness, stale/out-of-order outputs, fallback and fail-open without allowing model output to mutate cursor coordinates or filter state directly.
7. Run the GUI test suite in the pinned PySide6 environment, then conduct separately approved native hook/cursor tests on representative Windows/DPI/multi-monitor setups. Measure latency and overload behavior before any production-readiness claim.

## Verified facts, unresolved questions, and recommendations

**Verified:** current synced branch/commit; worktree state before report; source-level event and filter flow; filter equations and guards described above; canonical schema order and window configuration; no desktop feature producer; empty scripted default context provider; asynchronous inference interfaces use injected backend; branch-history ancestry; Phase 06 tests pass; PySide6 is missing and prevents five GUI test modules from importing.

**Unresolved:** intended mathematical interpretation of Q adaptation's residual; approved coordinate transform; equivalence of native and collector event/button/window semantics; actual per-user Windows hook/SendInput behavior and latency; real backend compatibility/authenticity; any current model approval status or deployment configuration; whether desktop UI tests pass when dependencies are installed.

**Recommended:** treat Phase 06 as a tested research/engineering filter component, desktop native behavior as unverified, and all live ML stages as blocked until the shared extractor and authenticated model handoff meet the listed parity and runtime gates.
