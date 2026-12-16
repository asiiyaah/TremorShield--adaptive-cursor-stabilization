# TREMORSHIELD ML Integration Contract

**Contract:** `1.0.0` (desktop boundary, draft pending ML-team confirmation)
**Status:** Local interfaces and fake-provider tests exist. No production model configuration, feature-window builder, model backend, ML adapter wiring, or model download has been supplied or integrated.

This contract keeps inference outside the filter core. A future feature-window worker publishes a feature row to an asynchronous desktop inference service. An application-owned backend wrapper loads only a model bundle returned by the verified model manager, converts the real model API to this contract, and sends a prediction to `PredictionAdapter`. The adapter publishes a validated `InteractionContext`; the existing Phase 06 filter remains the sole owner of context policy and cursor filtering. The mouse hook and cursor output never call inference.

## Canonical labels and records

The internal order is `navigation`, `clicking`, `dragging`, `idle`. This order is for stable schema/reporting only; an adapter must normalize the model's **label strings**, not assume that an integer class index has this order. The current ML artifact validator uses title-case labels; `normalize_interaction_label()` accepts case/outer whitespace variants for these four labels and rejects unknown classes. Core `InteractionContext` records remain lowercase-only.

`InferencePrediction` is the app-side producer envelope:

| Field | Contract |
| --- | --- |
| `label` | External class-label string; normalized at `PredictionAdapter`. |
| `prediction_sequence` | Nonnegative, strictly increasing per inference stream/model session. Reuse with changed content is rejected. |
| `observed_at_s` | Monotonic seconds for the **end of the source feature window**, not the time a slow inference happened to finish. |
| `valid_until_s` | Explicit monotonic expiry greater than `observed_at_s`. No library default/TTL is imposed. |
| `model_version` | Must match the verified deployment. |
| `feature_schema_version` | Must match the deployment and feature row. |

There is deliberately no probability or confidence field: the current batch CLI emits hard labels and the model's confidence semantics are not confirmed. Invalid, wrong-version, stale and out-of-order results are rejected or return no current context; the filter falls back to its existing no-context behavior. Repeated consumption of one valid prediction is allowed until expiry but Stage 8.2's policy counts its sequence once.

`PredictionAdapter` is a thread-safe `ContextProvider`. It checks exact model/schema version, label, sequence, timestamp order and explicit expiry. It does not infer or manufacture an expiration. The same clock domain must be used for feature-window timestamps, `now_s`, prediction timestamps, and context expiry.

## Feature input contract

`FeatureVector` is one ordered numeric row plus `feature_schema_version` and monotonic `window_end_s`. It implements the field order currently checked into `05_ML_MODELS/models/feature_columns.json` (46 columns below); it is not a runtime feature extractor. Infinity is rejected; NaN represents missing numeric data for the fitted imputer. The future backend must ensure the final serialized artifact retains the training preprocessing pipeline or otherwise declare an exactly matching preprocessing contract.

Current offline windowing code uses **500 ms windows**, **100 ms stride**, at least **5 events**, and at least **200 ms observed span** (short trials with sufficient events can form one window). This is evidence about the checked-in offline preprocessing, not a guarantee about the final model's streaming window, latency, or inference cadence. Desktop real-time feature extraction/windowing is not implemented.

| Ordered columns | Meaning / training units inferred from checked-in extraction |
| --- | --- |
| `window_duration_sec` | Observed window span, seconds. |
| `n_events`, `n_move_events`, `n_press_events`, `n_release_events`, `n_double_click_events` | Integer event counts (numeric model inputs). |
| `velocity_mean`, `velocity_std`, `velocity_median`, `velocity_p10`, `velocity_p90`, `velocity_max`, `vx_mean`, `vx_std`, `vy_mean`, `vy_std` | Coordinate units per second. |
| `dx_mean`, `dx_std`, `dy_mean`, `dy_std` | Coordinate units per event. |
| `acceleration_mean`, `acceleration_std`, `acceleration_median`, `acceleration_p90`, `acceleration_max` | Coordinate units per second squared. |
| `direction_change_mean`, `direction_change_std`, `direction_change_median`, `direction_change_p90` | Radians, from the collector's `acos` direction calculation. |
| `path_length`, `net_displacement`, `x_std`, `y_std`, `x_range`, `y_range`, `path_while_held` | Training coordinate units. |
| `path_straightness`, `pause_ratio`, `held_fraction`, `held_move_ratio` | Ratios in `[0,1]` when valid. |
| `held_at_start`, `held_at_end` | Binary button state, `0` or `1`. |
| `n_button_changes` | Integer count. |
| `hold_duration_end`, `time_since_press_end`, `time_since_release_end` | Seconds; offline builder caps “time since” at 5 seconds. |

