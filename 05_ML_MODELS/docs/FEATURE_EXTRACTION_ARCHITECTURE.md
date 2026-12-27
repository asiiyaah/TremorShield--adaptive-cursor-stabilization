# TREMORSHIELD ML Feature Extraction Architecture

Status: canonical offline API implemented; desktop raw-event adaptation **BLOCKED** pending coordinate and event decisions.
API version: `1.0.0`
Feature schema version: `1.0.0`
Canonical source: `05_ML_MODELS/common/feature_extraction.py`, `05_ML_MODELS/common/windowing.py`, `05_ML_MODELS/models/ml_schema.json`, and `05_ML_MODELS/models/feature_columns.json`.

## Scope and evidence

`feature_extraction.py` is an ML-owned API facade over the already-existing offline implementation. It does not define a new schema or independently recalculate the feature formulas. The existing dataset window generator calls `extract_prepared_feature_window()`; that function delegates to `windowing._extract_window_features_from_arrays()`. This preserves the production optimized formulas at the API boundary. `extract_trial_feature_windows()` supplies a public one-trial entry point that uses the same existing sorting, button-state, boundary, and array calculations.

The reference files exist in this checkout:

- Schema: `05_ML_MODELS/models/ml_schema.json`.
- Ordered names: `05_ML_MODELS/models/feature_columns.json`.
- Offline implementation: `05_ML_MODELS/common/windowing.py`.
- Canonical corrected data generation: `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/`.
- Local experimental training run: `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/`.

`load_ml_schema()` verifies the feature-list SHA-256 declared by `ml_schema.json`, exact four-class labels/mapping, and window configuration. Focused tests confirm the 46 implementation output names, `feature_columns.json`, and `training_metadata.json` use the same order. This is code/schema agreement; it does not authenticate upstream dataset lineage or model provenance.

### Input validation added in API 1.0.0

- `timestamp_unit` applies to `timestamp`. When `time_column="elapsed_sec"`, values are already seconds and the API requires `timestamp_unit="seconds"`; the contradictory milliseconds declaration raises `FeatureInputError`. Timestamp seconds, timestamp milliseconds, and equivalent elapsed-second inputs have regression tests for matching boundaries and feature vectors. The underlying offline dataset-generation path and its timestamp behavior are unchanged.
- The prepared-array entry point requires `elapsed_sec`, checks every supplied per-event array is one-dimensional and the supplied arrays have equal lengths, checks the requested slice bounds before extraction, and requires finite elapsed values throughout that slice. Other derived arrays remain optional at this low-level compatibility boundary because the existing offline implementation treats absent series as empty and produces its established NaN/zero summaries. NaN feature outputs remain valid; no padding or imputation is introduced.
- `FeatureWindow` now rejects nonfinite boundaries/duration, negative duration, reversed bounds, booleans/non-integers/negative event counts, blank coordinate units, and infinite or nonnumeric feature values. NaN feature values remain permitted. Canonical API/schema versions and feature order are still checked exactly.
- The public DataFrame entry point reports empty input as `incomplete`, rejects missing required event/kinematic columns and mixed optional participant/session/trial/task/condition identifiers, and wraps malformed timestamp input in a clear `FeatureInputError`. Batch sorting and equal-timestamp handling remain legacy-compatible.
- Tests exercise the legacy DataFrame reference, optimized array implementation, and public API against static golden values. The fixtures remain regression evidence derived from the legacy reference, not independent scientific validation.

### Upstream event enrichment used by the corrected generation

The enriched input to windowing is constructed before feature-window extraction:

