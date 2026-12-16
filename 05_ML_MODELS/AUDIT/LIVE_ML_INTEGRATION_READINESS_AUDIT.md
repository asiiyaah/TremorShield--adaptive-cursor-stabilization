# TREMORSHIELD Live ML Integration Readiness Audit

**Audit type:** implementation and interface audit only
**Branch:** `integration/ml-adaptive-kalman`
**Starting and final HEAD:** `d2c5f4477b7789d9f6914deda8cac8ae397b405a`
**Audit date:** 2026-12-16

## 1. Executive summary

**Verdict: NOT READY for live ML feature production or model inference.** The repository contains a canonical offline feature extractor, fixed four-class schema, approved window configuration, model validation functions, and desktop-side asynchronous inference/context interfaces. It does not contain a bridge that turns live Windows hook events into the enriched offline event columns or a concrete model backend connected to the desktop application.

The blockers are substantive:

1. **Coordinate mapping is BLOCKED.** The corrected training path uses normalized browser viewport fractions. The Windows hook produces signed physical screen pixels. The hook has per-monitor DPI awareness and cursor-output code can query virtual-screen bounds, but no active-window/client viewport origin, size, or approved pixel-to-training conversion is supplied to an ML event adapter.
2. **Event mapping is BLOCKED.** Native left/right/middle button sets and transitions do not equal the offline generic single-bit `press`/`release` semantics. Drag and double-click event construction differ. The queue can coalesce movement events and reject/drop events on overflow.
3. **Time-window provenance needs a decision.** The offline API converts timestamps to a trial-relative elapsed axis and returns relative window bounds. Desktop `FeatureVector` and `PredictionAdapter` expect a monotonic clock shared with `perf_counter()` and filter events. A trial-relative `window_end_sec` must not be passed as though it were an absolute monotonic observation time.
4. **There is no live window producer, event adapter, or desktop implementation of `InferenceBackend`.** The present public ML API accepts a pandas DataFrame of already enriched event rows, not `MouseIoEvent`.
5. **No model is production-approved.** The four local experimental model manifests say `approval_status=UNVERIFIED` and `provenance_status=UNVERIFIED`. `05_ML_MODELS/common/inference.py` rejects those statuses. Desktop `ModelManager` is infrastructure requiring externally trusted immutable deployment metadata and hashes; no production configuration or concrete classifier backend is present.
6. **The application does not wire these interfaces.** `DesktopFilterPipeline` constructs an empty `ScriptedContextProvider`; no `AsyncInferenceService`, feature producer, or `PredictionAdapter` is connected to startup/runtime.

The current interfaces are useful scaffolding, not working live ML integration. Existing fake-provider tests pass, but they do not verify native Windows input, coordinate parity, real artifact loading, real inference, or end-to-end context delivery.

## 2. Repository state and inspected scope

- Repository root: `~/Downloads/tremorshield (2)/tremorshield`.
- Branch: `integration/ml-adaptive-kalman`.
- Starting HEAD: `d2c5f4477b7789d9f6914deda8cac8ae397b405a`.
- Recent commits include `d2c5f44` (feature API validation hardening) and `703b1dd` (canonical API with offline parity).
- The starting working tree contained two untracked files: `AUDIT/ADAPTIVE_KALMAN_DESKTOP_TECHNICAL_AUDIT.md` and `ml_feature_extraction_review.patch`. Both were pre-existing and left untouched.
- The branch was two commits ahead of `origin/integration/ml-adaptive-kalman` at inspection. No fetch, commit, or push was performed.
- Relevant locations inspected: `05_ML_MODELS/common/`, `05_ML_MODELS/models/`, `05_ML_MODELS/scripts/`, `05_ML_MODELS/tests/`, `05_ML_MODELS/docs/`, `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/`, `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/context.py`, `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/pipeline.py`, and `07_DESKTOP_APPLICATION/src/tremorshield_desktop/` plus its ML integration tests/contracts.

Created by this audit: this report and `LIVE_ML_IMPLEMENTATION_CHECKLIST.md`. No source, dataset, model, or existing document was modified. The new documents are untracked; there was no commit or push.

## 3. Current architecture and evidence status