The data-collection page records `clientX/clientY` browser client coordinates; Windows hook coordinates are physical desktop pixels. They are not interchangeable by assumption. Matching coordinate scale/normalization, event semantics, button aggregation and timestamps between training and eventual desktop feature generation is a blocking ML/data contract decision. No global/browser coordinate conversion is defined here.

## Deployment configuration and trust

No repository ID, revision, model filename, model version, feature-schema version, runtime pin, or digest is hardcoded. `ModelDeploymentConfig` must be supplied by the desktop release configuration and includes:

- Hugging Face `owner/repository` ID and immutable 40-hex commit revision.
- Model version, feature-schema version and relative artifact filename/layout.
- A trusted SHA-256 entry for **every downloaded file** (artifact plus required metadata/feature schema).
- Supported Python version and pinned model-runtime dependencies.

The trust manifest must come from a trusted application release/configuration channel independent of the model repository (for example, authenticated signed release metadata). A `SHA256SUMS` file fetched alongside a model is not an authentication root. The current source has no release-signing key, signature verification or approved deployment configuration; production model loading is blocked until the owner supplies this trust root. The manager's API accepts already trusted deployment metadata and never reads the downloaded checksum as authority.

The release-owned configuration shape is:

```json
{
  "contract_version": "1.0.0",
  "repository_id": "<owner>/<repository>",
  "revision": "<immutable-40-hex-commit>",
  "model_version": "<release-model-version>",
  "feature_schema_version": "<teammate-schema-version>",
  "artifact_filename": "<relative/path/to/model-artifact>",
  "trusted_artifacts": [
    {"filename": "<relative/path/to/model-artifact>", "sha256": "<trusted-64-hex-digest>"},
    {"filename": "<relative/path/to/feature-schema.json>", "sha256": "<trusted-64-hex-digest>"}
  ],
  "supported_python": "<supported-Python-version-range>",
  "dependency_versions": {"<package>": "<exact-version>"}
}
```

This describes the release input; the configuration is not read from the model repository and must be authenticated before it is passed to `ModelManager`.

The manager stores versions under `%APPDATA%\\TREMORSHIELD\\models\\<model-version>-<revision>` on Windows (`default_config_directory()/models` elsewhere). Each version/revision gets a separate immutable cache directory. It validates every trusted digest on cache reuse. It does not overwrite or remove older versions. A failed/interrupted download is confined to a temporary staging directory and is not returned as a loadable bundle. A corrupt cached bundle fails closed; publish an explicit new immutable revision/version rather than silently replacing it. `prepare(allow_download=False)` succeeds only when the exact compatible deployment is cached and verified and reports `source=offline_cache`; there is no automatic connectivity probe.

`huggingface_hub` is already present in the ML requirements, but the desktop model manager uses the Python standard library HTTP client and adds no dependency. The eventual model backend requires the model's actual compatible `joblib`/`scikit-learn`/NumPy package set; the existing development pins do not prove the packaged executable contains those dependencies. Packaging must be reviewed after the real model format/runtime is agreed. Hub tokens, if a private repository is used, are obtained through an injected token provider and must never be persisted in settings or logs.

## Component interfaces

Implemented interfaces live under `src/tremorshield_desktop/services/`:

- `ml_contract.py`: versioned data records, 46-column feature order, deployment config, `InferencePrediction`, and the application-owned `InferenceBackend` protocol. This protocol is a wrapper target, **not** the classifier teammate's unknown model API.
- `model_manager.py`: `ModelManager.prepare(allow_download, progress, cancel_event) -> VerifiedModelBundle`; pinned revision, independent injected trusted hashes, per-user cache, offline reuse, progress, temporary staging, integrity rejection. It does not deserialize.
- `inference_service.py`: `AsyncInferenceService.start(allow_download=False)`, nonblocking `submit(FeatureVector)`, `snapshot`, and bounded `stop(timeout_s)`. It performs manager preparation, backend loading and prediction on a dedicated worker. A one-item pending queue replaces older not-yet-started windows, preventing inference backlog. A result completing after shutdown is discarded. A worker that cannot stop within its timeout is reported; Python does not forcibly terminate the provider call.
- `prediction_adapter.py`: `PredictionAdapter.publish(InferencePrediction, now_s) -> bool`, `latest(now_s) -> InteractionContext | None`, `reset()`. It is the boundary between model-side records and Phase 06 contexts.