1. `01_DATA_COLLECTION/frontend/app.js` records `clientX/clientY` and `window.innerWidth/innerHeight`; `01_DATA_COLLECTION/backend/main.py` validates the position against the reported width/height.
2. `02_DATA_CLEANING/scripts/final_clean.py` calculates `x_normalized = x / screen_width` and `y_normalized = y / screen_height`, then recalculates clean displacement/kinematics in that normalized coordinate space.
3. `03_SYNTHETIC_TREMOR_GENERATION/src/injection.py` starts `observed_x/y` from those normalized coordinates and adds generated tremor displacement in normalized units for selected events. It uses screen dimensions to convert pixel-amplitude tremor to normalized displacement.
4. `03_SYNTHETIC_TREMOR_GENERATION/src/features.py::recalculate_features()` derives the observed columns from `observed_x/y` and `dt`: dt is floored to `EPS_DT=1e-4` when needed; `dx/dy` are current minus previous observed position; velocity components are displacement divided by safe dt; speed is Euclidean magnitude; acceleration is the signed speed difference divided by safe dt; direction change is the absolute wrapped heading difference in radians. The first event's displacement, velocity, acceleration, and direction change are set to NaN. Tremor injection sorts each trial by `elapsed_sec` before this derivation. Equal adjacent timestamps produce a zero dt and are divided using the 1e-4-second floor; the feature-window batch sorter itself also permits equal times and preserves their sorted source order.
5. `05_ML_MODELS/common/windowing.py` stable-sorts each trial and condition, rebuilds generic button-state columns over the whole trial, selects windows, then summarizes the observed series.

Therefore, for the current corrected offline generation, observed positions are dimensionless normalized viewport fractions; displacement uses fraction units, velocity fraction/s, and acceleration fraction/s². The API's `coordinate_unit` must still be supplied by its caller and defaults to the explicit string `unresolved`, because other/offline-compatible frames could carry another coordinate space. The Windows stream's physical screen pixels do not directly match these fractions. A conversion would need the correct target viewport/window bounds and display/DPI interpretation; the existing browser collector's reported viewport dimensions are evidence about the training data, not a conversion specification for arbitrary desktop events. No such adapter is implemented.

The API returns feature vectors only. It does not infer or return an interaction label, predict `tremor_status`, or include metadata in the vector. The approved classes remain Navigation, Clicking, Dragging, and Idle. `tremor_status` remains condition metadata and is rejected as mixed within one supplied trial; it is not a feature or target.

## Public contract

### Public functions and output

```python
from feature_extraction import extract_trial_feature_windows

result = extract_trial_feature_windows(
    trial_dataframe,
    timestamp_unit="seconds",       # or "milliseconds"
    time_column="timestamp",        # or already trial-relative "elapsed_sec"
    coordinate_unit="unresolved",  # always state the unit or explicitly unresolved
)
if result.status == "complete":
    for window in result.windows:
        ordered_values = window.values
        named_values = window.as_mapping()
```

The import example assumes the caller has added `05_ML_MODELS/common/` to its Python import path. That import has **not** been integration-tested inside the desktop application; this document does not claim that the desktop currently imports or uses the module.

`extract_trial_feature_windows()` accepts a pandas DataFrame containing one trial and these columns:

- Time column: `timestamp` with an explicit seconds/milliseconds unit, or `elapsed_sec` already in seconds.
- `event` using the offline event vocabulary (`move`, `press`, `release`, `double_click`, and other event strings as present in the source).
- Offline-derived columns: `observed_x`, `observed_y`, `dx_observed`, `dy_observed`, `vx_observed`, `vy_observed`, `velocity_observed`, `acceleration_observed`, and `direction_change_observed`.
- Optional identity and condition fields, if present, must each be constant across the input: `participant_id`, `session_id`, `trial_id`, `task`, `tremor_status`, and `tremor_applied`.

The source coordinates and kinematics are not recalculated by this API. They must already follow the same enrichment rules as the offline training input. Button history is rebuilt from `event` with the legacy generic-button behavior.

`FeatureWindow` provides `api_version`, `feature_schema_version`, `feature_names`, `values`, `coordinate_unit`, start/end boundary seconds, observed event-span seconds, and event count. `as_mapping()` returns only the ordered feature-name/value mapping. Feature names/order are checked against the canonical schema. Count columns remain integers; other features are floating-point. NaN is retained where the offline extractor returns it; infinity is rejected instead of silently imputed.

`FeatureExtractionResult.status` is `complete` when at least one accepted window is returned. It is `incomplete` with an empty `windows` tuple and a reason for an empty trial or when no window meets offline acceptance rules. Malformed inputs raise `FeatureInputError` or the timestamp `ValueError` raised by the legacy time preparation. Missing required columns are errors; missing numeric values inside present columns follow the source extractor's established behavior.

### Canonical window behavior