| Area | Status | Evidence and limits |
| --- | --- | --- |
| Four-class and feature schema | **VERIFIED** | `05_ML_MODELS/models/ml_schema.json`, `feature_columns.json`, and `common/schema.py::load_ml_schema()` enforce 46 ordered feature names, schema version `1.0.0`, four labels, nine task mappings, and fixed window settings. |
| Offline feature extraction | **VERIFIED for the tested offline contract** | `common/feature_extraction.py::extract_trial_feature_windows()` handles an enriched one-trial DataFrame and delegates feature calculations to `common/windowing.py`. Golden and data-contract tests compare the legacy DataFrame and optimized array implementations. This is not live-event parity. |
| Windows native event record and producer | **PARTIALLY VERIFIED** | `events.py::MouseIoEvent`, `win32.py::Win32MouseInputSource`, `queue.py::BoundedMouseEventQueue`, and `runtime.py::MouseIoRuntime` implement a source-to-filter path. Tests/code establish record and queue behavior, not the behavior of a live Windows device/topology. |
| Live event-to-feature adapter/window builder | **NOT IMPLEMENTED** | No code translates `MouseIoEvent` to enriched `observed_*`, `d*`, and velocity columns or keeps a feature window history. |
| Desktop inference interfaces | **PARTIALLY VERIFIED** | `ml_contract.py`, `model_manager.py`, `inference_service.py`, and `prediction_adapter.py` implement contracts/infrastructure; tests use fake downloader/backend objects. |
| Production model and backend | **BLOCKED** | Current local run artifacts are experimental and unverified. No configured trusted release, concrete model backend, or runtime wiring exists. |
| End-to-end integration | **NOT IMPLEMENTED** | `runtime_factory.py::DesktopFilterPipeline._create_filter()` uses `ScriptedContextProvider(())`; no live ML provider is installed. |
| Windows numerical parity and latency | **UNVERIFIED** | No live Windows raw-event golden parity test or real backend latency run was found. Fake-service tests do not establish these. |

## 4. Canonical ML feature extraction contract

### Exact features and schema

Feature schema version is **`1.0.0`**. The authoritative order in `05_ML_MODELS/models/feature_columns.json` is:

```text
window_duration_sec, n_events, n_move_events, n_press_events, n_release_events,
n_double_click_events, velocity_mean, velocity_std, velocity_median, velocity_p10,
velocity_p90, velocity_max, vx_mean, vx_std, vy_mean, vy_std, dx_mean, dx_std,
dy_mean, dy_std, acceleration_mean, acceleration_std, acceleration_median,
acceleration_p90, acceleration_max, direction_change_mean, direction_change_std,
direction_change_median, direction_change_p90, path_length, net_displacement,
path_straightness, pause_ratio, x_std, y_std, x_range, y_range, held_fraction,
held_at_start, held_at_end, n_button_changes, hold_duration_end,
time_since_press_end, time_since_release_end, path_while_held, held_move_ratio
```

The approved output classes are `Navigation`, `Clicking`, `Dragging`, `Idle`. The source-task mapping in `ml_schema.json` maps `fast`, `normal`, `slow` to Navigation; `click`, `double_click`, `precision`, `target_selection` to Clicking; `drag` to Dragging; and `idle` to Idle. This is the dataset/training label contract; the feature vector itself has no label and does not predict tremor condition.

### Public API input and behavior

`common/feature_extraction.py::extract_trial_feature_windows()` accepts one pandas DataFrame representing one trial, with:

- `timestamp` with declared `timestamp_unit="seconds"` or `"milliseconds"`, **or** `elapsed_sec` already in seconds (`timestamp_unit` must then be `"seconds"`).
- `event`, `observed_x`, `observed_y`, `dx_observed`, `dy_observed`, `vx_observed`, `vy_observed`, `velocity_observed`, `acceleration_observed`, and `direction_change_observed`.
- Optional `participant_id`, `session_id`, `trial_id`, `task`, `tremor_status`, and `tremor_applied`; any supplied optional boundary/condition field must be constant within the frame.

Required columns are checked for presence, but the public API does not comprehensively enforce numeric dtypes on every derived feature input: offline array preparation uses numeric coercion, so malformed/missing feature values can become NaN and then be omitted from finite-value summaries. Timestamp columns are stricter and reject nonnumeric/nonfinite times. Event strings are lowercased for counts; the button history recognizes generic `press` and `release`. The API stable-sorts batch rows, permits duplicate timestamps, and derives button state over the supplied full trial before window slicing.