These components are not connected to `DesktopApplication` or `DesktopFilterPipeline` yet. The current desktop uses an empty `ScriptedContextProvider`, the filter starts without ML, and neither model operations nor app startup can activate stabilization. Feature extraction and inference must run outside both the hook callback and filtering worker.

## Minimal future desktop lifecycle

No screen/UI changes are part of this stage. The existing service-worker pattern can invoke model setup/load away from the Qt event loop. Future Settings or Diagnostics controls need only show:

- `Not configured`, `Not downloaded`, `Downloading` with bytes/progress, `Loading`, `Ready` with model version, `Offline (cached model ready)`, or `Error` with retry.
- An explicit Setup/Download action and an explicit retry/update action.
- Model availability independent from filter activation. Startup remains OFF; model load completion must never call runtime activation.

An update uses a new pinned revision/version and leaves the previous cache intact. A download/load failure leaves the Adaptive Kalman filter usable with fallback context.

## Fake-provider tests and evidence

`tests/test_ml_integration.py` exercises the manager with fake download streams and the inference path with fake backends. It must not read local model artifacts, load `joblib`, contact Hugging Face, register hooks, or move a cursor. Its passing result proves only the desktop boundary behavior, not classifier compatibility or native Windows behavior.

## ML teammate delivery checklist

Before a real adapter is written, request:

1. Approved final bundle and actual repository ID, immutable commit revision, relative artifact layout and model/version metadata.
2. Publisher-authenticated deployment manifest/signature and trusted expected SHA-256 for every required file; hash verification alone is insufficient without this trust anchor.
3. Actual inference API and a small wrapper example; load/predict/close behavior, thread-safety, cancellation/close behavior, and representative latency/memory/loading time.
4. Exact class strings, class index order, normalization rules and confirmation that all four classes are present. Adapter maps labels by string; no fifth/unknown labels.
5. Actual model runtime Python and exact pinned dependencies; whether the serialized object includes fitted median imputation and (for SVM) standardization.
6. Versioned feature names/order/types/units and schema digest; confirm or revise the checked-in 46-column schema.
7. Exact preprocessing, missing/NaN/infinity behavior, value scaling/normalization, coordinate origin/units/DPI handling, button and event semantics.
8. Streaming window length, stride, minimum data and inference cadence; source window-end timestamp semantics and monotonic clock domain.
9. Sequence-ID scope/monotonicity and reset rules; explicit validity/expiry policy tied to measured cadence and worst-case inference delay. Do not pick a TTL or classifier-confidence threshold in the desktop adapter without this evidence.
10. Probability output meaning/calibration, if any; until verified the interface remains hard-label-only with no confidence value.
11. Expected loading time, inference p50/p95/p99 latency, memory footprint, device/resource use, failure modes, and update/offline compatibility guarantees.
12. A non-sensitive known-input fixture with expected feature vector and result schema for stubbed compatibility testing; no model retraining is needed for this handoff.

## Open release gates

- Actual model API, model type, artifact, authenticated provenance, hashes, repository, revision and deployment metadata.
- Agreement on feature schema/preprocessing, browser-client versus desktop-physical coordinate scale, event meanings and cadence.
- Sequence scope, monotonic timestamp origin, expiry policy and inference latency budget.
- Probability semantics (if any), confidence policy and any future class-switch confirmation tuning.
- PyInstaller hidden imports/bundle size/runtime dependency pins after model type is known.
- Thread behavior under the provider's real slow/hung load/predict/close operations.
- Native hook, cursor output and real-time performance remain separately unverified.

## Stage 8.4 audit: streaming feature parity is blocked

The training source was inspected directly in `05_ML_MODELS/common/windowing.py`, `05_ML_MODELS/models/feature_columns.json`, `05_ML_MODELS/models/training_metadata.json`, `05_ML_MODELS/scripts/train_all_4_models_task_classification.py`, and the collection frontend/backend. The JSON schema and training metadata both declare 46 columns in the order above. `FEATURE_COLUMNS_V1` in `services/ml_contract.py` mirrors that order, but that proves schema-name parity only; it does not prove a desktop feature row is equivalent to a training row.

### Verified offline behavior