Values are taken from `ml_schema.json`: 0.500 seconds, 0.100 seconds stride, at least 5 events, and at least 0.200 seconds between the first and last observed event in a regular window. Regular windows select events using `[start, end)` semantics. A regular window's reported `window_duration_sec` is the observed first-to-last event span, not always the configured 0.500-second width.

If the whole trial span is shorter than 0.200 seconds, the existing implementation emits one whole-trial window when there are at least 5 events; it can therefore be shorter than 0.500 seconds and 0.200 seconds. A trial with fewer than 5 events is rejected. Windows are generated within a participant/session/trial grouping; when condition metadata exists, the generator adds condition to the grouping and rejects mixed condition values.

Before feature slicing, the existing path stable-sorts rows by timestamp and derives `elapsed_sec`. Equal timestamps are accepted and retain source row order; nonmonotonic input timestamps are sorted, not rejected. Nonfinite timestamp values are rejected. When `elapsed_sec` is selected, it is interpreted as seconds and must be numeric and finite; the legacy path does not require it to be nonnegative. The API preserves those behaviors rather than adding a new timestamp policy.

No special large-gap segmentation exists in the offline windower: samples remain in their trial/condition group. Windows with sparse samples can still be accepted if event count and observed span pass. A future live adapter must not silently impose a different gap policy and claim parity; the desktop owner and ML owner must decide how lost/out-of-order events and long gaps invalidate live windows.

### NaN, infinity, zeros, and button history

The feature numeric helper coerces each requested input column to numeric and discards NaN and infinities before means, population standard deviations (`ddof=0`), medians, percentiles, minima, and maxima. An aggregate with no finite input returns NaN. A window duration uses finite elapsed values; event counts count rows regardless of whether a feature value is missing. Missing required columns are distinct from missing values: the public API rejects absent required kinematic columns rather than filling them with zeros.

The old path independently drops nonfinite `dx_observed` and `dy_observed` before pairing the compressed vectors for path/displacement. That can pair values from different original rows if only one axis is missing on a row. This behavior is retained for parity and is a known edge-case limitation; do not silently “correct” it without a new schema/data-version decision. Held path uses coordinate differences and `np.nansum`, with its existing held-state destination-row convention.

Button state is binary and reconstructed across the entire trial before window slicing. A generic `press` sets it to 1 and refreshes last-press time; a generic `release` sets it to 0 and refreshes last-release time. Repeated presses do not create multiple held buttons; any release clears the one state. Missing releases leave it held. The state begins released at each trial. “Time since” and hold duration are capped at 5 seconds. Thus a press before a window can affect held-at-start and end timing features. If the source event column is absent the low-level legacy helper would synthesize released defaults, but the public API requires `event` and therefore returns an input error instead of inventing a state.

No coordinate normalization is performed by the feature extractor. Negative coordinates are valid. A coordinate scale change scales displacement, speed, velocity, acceleration, path and coordinate spread; ratio/direction features may be scale-invariant. The source coordinate unit remains unresolved for desktop use.

## Exact 46 feature definitions

Calculation sequence is the ordering below. All summary features aggregate the finite values of their named per-event input series unless the formula below says otherwise. `std` is population standard deviation. `p10`, `p90` use NumPy's percentile calculation. `NaN` behavior follows the preceding section.