Window settings are 500 ms width, 100 ms stride, at least 5 events and at least 200 ms observed event span. Ordinary windows use `[start, end)` selection; short trials with at least 5 events and a total span below 200 ms can yield one short whole-trial window. Batch processing does not split on a large time gap inside a trial. These are offline semantics, not yet an owner-approved streaming reset/gap policy.

The feature helper filters NaN and infinity out of numeric summary inputs; a summary with no finite inputs can be NaN. Zero-path straightness is NaN under the legacy formula. Public DataFrame input rejects missing required columns, while the prepared-array bridge deliberately preserves legacy behavior for absent optional series. `FeatureWindow` permits NaN and rejects infinity. Downstream inference accepts NaN only when the model manifest records imputation.

### Why raw desktop events cannot use this API directly

`MouseIoEvent` has `timestamp_s`, integer `x_px/y_px`, `sequence`, native `kind`, a `buttons` frozenset, `injected`, and `extra_info`. It does not contain the required enriched training fields. The ML public function accepts a DataFrame, not `MouseIoEvent`; no adapter derives normalized coordinates, displacement, velocity, acceleration, direction change, and generic button history. Therefore direct passing is **BLOCKED** and would be a schema/type mismatch even before unit differences.

## 5. Windows event producer findings

Evidence is in `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/events.py`, `win32.py`, `queue.py`, and `runtime.py`.

- `Win32MouseInputSource._event_from_native()` maps move and left/right/middle down/up to `move`, `left_down/up`, `right_down/up`, and `middle_down/up`. The code mapping does not emit a separate double-click event. Wheel and X-button messages are passed through/not mapped.
- `MouseIoEvent` records signed screen `x_px/y_px`, `perf_counter()` timestamp seconds, a monotonically assigned source sequence, a set of supported held buttons (`left`, `right`, `middle`), injected-event state, and extra info. The hook sets Per-Monitor-V2 thread DPI awareness. It does not attach active-window bounds, client/viewport origin, viewport size, browser zoom/device-pixel ratio, or a per-event display transform.
- Drag is not a separate event kind; a future adapter could infer it from movement while a button is held, but this is not equivalent by definition to the offline `drag` task without an approved rule.
- The offline button model is a single generic bit: every `press` sets held and every `release` clears it. The native source retains a set of buttons. Mapping multiple buttons or overlapping transitions into one bit is unresolved.
- `BoundedMouseEventQueue` has a default capacity of 512 and may replace adjacent `move` records with the latest movement. It tracks coalesced/rejected/overflow counters, but does not attach loss markers to each feature window. Under non-coalescible saturation, `put()` rejects an event; runtime invokes bypass/fail-open. The runtime queue is a processing queue, not a multi-subscriber ML event bus. No separate ML tap/fan-out is implemented.
- Sequence/timestamp regressions cause runtime order-error handling and bypass. The feature service does not receive an explicit discontinuity/reset event today. Runtime processing ignores injected feedback events. Feature history must therefore define which event stream it observes and how it resets on bypass, overflow, event loss, and source restart.

### Event mismatch table