- Defaults are `WINDOW_SIZE_SEC = 0.500`, `STRIDE_SEC = 0.100`, `MIN_EVENTS = 5`, and `MIN_WINDOW_DURATION_SEC = 0.200`. Window bounds are start-inclusive/end-exclusive. For trials shorter than 200 ms, the whole trial is emitted if it has at least five events. Otherwise a window needs at least five events and an observed first-to-last event span of at least 200 ms.
- `add_elapsed_seconds` requires the caller to specify seconds or milliseconds, rejects nonnumeric/nonfinite timestamps, and stable-sorts by timestamp. It does not itself reject equal timestamps. The collector rejects backwards timestamps but permits equal timestamps; its `record` method substitutes `1e-4` seconds for nonpositive deltas when deriving kinematics.
- The 46 aggregate formulas consume event counts, elapsed time, observed dx/dy, vx/vy, speed, acceleration, direction change, observed x/y, and reconstructed button-state columns. Speed is summarized with mean, population standard deviation, median, p10, p90 and max; vector/displacement summaries use means and population standard deviation; acceleration and direction change use the listed aggregate statistics. Path length is the sum of paired step magnitudes, net displacement is the magnitude of summed dx/dy, straightness is their ratio (NaN when path length is zero), and pause ratio counts speeds at or below 10% of the positive-speed median (1 when no positive speed exists).
- Numeric feature inputs are coerced and nonfinite values are excluded per feature; empty inputs produce NaN. The training script converts infinities to NaN and saved model pipelines use median imputation; SVM additionally applies `StandardScaler`. Imputation statistics are fitted from training data and live extraction must not fit or substitute its own statistics.
- Button state is rebuilt for each trial from generic `press`/`release` event strings. Any press sets one binary held state and any release clears it. “Time since” values are capped at five seconds. This is not equivalent to independent multi-button state tracking without an explicit adapter rule.
- Data collection records `e.clientX/e.clientY` from the browser viewport, alongside `window.innerWidth/innerHeight`. The frontend emits `move`, `press`, `release`, and heuristic `double_click` events; double-click uses `<0.4 s` and `<15` coordinate units, only during that task. The server derives dx/dy, velocity, acceleration and direction change from event-to-event coordinate differences and timestamps.

### Coordinate and event compatibility

No absolute x/y means are model inputs, so translating an entire trajectory leaves the listed movement features unchanged, assuming event ordering and coordinate differences are otherwise preserved. That does **not** make browser client coordinates equivalent to Windows physical desktop pixels. A coordinate scale factor `s` scales dx/dy, speed, vx/vy, acceleration, path length, net displacement, x/y standard deviations/ranges, and path-while-held by `s`. Direction changes, straightness, pause ratio and held-move ratio are invariant to a uniform positive scale, but the scale-sensitive columns are not. **Correction from source review:** the corrected offline pipeline does normalize positions before feature extraction. `02_DATA_CLEANING/scripts/final_clean.py` sets `x_normalized = x / screen_width` and `y_normalized = y / screen_height`; the corrected synthetic pipeline carries these normalized fractions into `observed_x/y` and recalculates observed kinematics from them. The collector records browser `clientX/clientY` with `window.innerWidth/innerHeight`. Thus the current corrected dataset's observed coordinate unit is a dimensionless viewport fraction, and screen dimensions are used upstream to normalize positions even though they are not model features. This does not define a conversion from arbitrary Windows virtual-screen pixels to the training viewport fractions; the SVM's fitted scaler is downstream and does not establish coordinate equivalence.

Negative desktop origins therefore do not by themselves affect translation-invariant statistics, but multi-monitor topology, DPI scaling, browser zoom/device-pixel ratio, event sampling and coordinate discontinuities can affect units or differences. The training-side normalization step is verified from source; the applicable viewport/window bounds and coordinate transform for a global desktop hook remain unresolved. Do not normalize by total virtual-screen dimensions or otherwise rescale at runtime until the ML/data owner and desktop developer approve a conversion and provide representative parity fixtures.

The native hook also does not inherently emit the training page's double-click event. Mapping native button-down/up and multiple physical buttons into the collector's generic press/release and task-specific double-click semantics needs agreement. The training extractor is an ML-phase module, imports NumPy and pandas, and exposes DataFrame functions plus internal windowing helpers; the desktop app has no stable packaged public import for it. Copying its formulas or privately reimplementing its kinematics/window semantics would create a second implementation and is deferred.

### Required shared interface before implementation

The ML teammate should publish a versioned, importable feature package or supported pure function used by both the training pipeline and desktop runtime. At minimum it must accept ordered raw event records plus an explicit coordinate-space/unit identifier, preserve the 500 ms / 100 ms / 5-event / 200 ms rules (or publish an approved revised config), and return ordered finite-or-NaN features with a schema version. The same implementation must own timestamp ordering/discontinuities, event mapping, kinematic derivation, button semantics, preprocessing and all 46 formulas. It must include golden input events and expected 46-value output from the training path, including button and missing-value edge cases.