| # | Feature | Exact offline definition | Input column(s) | Unit / zero behavior / history |
|---:|---|---|---|---|
| 1 | `window_duration_sec` | `max(finite elapsed_sec) - min(finite elapsed_sec)` | `elapsed_sec` | Seconds; one finite timestamp gives 0; no finite time gives NaN. |
| 2 | `n_events` | Number of rows selected into the window | Row count | Events; zero only for a direct empty low-level call (public accepted windows are nonempty). |
| 3 | `n_move_events` | Count of lowercased `event == "move"` | `event` | Events; no `event` in legacy low-level call gives 0; public API requires it. |
| 4 | `n_press_events` | Count of lowercased `event == "press"` | `event` | Events; generic press vocabulary only. |
| 5 | `n_release_events` | Count of lowercased `event == "release"` | `event` | Events; generic release vocabulary only. |
| 6 | `n_double_click_events` | Count of lowercased `event == "double_click"` | `event` | Events; native Windows hook has no equivalent synthesized event today. |
| 7 | `velocity_mean` | Arithmetic mean of finite per-event speed | `velocity_observed` | Current canonical generation: normalized fractions/s; empty finite input → NaN. |
| 8 | `velocity_std` | Population standard deviation of speed | `velocity_observed` | Normalized fractions/s; constant zero series → 0. |
| 9 | `velocity_median` | Median of speed | `velocity_observed` | Normalized fractions/s; empty finite input → NaN. |
| 10 | `velocity_p10` | 10th percentile of speed | `velocity_observed` | Normalized fractions/s; empty finite input → NaN. |
| 11 | `velocity_p90` | 90th percentile of speed | `velocity_observed` | Normalized fractions/s; empty finite input → NaN. |
| 12 | `velocity_max` | Maximum of speed | `velocity_observed` | Normalized fractions/s; empty finite input → NaN; stationary zeros → 0. |
| 13 | `vx_mean` | Mean x velocity | `vx_observed` | Normalized fractions/s; empty finite input → NaN. |
| 14 | `vx_std` | Population standard deviation of x velocity | `vx_observed` | Normalized fractions/s; constant zero → 0. |
| 15 | `vy_mean` | Mean y velocity | `vy_observed` | Normalized fractions/s; empty finite input → NaN. |
| 16 | `vy_std` | Population standard deviation of y velocity | `vy_observed` | Normalized fractions/s; constant zero → 0. |
| 17 | `dx_mean` | Mean x displacement increment | `dx_observed` | Normalized fraction; empty finite input → NaN. |
| 18 | `dx_std` | Population standard deviation of x increments | `dx_observed` | Normalized fraction; constant zero → 0. |
| 19 | `dy_mean` | Mean y displacement increment | `dy_observed` | Normalized fraction; empty finite input → NaN. |
| 20 | `dy_std` | Population standard deviation of y increments | `dy_observed` | Normalized fraction; constant zero → 0. |
| 21 | `acceleration_mean` | Mean of per-event acceleration | `acceleration_observed` | Normalized fractions/s²; empty finite input → NaN. |
| 22 | `acceleration_std` | Population standard deviation of acceleration | `acceleration_observed` | Normalized fractions/s²; constant zero → 0. |
| 23 | `acceleration_median` | Median acceleration | `acceleration_observed` | Normalized fractions/s²; empty finite input → NaN. |
| 24 | `acceleration_p90` | 90th percentile acceleration | `acceleration_observed` | Normalized fractions/s²; empty finite input → NaN. |
| 25 | `acceleration_max` | Maximum acceleration (not maximum absolute magnitude) | `acceleration_observed` | Normalized fractions/s²; empty finite input → NaN. |
| 26 | `direction_change_mean` | Mean absolute wrapped change between consecutive observed velocity headings | `direction_change_observed` | Radians; empty finite input → NaN. |
| 27 | `direction_change_std` | Population standard deviation of direction change | `direction_change_observed` | Radians; constant zero → 0. |
| 28 | `direction_change_median` | Median direction change | `direction_change_observed` | Radians; empty finite input → NaN. |
| 29 | `direction_change_p90` | 90th percentile direction change | `direction_change_observed` | Radians; empty finite input → NaN. |
| 30 | `path_length` | Sum of `sqrt(dx[i]² + dy[i]²)` over paired entries in the independently finite-filtered dx/dy arrays | `dx_observed`, `dy_observed` | Normalized fractions; no pairs → NaN; all zero pairs → 0. |
| 31 | `net_displacement` | `sqrt(sum(dx)² + sum(dy)²)` using those finite-filtered arrays | `dx_observed`, `dy_observed` | Normalized fractions; no pairs → NaN; zero net movement → 0. |
| 32 | `path_straightness` | `net_displacement / path_length` only when both finite and path length > 0 | Features 30–31 | Dimensionless; zero path → NaN. |
| 33 | `pause_ratio` | Fraction of finite speeds `<= 0.10 * median(positive finite speeds)`; if no positive speed but finite speeds exist, 1 | `velocity_observed` | 0–1; empty finite speed → NaN; all stationary zeros → 1. |
| 34 | `x_std` | Population standard deviation of finite x positions | `observed_x` | Normalized fraction; constant x → 0; empty → NaN. |
| 35 | `y_std` | Population standard deviation of finite y positions | `observed_y` | Normalized fraction; constant y → 0; empty → NaN. |
| 36 | `x_range` | `max(x) - min(x)` over finite x | `observed_x` | Normalized fraction; constant x → 0; empty → NaN. |
| 37 | `y_range` | `max(y) - min(y)` over finite y | `observed_y` | Normalized fraction; constant y → 0; empty → NaN. |
| 38 | `held_fraction` | Mean of trial-reconstructed binary held state in window | `button_down` | Fraction 0–1; reconstructed from full-trial history. |
| 39 | `held_at_start` | First `button_down` value in the window | `button_down` | Binary 0/1; may reflect a press before the window. |
| 40 | `held_at_end` | Last `button_down` value in the window | `button_down` | Binary 0/1; release outside boundary does not affect the window. |
| 41 | `n_button_changes` | Sum of absolute adjacent differences of `button_down` inside window | `button_down` | Count; changes before window start are not counted. |
| 42 | `hold_duration_end` | Last row's `hold_duration`, zero when released and otherwise capped time since last press | `hold_duration` | Seconds, capped at 5; press history before window is used. |
| 43 | `time_since_press_end` | Last row's time since last press, capped at 5 | `time_since_press` | Seconds; never pressed in trial → 5. |
| 44 | `time_since_release_end` | Last row's time since last release, capped at 5 | `time_since_release` | Seconds; never released in trial → 5. |
| 45 | `path_while_held` | Sum of coordinate step lengths for steps whose destination row is held; uses `nansum` | `observed_x`, `observed_y`, `button_down` | Normalized fractions; one event/no steps → 0. |
| 46 | `held_move_ratio` | Held path / total path when total path > 0; otherwise initialized 0 | Features 45 and total coordinate path | Dimensionless 0–1 under ordinary finite data; zero total path → 0. |