| Concern | Offline training/extraction | Windows event producer | Result |
| --- | --- | --- | --- |
| Position | Browser `clientX/clientY`, divided by reported `window.innerWidth/innerHeight` in `02_DATA_CLEANING/scripts/final_clean.py`; corrected pipeline positions are viewport fractions. | Signed integer physical screen pixels in `MouseIoEvent`. | **BLOCKED:** different spaces; no approved transform. |
| Position origin/extent | Browser client origin and viewport dimensions are represented by collector data. | Desktop screen origin; may be negative on displays left/above primary. Virtual bounds are queried for cursor output, not supplied as a training transform to ML. | **BLOCKED:** viewport/window origin and extent absent. |
| DPI/display | Training reflects browser viewport/client coordinates and its recorded dimensions. | Hook requests Per-Monitor-V2 awareness; output uses virtual desktop metrics. | **PARTIALLY VERIFIED:** DPI mode exists; parity under actual device/remote-display topology is untested. |
| Time | Trial-relative seconds generated by offline preparation; duplicate times permitted, batch input sorted. | Monotonic `perf_counter()` seconds and increasing sequence; runtime rejects non-increasing input order. | **PARTIALLY VERIFIED:** units are seconds but window times become relative in the ML API; inference requires monotonic time domain. |
| Event vocabulary | Generic lowercased `move`, `press`, `release`, and `double_click`; event/task context from browser collection. | Native move and button-specific transitions. No separate double-click event in the hook map. | **BLOCKED:** mapping and double-click policy required. |
| Drag | Labeled collection task, represented through task event behavior and held/movement features. | No drag kind; button transitions plus movement only. | **BLOCKED:** task semantics and mapping need agreement. |
| Button state | One generic binary held state rebuilt from press/release. | Set of left/right/middle buttons, updated at transitions. | **BLOCKED:** aggregation/overlap/release rules differ. |
| Sampling | Browser task event sequence; enriched event rows are inputs to offline windows. | Hook events; adjacent movement may be coalesced, moves rejected at overflow; injected events are ignored by runtime. | **BLOCKED:** feature values/counts change and loss boundaries are not delivered to ML. |
| Idle | Idle class is present in training windows, including reconstructed idle event rows in the offline dataset. | Hook emits only observed supported mouse events; no timer heartbeat for periods with no movement. | **BLOCKED:** idle-window emission cadence and whether synthetic no-motion samples are allowed must be decided. |

## 6. Coordinate compatibility audit

**Status: BLOCKED.** Training-side coordinate evidence comes from `01_DATA_COLLECTION/frontend/app.js` (`clientX/clientY`, `window.innerWidth/innerHeight`) and `02_DATA_CLEANING/scripts/final_clean.py` normalization, followed by observed-feature derivation in `03_SYNTHETIC_TREMOR_GENERATION/src/features.py`. The corrected pipeline uses normalized viewport fractions.

The desktop hook's `MSLLHOOKSTRUCT.pt` is consumed as signed screen coordinates under per-monitor DPI awareness (`windows_io/win32.py`). `coordinates.py::VirtualDesktop` and `Win32CursorOutput._virtual_desktop()` use virtual-screen left/top/width/height for translating output coordinates to `SendInput` absolute values. This output conversion is not a training-coordinate conversion and does not expose browser/app viewport metadata to the ML side. A virtual-desktop rectangle may include unused gaps and does not describe a target client area.

No code or configuration establishes how to map an arbitrary pointer point into the training browser viewport's fraction space. Needed inputs/decisions include the target application/window identity, client viewport origin and dimensions in the same physical-pixel basis as the hook, window/client border handling, DPI and display topology behavior, browser zoom/device-pixel ratio if a browser remains the target, negative-origin/multi-monitor policy, and whether training and live activity are intended to represent the same application/task context. **Do not normalize by virtual desktop width/height as a substitute.**

## 7. Live event-to-feature stages

| Stage | Status | Existing evidence | Missing work / owner dependency |
| --- | --- | --- | --- |
| 1. Receive events | **PARTIALLY VERIFIED** | `Win32MouseInputSource`, `MouseIoEvent`, and `MouseIoRuntime` capture and process native events. | ML has no independent subscriber. Desktop owner must define safe stream tap/fan-out outside hook/filter critical paths. |
| 2. Normalize event representation | **NOT IMPLEMENTED** | ML accepts enriched DataFrame columns; native event vocabulary is defined. | ML adapter must map event kinds/buttons only after joint semantic approval; preserve sequence and injected/loss metadata. |
| 3. Resolve timestamps | **PARTIALLY VERIFIED** | Both source and inference service use seconds; the source uses `perf_counter()`. | Preserve absolute monotonic window end separately from trial-relative feature axis; agree tie, gap, reset, source restart and sequence scope. |
| 4. Resolve coordinates | **BLOCKED** | Training fractions and native physical pixels are established. | Need target-window/viewport metadata and approved transform; no formula should be guessed. |
| 5. Preserve button/drag semantics | **BLOCKED** | Native state set and offline generic held bit are both defined in code. | Agree button subset, overlapping holds, missing release recovery and drag semantics. |
| 6. Maintain rolling history | **NOT IMPLEMENTED** | Offline code processes a complete trial. | Add bounded state/history outside hook and filter worker; reset on loss/discontinuity/context changes. |
| 7. Construct windows | **NOT IMPLEMENTED for streaming** | `windowing.py::_iter_trial_window_bounds()` implements offline batch windows. | Streaming start/end cadence, first/partial/trailing window policy, idle ticks, gaps and overlap retention need a contract. |
| 8. Calculate features | **PARTIALLY IMPLEMENTED** | Canonical offline 46-feature formulas/API exist in `feature_extraction.py`/`windowing.py`. | API currently requires already enriched trial DataFrame; avoid duplicating formulas in an adapter. |
| 9. Validate feature vector | **PARTIALLY IMPLEMENTED** | `FeatureWindow`, `FeatureVector`, and inference schema checks validate shape/order/value types. | Define explicit incomplete/invalid/lost-window result handoff and source-window sequence. |
| 10. Submit to inference | **PARTIALLY IMPLEMENTED** | `AsyncInferenceService.submit(FeatureVector)` is nonblocking and bounded. | No production construction/wiring or backend; input window sequence is absent from `FeatureVector`. |
| 11. Handle invalid/stale result | **PARTIALLY IMPLEMENTED** | `PredictionAdapter` checks labels, versions, sequence/time order and expiry; filter policy has missing-context fallback. | No connection from adapter to current factory; agree expiry and invalidation; test real end-to-end timing. |