The eventual desktop wrapper should be a bounded, nonblocking producer separate from filter state: `push(MouseSample) -> None` on the capture handoff; a worker emits completed `FeatureWindow` values containing `window_sequence`, `window_start_s`, `window_end_s`, `model_version`, `feature_schema_version`, ordered `feature_names`, and ordered `values`; the caller submits those values to `AsyncInferenceService` without running extraction on the hook callback or filter worker. Buffer overflow and discontinuity must invalidate/reset affected windows rather than silently merge data across gaps. Stage 8.3's `FeatureVector` currently lacks a window sequence and start timestamp; extend that contract only with the shared window service so sequencing and temporal semantics are defined once. Model version remains sourced from the selected verified deployment, not guessed by the feature service.

### Stage 8.4 disposition

No desktop feature-window builder or second copy of the ML extractor was added. Exact feature parity cannot currently be demonstrated because the runtime cannot call a stable shared public extractor, coordinate scale agreement is absent, and native-to-training event semantics are not specified. No model inference or native cursor behavior was exercised. The desktop feature pipeline is **not ready** for the real model. Resume implementation only after the ML teammate supplies the shared feature API, agreed coordinate and event mapping, schema/version ownership, and golden fixtures; then compare desktop windows against that same training implementation under an explicitly approved numeric tolerance.

---

# ML Team Integration Handoff

This section is the coordination checklist for delivering a model that can be integrated without changing the established training semantics or weakening the cursor safety boundary. It supplements the verified code contracts above. It does not assert that a model is integrated.

## Intended end-to-end data flow

```text
Windows mouse events
  -> bounded desktop event/window service             [pending]
  -> shared training/runtime feature extractor        [pending ML deliverable]
  -> ordered 46-feature window                        [contract shape exists; producer pending]
  -> AsyncInferenceService on its worker              [infrastructure implemented; real backend pending]
  -> InferencePrediction                              [contract implemented]
  -> PredictionAdapter                                [implemented]
  -> InteractionContext                               [Phase 06 contract implemented]
  -> ContextAwareAdaptiveFilter / ParameterPolicy      [implemented; live ML connection pending]
  -> Windows cursor output                            [separate Stage 5 I/O implementation]
```

`AsyncInferenceService` has no cursor/runtime reference. The model may return a label through its backend; it must never mutate Kalman state, filter parameters, or cursor coordinates directly. `PredictionAdapter` validates and translates the prediction to the existing filter context type. The policy consumes context and causal motion metrics and applies bounded, rate-limited parameter adaptation. When no valid context exists, the filter continues with its existing safe no-context behavior.

### Current component status

| Component or claim | Status | Evidence / limit |
| --- | --- | --- |
| `InferencePrediction` record | Implemented | `services/ml_contract.py`; carries label, sequence, source-window observation time, expiry, model version and feature-schema version. |
| Canonical interaction labels | Verified | Phase 06 `types.py` and desktop prediction adapter use `navigation`, `clicking`, `dragging`, `idle`; unknown labels are rejected. Training metadata lists classes in a different order, so an estimator's output must be mapped by its actual class names, not positional assumption. |
| `ModelManager` | Implemented | Pinned repository/revision, per-version cache, hash verification and offline cache behavior. It verifies against trusted digests supplied by its caller; it does not authenticate the source of that trust. |
| Hugging Face HTTP download/cache | Partially verified | Standard-library downloader and manager are exercised with fake downloaders. No live Hub download or production configuration was verified. |
| `AsyncInferenceService` | Implemented infrastructure | Dedicated worker and one-item latest-pending queue; fake backends verify worker behavior. No real model backend is present. |
| `PredictionAdapter` | Implemented | Validates model/schema, canonical label, sequence and monotonic times, rejects stale/out-of-order/duplicate/conflicting predictions, publishes `InteractionContext`. |
| 46-feature names and ordering | Verified | `05_ML_MODELS/models/feature_columns.json`, `training_metadata.json`, and `FEATURE_COLUMNS_V1` match in the verified schema comparison. This is name/order parity only. |
| Offline window constants | Verified | `common/windowing.py` has 500 ms, 100 ms stride, 5-event minimum and 200 ms observed-span minimum. |
| Desktop numerical feature parity | Pending ML teammate and desktop implementation | No production desktop feature builder or golden comparison exists. |
| Coordinate compatibility | Pending ML teammate | Browser client coordinates versus Windows physical desktop pixels; scaling/normalization is unresolved. |
| Event/button compatibility | Pending ML teammate | Browser task event semantics and native event mapping are unresolved. |
| Real model loading | Not tested | Current inference tests use fake backends. `ModelManager` deliberately does not deserialize. Local `.joblib` artifacts are present under `05_ML_MODELS/models/`, but presence is not trust, compatibility, or integration evidence. |
| Actual model inference | Not tested | No production backend, deployment config, or approved end-to-end feature fixture. |
| Native Windows cursor-output integration | Not tested by this handoff | Must be validated separately under the cursor-output safety plan; mocked inference tests do not exercise native hooks or output. |