Zero-path semantics differ by feature and are deliberate legacy behavior: straightness is NaN, held movement path is 0, held movement ratio is 0, and a finite stationary velocity sequence gives pause ratio 1. The feature API does not replace these with imputed values.

## Offline parity and golden evidence

`05_ML_MODELS/tests/fixtures/feature_extraction/offline_golden.json` contains non-sensitive, static input rows and output vectors generated from the pre-existing DataFrame reference function `windowing.extract_window_features()`. NaN is encoded as JSON `null`. Scenarios cover navigation-like motion, clicking events, dragging events, idle, zero path, press state crossing overlapping window starts, irregular times with negative coordinates, duplicate timestamps, insufficient events, short-trial acceptance, and a long gap that remains within one offline trial.

Tests compare the fixture against the old DataFrame reference exactly for accepted window metadata and with zero tolerance for the static source values (NaN matched as NaN). The new public API is compared to those same stored vectors, with exact count/order and NaN checks and 1e-12 floating comparison. Existing `tests/test_data_ml_contracts.py` separately compares old DataFrame extraction with the optimized array path and tests condition boundaries and dataset output in temporary directories. No canonical output dataset was regenerated.

The golden vectors prove behavior on those fixtures only. They do not constitute independent scientific validation, all-input correctness, model accuracy, or desktop feature parity. They are intentionally derived from the legacy implementation and should be reviewed by an ML owner before being used as a cross-language or production acceptance fixture. Task 4 validation regressions passed 17 focused feature tests and the related data-contract, artifact, inference, and experiment contract suites; this remains offline API evidence only.

## Proposed future desktop adapter contract (not implemented)

This section is an interface proposal, not a change to the Phase 06/07 event contracts.

### A. Already verified in existing desktop event records

`06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/events.py` exposes integer screen x/y, monotonic-seconds timestamp, event kind, button-state set, sequence number, injected-event flag and extra info. The Win32 source recognizes move and left/right/middle down/up. Injected events are marked; X-button and wheel events pass through. The event queue has bounded capacity and may coalesce adjacent moves. These are facts about the source interface, not proof of native runtime parity with browser collection.

### B. ML-side responsibilities possible once decisions exist