## 8. ML inference and artifact readiness

### Offline inference

`05_ML_MODELS/common/inference.py::predict_record/predict_batch/predict_frame()` can predict offline records/tables. `load_approved_model()` validates the local `run_manifest.json`, approved labels/schema/order, artifact hashes, required provenance fields, package versions, and explicit `approval_status="APPROVED"` / `provenance_status="VERIFIED"` before joblib loading. Optional probability output is labeled uncalibrated. `scripts/predict_record.py` and `scripts/predict_from_windows.py` are file/CLI tools, not a live backend.

All four manifests under `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/models/*/run_manifest.json` record both approval and provenance as `UNVERIFIED`. These models are experimental and the shared ML inference gate rejects them. Historical model artifacts without a valid accompanying run manifest are also rejected. No artifact is approved for production use by the evidence inspected.

### Desktop inference boundary

`07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/ml_contract.py` declares `FeatureVector`, `ModelDeploymentConfig`, `InferencePrediction`, and an `InferenceBackend` **Protocol**. `model_manager.py` retrieves immutable revision files and checks configured hashes, then `inference_service.py::AsyncInferenceService` loads/invokes the injected backend on a worker. Its pending queue holds at most one feature vector and replaces an older not-yet-started item; a prediction currently in progress cannot be forcibly terminated. `PredictionAdapter` maps an accepted versioned label to `InteractionContext`.

There is no concrete `InferenceBackend`, no production `ModelDeploymentConfig`, no application startup construction of `ModelManager`/`AsyncInferenceService`, and no event-to-feature producer submitting `FeatureVector`. The desktop hash manager requires trusted digests from outside the model repository; it does not itself authenticate a publisher signature. A future release must supply an independent trust root as required by the existing contract.

The desktop `FeatureVector` holds schema version, `window_end_s`, and 46 values, but not `window_start_s`, event/window sequence, API version, coordinate unit, or incomplete status. `InferencePrediction` holds its own prediction sequence and `observed_at_s`; mapping that sequence to a source-window sequence and choosing an expiry policy remain interface decisions. The output is currently hard-label oriented; no production confidence/probability threshold is defined.

### Runtime context interface

Confirmed interface: Phase 06 `ContextAwareAdaptiveFilter` receives a `ContextProvider` with `latest(now_s)` and `reset()`. `PredictionAdapter` implements that shape and produces Phase 06 `InteractionContext`; context policy has a missing/expired fallback. The desktop runtime factory currently creates `ContextAwareAdaptiveFilter(ScriptedContextProvider(()), ParameterPolicy())`, so the actual provider is empty. There is no code passing ML predictions into this provider. The documented safe direction is asynchronous feature submission and validated prediction publication, never inference in the Windows hook callback or filter worker.

## 9. Existing tests and evidence limits

Audit-time command: `venv\Scripts\python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION\tests -p test_ml_integration.py -q` — **24 tests passed**. They use fake downloaders/backends and exercise manager integrity checks, asynchronous service, bounded queue, prediction validation, and no-model operation. They do not exercise a production classifier, Windows hooks, live event transformation, cursor output, or feature parity.