The handoff task referred to `05_ML_MODELS/feature_columns.json` and `05_ML_MODELS/training_metadata.json`; those exact paths are unavailable. The verified files are `05_ML_MODELS/models/feature_columns.json` and `05_ML_MODELS/models/training_metadata.json`. No standalone `05_ML_MODELS/feature_extractor.py` or packaged shared feature API was found; the offline feature implementation is in `05_ML_MODELS/common/windowing.py`. Desktop packaging metadata is under `07_DESKTOP_APPLICATION/packaging/`, rather than a `pyproject.toml` at the desktop application root.

## Deliverables requested from the ML teammate

### A. Shared feature extractor API

Provide a stable, versioned, importable Python package or module that is used by both training and desktop inference. The desktop must call the same implementation that produced training features. Do not ask the desktop developer to port or retype the 46 formulas.

The deliverable must specify:

- Actual import path and exported function/class names, with signatures and input/output types.
- Supported Python versions, direct/transitive dependencies and exact tested versions, plus a packaging method that works in the Windows desktop build.
- Required raw event fields, event ordering requirements, coordinate-space and unit identifiers, and whether preprocessing happens inside the API.
- Window configuration and the relationship between event ingestion, window completion and inference calls.
- Exact output names, ordering, types, units, missing-value representation, and schema version.
- Validation and error behavior for malformed, missing, nonfinite, duplicated, out-of-order or discontinuous input.
- Compatibility/versioning policy for changes to formulas, window rules, dependencies, or event mapping.

The following is an **illustrative shape only**, not an existing API. Names, arguments and types must be confirmed by the ML teammate before desktop code relies on it:

```python
# Illustrative only; no such public API is currently available.
extract_feature_window(
    events: Sequence[TrainingCompatibleEvent],
    config: FeatureWindowConfig,
) -> FeatureWindowOutput
```

`FeatureWindowOutput` should expose the schema version and ordered features as well as the window's monotonic start/end times. The API must not depend on UI objects, Windows handles, or Adaptive Kalman internals.

### B. Schema and numerical parity

The verified feature schema is the 46-element order in `FEATURE_COLUMNS_V1`, mirrored by `05_ML_MODELS/models/feature_columns.json` and `training_metadata.json`. The verified offline window defaults are 0.500 s duration, 0.100 s stride, at least 5 events, and at least 0.200 s observed span. These facts alone do not make runtime outputs equivalent.

Provide the authoritative definitions, units, expected ranges, preprocessing and missing-value behavior for each feature; confirm whether the model artifact includes the fitted imputer and scaler. Supply golden event sequences and expected 46-value output rows from the training implementation. State an approved numeric comparison tolerance and explain whether it is absolute, relative, or per-feature. Numerical parity tests against the shared extractor are a mandatory integration gate; the desktop must not fit its own imputer/scaler or replace the trained preprocessing.

The current ordered names are, for auditability:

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

### C. Coordinate-system compatibility

The corrected offline path uses normalized browser viewport fractions: the collector reports `clientX/clientY` and viewport dimensions, and `final_clean.py` divides x/y by those dimensions before the synthetic generator recalculates observed features. The desktop hook uses signed Windows physical screen pixels under its DPI-awareness setup. The desktop-to-training conversion remains unresolved: confirm the intended mapping of the active application viewport/window, its origin and dimensions, browser zoom/device-pixel ratio where relevant, and the behavior across monitors/DPI. Several length, displacement, speed, velocity and acceleration features are scale-sensitive. Do not infer that dividing by total virtual-desktop dimensions is the correct mapping; provide an approved formula and representative parity fixtures before runtime normalization.