- Provide a pure, versioned conversion from accepted `MouseIoEvent`-like records to the offline event schema and event-derived columns.
- Verify strict sequence/timestamp order; reject duplicates/out-of-order records or return an explicit discontinuity result. Do not silently sort a live stream as the offline batch path does.
- Detect sequence gaps where sequence ownership makes that meaningful; invalidate windows affected by missing/coalesced events rather than pretending the original path was observed.
- Maintain only bounded event/derived-feature history required for the 500 ms windows, 100 ms stride, button state, and causal previous-event features.
- Emit an explicit `incomplete`/`invalid` window result on insufficient events, discontinuity, missing state or unsupported coordinate/event data. Never substitute zeros for absent values.
- Return the exact ordered 46 vector with schema version and window timestamps. Do not include `tremor_status`, class labels, participant IDs, screen metadata or model preprocessing values in model features.

### C. Desktop developer decisions required

- Does the producer receive every native movement, or a coalesced stream? Current runtime queue may coalesce moves under load; event counts and derivatives are affected.
- Where should the producer sit so that it receives a well-defined raw or filtered position stream without blocking the low-level hook or changing Adaptive Kalman behavior?
- How are native `left_down/up`, `right_down/up`, and `middle_down/up` mapped to the offline single generic `press`/`release` held bit? How are overlapping buttons and interrupted releases represented?
- What should happen when the filter/runtime bypasses, resets, changes display topology, or drops an event? How does window history reset without crossing a discontinuity?
- What queue capacity/overflow telemetry and CPU/latency budgets are acceptable for feature extraction?

### D. Unresolved until owner/ML evidence

- Training position units/origin and any normalization versus Windows physical screen pixels under DPI scaling, browser zoom, device-pixel ratio, and multi-monitor layouts.
- Whether absolute window timing and 500/100/5/200-ms rules are appropriate for live samples from a different source rate.
- Whether global desktop `double_click` should be emitted at all. Offline `double_click` is a collection/task event; it is not defined by the Win32 hook.
- Whether button state history begins at application startup, trial boundary, or another agreed reset boundary.
- How to treat long pauses. Offline windowing does not split on gaps, while live streaming should not join data across a lost stream without explicit policy.
- A tolerance and golden event sequences generated from the canonical ML pipeline and consumed by desktop tests.

No Windows coordinate conversion is proposed here. Do not silently scale, normalize, clip or translate coordinates to make numbers appear comparable.

## Compatibility and remaining limits

- Four approved labels and nine source-task mappings remain defined in the schema, but this feature API intentionally does not map or predict labels.
- `tremor_status` is condition metadata. The corrected dataset uses separated conditions; a feature vector remains condition-agnostic and does not receive the status.
- Imputation, scaling, and model input preprocessing are downstream training/runtime responsibilities. This module does not fit or apply an imputer/scaler.
- Desktop's `FeatureVector` contract and this API have not been tested together in an integration test. No classifier backend or actual inference call is connected.
- Desktop import packaging is unresolved; the module currently lives in `05_ML_MODELS/common/` and no packaged stable shared library has been established.
- Offline batch sorting accepts equal timestamps and sorts nonmonotonic records. A real-time adapter must have a distinct strict ordering policy and cannot claim exact behavior without agreed handling.
- No jerk or curvature columns exist in schema v1. Do not add them without a separate schema/model version and retraining approval.

## Next integration gates

1. Review this offline API and golden vectors with the ML/data owner; approve a versioned event-to-offline conversion, especially direction-change units and any missingness/zero-path details.
2. Decide desktop coordinate units/scaling, generic button mapping, move-coalescing policy, time/sequence discontinuities, and window reset/invalidity behavior. No decision should change Phase 06/07 event behavior implicitly.
3. Publish or package one shared, import-tested feature module. Add an integration test that imports the exact module from the desktop environment and compares 46 values against ML-owned golden raw-event fixtures under a stated tolerance.
4. Add a bounded live window producer outside hook/filter critical paths; test overload and lost-event invalidation.
5. Separately deliver and verify an approved immutable model/preprocessing bundle and preserve existing provenance/approval gates.
6. Only then connect completed feature windows to `AsyncInferenceService` and accepted predictions to the existing context-provider boundary; measure target Windows latency and exercise fail-safe fallback.