The ML feature API and offline parity tests exist in `05_ML_MODELS/tests/test_feature_extraction.py`; their golden fixtures are legacy-reference regression evidence, not raw Windows-event parity evidence. No real Windows event-to-feature comparison or production latency measurement was found.

## 10. Golden event-to-feature parity plan (not executed)

Use non-sensitive fixed `MouseIoEvent` sequences plus the approved adapter semantics. For each accepted sequence, run both paths: adapter/window builder → canonical 46 features, and an equivalent offline-enriched trial through `extract_trial_feature_windows()`. Compare feature names/schema exactly; compare integer counts and window acceptance/boundaries exactly; compare finite floating features to a tolerance approved by ML and desktop owners; compare NaN locations exactly. No numeric tolerance is approved yet, so no passing numerical parity claim is possible.

| Scenario | Input and expected check | Requirement / owner decision |
| --- | --- | --- |
| Stationary/idle | Repeated stationary samples or no-motion interval; verify whether a window exists and its counts/zero-path NaNs. | Decide whether timer heartbeats are valid training-equivalent events; do not synthesize silently. |
| Straight line | Ordered move samples at constant intervals; compare displacement, speed, path, net displacement and straightness. | Coordinate transform and tolerance required. |
| Curved / irregular movement | Deterministic turns and variable speeds; compare direction and acceleration summaries. | Preserve source sampling/coalescing semantics. |
| Clicking | Down/up sequence and repeated clicks; compare press/release counts and held features. | Button-to-generic mapping required. |
| Double click | Two native click cycles at chosen interval/distance. | Decide whether/how to derive the browser task-specific `double_click` event. |
| Dragging | Button down, moves while held, button up. | Define drag label/use and held state behavior. |
| Multiple buttons | Overlapping left/right/middle down/up. | Define generic bit mapping and cross-button release behavior. |
| Hold across window boundary | Press before boundary, release after it. | Require causal history across overlapping windows; define reset boundaries. |
| Irregular/duplicate timestamps | Variable, equal, late, and out-of-order times. | Exact batch behavior is known; streaming rejection/repair policy needs approval. |
| Negative/multi-monitor coordinates | Point on display left/above primary and across gaps. | Coordinate target mapping is BLOCKED; expected training-space values cannot be stated. |
| Incomplete window | Fewer than 5 events or <200 ms span, including the offline short-trial exception. | Agree first/partial/trailing window emission in streaming. |
| Missing event / queue overflow | Drop or sequence gap during a trial. | Must invalidate/reset affected history; desktop must expose gap/bypass state. |
| Coalesced moves | Compare full event path with adjacent moves coalesced. | Expect changed counts/kinematics; never claim equality. Decide whether to invalidate or train against coalesced stream. |
| Zero-distance movement | Repeated identical positions. | Compare exact NaN/zero legacy semantics. |

The test fixture should record source sequence, monotonic timestamp, signed physical coordinates, button state/transitions, injected flag, display/window metadata once approved, expected normalized event stream, exact accepted window boundaries, expected 46 values, expected NaN mask, and the agreed tolerance policy. It must not contain participant personal data.

## 11. Dependency-ordered implementation roadmap

### Phase A — Interface decisions (first; currently BLOCKED)

- **Files/records:** update the ML/desktop integration contract and feature handoff only after joint decisions; produce a versioned event contract and synthetic fixture specification.
- **Reuse:** `MouseIoEvent`, `FeatureWindow`, `FeatureVector`, `InferencePrediction`, `InteractionContext`.
- **Tests:** contract tests for coordinate metadata, button mapping, double-click/drag semantics, time/sequence domains, idle behavior, coalescing/loss and reset semantics.
- **Dependencies:** ML owner and desktop owner jointly; select whether source is raw hook events or another stable stream.
- **Acceptance:** every mismatch table decision is explicit; coordinate transform is backed by target-window metadata and representative examples; no unresolved assumption is encoded in code.
- **Blocker:** coordinate/task scope, timing, and event semantics are not decided.

### Phase B — ML-owned live event adapter