For non-canonical or historical training sources, confirm whether the same normalization and viewport semantics apply. For the canonical corrected generation, the source code shows viewport-fraction normalization as described above. Confirm whether browser zoom/devicePixelRatio affected the collected values and specify the approved Windows-to-training transform, required viewport metadata, and expected behavior under different display sizes, DPI scales, multi-monitor layouts and negative origins. Do not leave the desktop team to infer a transform from display dimensions.

### D. Mouse event semantics

Provide an explicit, approved mapping from Windows hook events to the events consumed by the training extractor for:

- Movement and idle/no-movement periods.
- Press, release, drag start, drag continuation and drag end.
- Single click and double click, including whether double click is a separate event or derived from timestamps and position thresholds.
- Left/right/middle and any unsupported buttons.
- Missing, duplicated or injected events and transitions crossing a discontinuity.

The web collector creates `double_click` using a task-specific heuristic (`dt < 0.4 s` and distance `< 15` browser coordinate units) while processing mouse-down in the double-click task. A global desktop service cannot assume the same task mode exists. Confirm whether this synthetic event belongs in the model's live input at all. Native multi-button state also differs from the offline extractor's single generic binary state, where every press sets held and every release clears it. This mapping must be agreed before feature-window construction begins.

### E. Timestamp and window behavior

Specify source clock, monotonicity and units; the current desktop contract uses monotonic seconds. Define equal timestamps, ordering ties, late/out-of-order events, event loss, long pauses and clock resets. Confirm when the extractor starts a new segment and how button state is initialized across it. Confirm 500 ms window/100 ms stride overlap, short-trial behavior, minimum event/span rules, timestamp gap policy, and whether a partial trailing window is emitted. Clarify whether window sequence numbers restart per application run, model session, or stream, and how they relate to prediction sequence numbers.

The eventual desktop service will use bounded buffering and a worker so feature extraction does not block the Windows hook callback or the cursor-processing path. The ML team must define which windows become invalid when the buffer overflows or the event stream has a discontinuity; data from either side of a gap must not be joined silently. Inference sequence and event/window sequence are separate concepts unless both teams explicitly standardize them.

### F. Model input contract

Confirm actual input shape and dtype, whether inference accepts one window or a batch, exact feature ordering, whether named columns or positional arrays are required, how NaN and invalid rows are handled, and which preprocessing steps are already included in the saved estimator. State whether metadata beyond the 46 values is required. Provide an example call using the actual artifact and runtime—not a guessed adapter. The current `FeatureVector` accepts an ordered tuple of 46 numeric values (NaN permitted, infinity rejected), schema version and `window_end_s`; it does not yet carry a window sequence or start timestamp. Those timing fields need to be agreed and added with the feature-window service before live submission.

### G. Prediction output contract

The desktop boundary currently defines `InferencePrediction(label, prediction_sequence, observed_at_s, valid_until_s, model_version, feature_schema_version)`. Times are monotonic seconds; `observed_at_s` means source feature-window end, not inference completion time. Expiry must be explicit. The `PredictionAdapter` normalizes recognized label casing at the boundary, rejects unknown labels and mismatched versions, and creates a Phase 06 `InteractionContext` with source `ml` and the prediction sequence.

Confirm actual label strings and estimator class order from the delivered artifact. Training metadata lists `clicking`, `dragging`, `idle`, `navigation`; the internal canonical label tuple is `navigation`, `clicking`, `dragging`, `idle`. Backend output must map by actual class name, never by an assumed shared index order. State whether output is hard-label-only or includes calibrated probabilities; if probabilities exist, define their order, meaning, calibration, low-confidence handling and ties. No confidence field or threshold is currently present in the application contract. Do not add one without documented semantics and a joint policy decision.

### H. Inference performance requirements

Provide measurements from the actual target runtime for cold/warm load time, single-window p50/p95/p99 and worst observed inference latency, memory, CPU, prediction frequency and any device use. Include test machine/runtime details and whether measurements include preprocessing. Supply all runtime dependencies and their tested pins. Estimates should be labeled as such.

The desktop worker is designed for asynchronous execution with a bounded one-pending-window queue; a newer pending feature window replaces an older not-yet-started one under load. Results carry a sequence and source-window timestamp, and stale/out-of-order predictions are rejected by the adapter/policy. When no fresh prediction is available, filtering follows its existing safe context fallback. Mouse input and cursor output must not wait synchronously for the model. Real backend latency, cancellation and shutdown behavior remain unknown until measured.

### I. Artifact and Hugging Face delivery

Provide repository ID, immutable 40-character commit revision, exact relative artifact and metadata filenames, format, model version, feature schema version, training/preprocessing version, supported Python and exact dependency versions. Include actual load/predict/close examples and metadata needed to verify `classes_`/feature order. Artifacts exist in local repository paths under `05_ML_MODELS/models/` (including `.joblib` files), but a deployment repository/revision, approved selected artifact, authenticated release manifest and production configuration are not established by that fact.

The application `ModelManager` can download pinned files, cache each version separately and verify caller-supplied SHA-256 digests. It does not deserialize the artifact or establish where its trusted digests came from. Because joblib/pickle-based artifacts can execute code during loading, only an approved trusted release may be deserialized. Supply signed/authenticated release metadata or another independently trusted distribution channel for the hashes. A checksum fetched from the same unauthenticated model repository as the artifact is not an authenticity proof.

### J. Golden fixtures and integration validation

This is a mandatory deliverable. Supply a small approved fixture set with ordered raw events, monotonic timestamps, coordinate-space/unit metadata, buttons/events, expected 46-value features, expected model output, and expected probabilities only if supported. Include navigation, clicking, dragging and idle; short trials; missing/duplicated events; long pauses; coordinate scaling; discontinuities; and double-click cases. Mark any sensitive fields and provide non-sensitive or synthetic fixtures suitable for repository tests.

The joint verification sequence is:

1. Run the supplied events through the shared training/runtime extractor.
2. Compare all 46 generated values and names with fixture expectations under the approved tolerance, including NaN behavior.
3. Run inference with the final trusted artifact and compare the output contract and expected class mapping.
4. Verify asynchronous delivery and sequence/time semantics with a stubbed worker test, then the real backend.
5. Verify stale, invalid, unknown-label and wrong-version results fall back safely.
6. Verify that slow inference, exceptions and shutdown cannot block mouse capture or cursor processing.
7. Separately validate native cursor behavior only after the project's Windows output safety gate is cleared; model fixtures alone do not verify hooks or cursor output.

## Responsibility split

**ML teammate:** provide the shared extractor package/API, schema and preprocessing authority, coordinate and event mapping, timestamp/window rules, golden fixtures and tolerances, actual input/output contract, final artifact and authenticated release metadata, runtime pins, and measured performance/operational behavior.

**Adaptive Kalman + Desktop developer:** adopt the shared extractor without copying formulas; implement bounded desktop event/window buffering; compare numerical output against ML-owned fixtures; extend the feature record with agreed window sequence/start/end metadata; submit windows to `AsyncInferenceService`; publish validated predictions through `PredictionAdapter`; and verify context-policy fallback and end-to-end delivery without linking model code into Kalman internals.

## Joint integration acceptance checklist

Do not declare actual model integration complete until each applicable item is checked with evidence:

- [ ] Shared extractor API is supplied, versioned and used by training and desktop.
- [ ] Exact feature schema, order, units and preprocessing are confirmed.
- [ ] Coordinate mapping and DPI/display assumptions are approved.
- [ ] Mouse event, button, drag, click and double-click semantics are approved.
- [ ] Timestamp, window, discontinuity and sequence behavior are approved.
- [ ] Golden fixtures and numeric tolerances are supplied.
- [ ] Numerical parity tests pass for all 46 values and edge cases.
- [ ] Final model artifact, immutable revision and model/schema versions are supplied.
- [ ] Trusted release metadata and every required artifact digest are authenticated.
- [ ] Runtime dependencies are pinned and compatible with the packaged Windows application.
- [ ] Real model loading succeeds using the approved release artifact.
- [ ] Input shape, preprocessing, output classes and probability semantics (if any) are verified.
- [ ] Asynchronous inference works without blocking mouse capture or cursor processing.
- [ ] Stale, invalid, unknown and wrong-version predictions trigger safe fallback.
- [ ] Predictions reach `InteractionContext` with correct label, source, sequence and time.
- [ ] Adaptive context switching and parameter bounds are verified with actual predictions.
- [ ] End-to-end tests pass; native cursor-output tests are reported separately.

## Next implementation stage

Stage 8.4 remains blocked at the feature producer boundary. The next step is an ML-team handoff/contract review, not desktop extractor coding. Once the shared API, coordinate/event decisions and fixtures are approved, implement a desktop-side bounded `FeatureWindow` producer around that API and extend `FeatureVector` with the agreed window sequence and start time. Then run numerical parity fixtures before connecting produced rows to the already asynchronous inference service. Real model loading/inference and native cursor output remain separate validation gates.