- **Expected module:** `05_ML_MODELS/common/live_event_adapter.py` (name provisional; no file exists now).
- **Reuse:** schema/enrichment functions from `03_SYNTHETIC_TREMOR_GENERATION/src/features.py` only after extracting/reusing an approved pure function; canonical feature API. Avoid a second formula implementation.
- **Tests:** mapping for every event kind, button transitions, coordinates, injected events, duplicates, sequence gaps and malformed records.
- **Dependencies:** Phase A; desktop event feed must expose required metadata and loss state outside its hook callback.
- **Acceptance:** deterministic normalized enriched records identical to approved offline equivalents; rejects unsupported/incomplete records explicitly.

### Phase C — bounded live window builder

- **Expected module:** ML-owned bounded streaming buffer/window builder, location and ownership finalized with desktop team.
- **Reuse:** window settings and semantics from `ml_schema.json` / `windowing.py`; don't reuse batch sorting as a silent live ordering policy.
- **Tests:** 500/100 ms cadence, overlap, minimum events/span, short trial, idle cadence, gap/reset, bounded memory, sequence mapping, overflow invalidation.
- **Dependencies:** Phase A/B and a safe producer tap/fan-out from desktop owner.
- **Acceptance:** no window crosses a trial/session/reset/loss boundary; only complete windows are submitted; source window timestamp remains monotonic and separate from relative feature time.

### Phase D — canonical feature extraction

- **Expected changes:** if needed, a pure shared enrichment entry point that preserves schema v1.0.0 and formulas; do not alter `06/07` source.
- **Reuse:** `feature_extraction.py`, `windowing.py` array extractor, `FEATURE_COLUMNS_V1` only after asserting its exact parity with `feature_columns.json`.
- **Tests:** all golden raw-event scenarios, 46 names/order and NaN mask, exact event/window behavior, cross-platform import.
- **Dependencies:** phases A-C and representative fixture data.
- **Acceptance:** approved tolerance met across every feature; no duplication of formulas; Windows consumer imports tested. No current live parity exists.

### Phase E — approved model integration

- **Expected module:** concrete adapter implementing desktop `InferenceBackend`, plus release configuration outside model payload.
- **Reuse:** `common/inference.py` validation/preprocessing only if the packaging/runtime can use it safely; desktop `ModelManager` and `AsyncInferenceService`.
- **Tests:** real approved artifact load/predict/close, class-string order, preprocessing, NaN handling, dependency pins, artifact hashes/signature/trust, no unsafe untrusted deserialization.
- **Dependencies:** verified training provenance, independent artifact trust root, explicit approval, model/runtime compatibility.
- **Acceptance:** model manifests meet gate; model artifact and preprocessing identities verified; no current model qualifies.

### Phase F — runtime adapter and wiring

- **Expected change:** desktop-owned construction/wiring of service and `PredictionAdapter` into the existing context provider. This is outside the ML-only implementation boundary and must be coordinated with the desktop owner.
- **Reuse:** `AsyncInferenceService`, `PredictionAdapter`, `ContextAwareAdaptiveFilter`'s `ContextProvider` interface, `InteractionContext`.
- **Tests:** asynchronous submit/publish, thread safety, stale/future/out-of-order sequence results, no prediction fallback, worker shutdown, slow/failing inference without blocking hook/filter processing.
- **Dependencies:** desktop consent to a safe stream subscription/injection point, phases C-E.
- **Acceptance:** no synchronous model work on mouse hook or filter worker; no cursor/filter algorithm modification; existing fallback remains effective.

### Phase G — end-to-end verification

- **Files:** cross-component tests and Windows validation report; no Phase 06/07 algorithm changes expected.
- **Tests:** parity fixture suite, real backend, stale/loss/reset/fallback, target Windows runtime load and p50/p95/p99 latency/memory, queue overload and shutdown behavior. Cursor-output tests are a separate desktop safety gate.
- **Dependencies:** all previous phases and a supported Windows test environment/device.
- **Acceptance:** evidence covers every release gate; no inference confidence threshold or TTL is invented; production approval remains an owner decision.

## 12. Outstanding owner decisions

1. What application/window's interactions should the model classify: the browser training task, the TremorShield UI, or the whole desktop?
2. What approved mapping transforms signed physical screen pixels to the training viewport fractions, including target-window origin, client dimensions, DPI, display scaling, multi-monitor negative origins and window movement?
3. Does the ML feature producer observe raw hook events before coalescing, the existing queue output, or another stream? How will event loss/coalescing be reported to ML?
4. How are left/right/middle transitions converted to the offline single held bit? How are overlapping buttons, lost releases and injected events handled?
5. Is a desktop double-click synthesized? If yes, what time/distance thresholds and task context are authoritative? The browser collector's current double-click heuristic is task-specific and cannot be assumed global.
6. How is drag identified and how does it map to the `Dragging` class?
7. How is Idle emitted without mouse input? Are timer heartbeats or no-op rows permitted, at what cadence, and how do they match training?
8. What are the streaming rules for sequence scope, duplicate/equal timestamps, gaps, long pauses, partial/trailing windows, and buffer resets?
9. How is trial-relative feature time related to absolute monotonic `window_end_s` used by the desktop service and Phase 06 context provider? Which event/window sequence is carried through a replaced pending inference item?
10. What expiry policy (`valid_until_s`) is supported by measured cadence and latency? No TTL or confidence threshold is established.
11. Which model, exact artifact, preprocessing, Python/runtime dependencies, pinned release and independently authenticated hashes will be approved? Current experimental artifacts remain unverified.

## 13. Critical blockers and recommendation

The live feature producer must not start until coordinate mapping, event/button/drag/double-click semantics, idle/no-event treatment, sampling-loss invalidation, and time/sequence domain are agreed. Model inference cannot be enabled until a concrete backend, approved artifact, preprocessing contract, and independent artifact trust root exist. Desktop runtime wiring requires the desktop owner and must preserve asynchronous isolation and current fallback behavior.

**Recommended next task:** hold a bounded ML/desktop interface decision review (Phase A) and write an approved, versioned live event/time/coordinate/window contract plus non-sensitive raw-event golden fixture specification. Resolve all eleven owner decisions above that affect the first adapter, particularly coordinate mapping and source stream/coalescing. Only after that contract is signed off should the ML-owned event adapter be implemented. Do not build an adapter that guesses pixel scaling or fabricates idle rows.

## 14. Protection and completion audit

- Adaptive Kalman source changed: **No**.
- Desktop source changed: **No**.
- Real-time processing changed: **No**.
- Dataset files changed: **No**.
- Model artifacts changed: **No**.
- Model training/retraining performed: **No**.
- Existing model approval/provenance changed: **No**.
- Commit/push performed: **No**.
- Tests run: `venv\Scripts\python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION\tests -p test_ml_integration.py -q` — **24 passed**.
- Final repository state: HEAD remains `d2c5f4477b7789d9f6914deda8cac8ae397b405a`; the two audit files created here are untracked along with the two pre-existing untracked files. No tracked source was changed.

## 15. Supporting file references

- Feature API/schema/window rules: `05_ML_MODELS/common/feature_extraction.py`, `05_ML_MODELS/common/windowing.py`, `05_ML_MODELS/common/schema.py`, `05_ML_MODELS/models/ml_schema.json`, `05_ML_MODELS/models/feature_columns.json`.
- Feature definitions and source coordinate lineage: `05_ML_MODELS/docs/FEATURE_EXTRACTION_ARCHITECTURE.md`, `05_ML_MODELS/docs/DESKTOP_FEATURE_EXTRACTION_HANDOFF.md`, `01_DATA_COLLECTION/frontend/app.js`, `02_DATA_CLEANING/scripts/final_clean.py`, `03_SYNTHETIC_TREMOR_GENERATION/src/features.py`.
- Native event and queue: `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/events.py`, `win32.py`, `queue.py`, `runtime.py`, `coordinates.py`.
- Context boundary: `06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/context.py`, `pipeline.py`.
- Desktop ML contract and composition: `07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/ml_contract.py`, `model_manager.py`, `inference_service.py`, `prediction_adapter.py`, `runtime_factory.py`, `07_DESKTOP_APPLICATION/ML_INTEGRATION_CONTRACT.md`, `07_DESKTOP_APPLICATION/tests/test_ml_integration.py`.
- Offline model gate and prediction tools: `05_ML_MODELS/common/inference.py`, `05_ML_MODELS/scripts/predict_record.py`, `05_ML_MODELS/scripts/predict_from_windows.py`, and current experimental manifests under `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/models/`.
