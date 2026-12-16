# ML-to-Desktop Feature Extraction Handoff

Status: **handoff contract only — desktop integration is not verified or ready**.
ML API: `05_ML_MODELS/common/feature_extraction.py` (`FEATURE_EXTRACTION_API_VERSION = "1.0.0"`).
Feature schema: `05_ML_MODELS/models/feature_columns.json` (schema version `1.0.0`, exactly 46 ordered features).

## What ML owns now

The ML API exposes:

```python
from feature_extraction import extract_trial_feature_windows

result = extract_trial_feature_windows(
    enriched_trial_dataframe,
    timestamp_unit="seconds",       # "seconds" or "milliseconds"
    time_column="timestamp",        # or "elapsed_sec"
    coordinate_unit="unresolved",  # use an explicit unit when approved
)
```

Add `05_ML_MODELS/common/` to the interpreter import path before importing. This is a local repository module arrangement, not a stable packaged shared dependency. **No desktop import/integration test has been completed.** Do not connect this import to the runtime until packaging/import ownership is agreed and tested in the desktop environment.

The DataFrame is one offline-compatible, already kinematically enriched trial. It must provide:

- `timestamp` or trial-relative `elapsed_sec`.
- `event` using the offline event vocabulary.
- `observed_x`, `observed_y`.
- `dx_observed`, `dy_observed`, `vx_observed`, `vy_observed`.
- `velocity_observed`, `acceleration_observed`, `direction_change_observed`.
- Optional `participant_id`, `session_id`, `trial_id`, `task`, `tremor_status`, or `tremor_applied` must each be constant within the supplied trial. They are not returned as model features.

For time units, `timestamp_unit` describes `timestamp` and selects seconds or milliseconds conversion. If `time_column="elapsed_sec"`, that column is already seconds, so pass `timestamp_unit="seconds"`; the API rejects the contradictory milliseconds setting with `FeatureInputError`. The prepared-array entry point also validates elapsed coverage and finite times, one-dimensional supplied arrays, consistent supplied lengths, and slice bounds. It retains legacy NaN results for unavailable optional derived arrays and does not pad or impute them.

The existing ML code will stable-sort batch timestamps, compute elapsed seconds, rebuild one generic button state from `press`/`release`, apply canonical windows (500 ms width, 100 ms stride, 5-event minimum, 200 ms observed-span minimum), and extract the 46 ordered values. `FeatureExtractionResult` returns `status="complete"` and one or more `FeatureWindow` objects, or `status="incomplete"`, no windows, and a reason when the trial produces no accepted window. Missing required columns, mixed trial/condition identifiers, and malformed timestamps raise `FeatureInputError`; an empty DataFrame returns an explicit incomplete result. Nonfinite numeric feature entries follow current offline behavior (drop in numeric summaries, which can yield NaN); no zero-imputation is performed. Infinite final features are rejected.

Each `FeatureWindow` contains:

- `feature_schema_version`
- `feature_names` in canonical order
- `values` in the same order
- `coordinate_unit`
- `window_start_sec`, `window_end_sec`, `observed_duration_sec`, and `event_count`

Use `window.as_mapping()` for named features. The feature vector has **no label, participant/session/trial metadata, `tremor_status`, or tremor prediction**. The schema classes are Navigation, Clicking, Dragging, and Idle; target mapping stays in the training/window dataset layer.

## Why a desktop event cannot be passed directly yet

The Windows source (`MouseIoEvent`) currently supplies signed screen-pixel x/y, monotonic timestamp seconds, supported event kind, button-state set, sequence, and injected flag. The extractor input above instead requires event-derived `observed_*` columns and generic `move`/`press`/`release`/`double_click` semantics. The existing desktop event queue may coalesce adjacent move events. The model feature formulas include counts and derivatives, so coalescing changes their numerical values.

There is no adapter in this handoff that converts raw `MouseIoEvent` into the enriched DataFrame. The canonical corrected offline generator receives normalized position fractions: `final_clean.py` divides collected x/y by the collection-reported width/height, the collector records browser `clientX/clientY` with `window.innerWidth/innerHeight`, and the synthetic tremor path preserves that normalized coordinate space. This establishes the training-side convention. It does not establish how arbitrary Windows virtual-desktop pixels should map to a browser viewport fraction; the desktop hook lacks browser viewport/window origin and size, and per-monitor DPI/display topology also differs. Do not divide by total virtual-screen dimensions or otherwise normalize without owner approval and parity evidence. Do not construct the remaining derived columns by copying or approximating formulas in desktop code. A future shared adapter must use the same canonical derivation, or prove parity against ML-owned raw-event fixtures.

## Responsibilities boundary

### ML owner

- Own the canonical 46 formulas, feature ordering/version, missing/NaN policy and offline window acceptance semantics.
- Supply shared, importable event enrichment/window logic if the desktop stream is approved as a model input.
- Define expected feature vectors from deterministic raw events and the numeric comparison tolerance.
- Keep label and `tremor_status` metadata out of feature values.

### Desktop owner

- Keep the native hook, `MouseIoEvent`, event queue, worker, Adaptive Kalman, cursor output and fail-open behavior unchanged unless separately approved.
- Decide where to tap the event stream, how to report queue coalescing/loss, and how resets/bypass affect pending feature windows.
- Avoid running feature extraction in the hook callback or filter worker; use bounded buffering and a separate worker after contract approval.
- Preserve the model approval, artifact trust, schema/hash validation, and inference service gates.

### Decisions required before implementation

1. **Coordinate units:** training coordinate origin/units/normalization and any approved transform from browser coordinates to Windows physical pixels. Consider DPI scaling, browser zoom, multi-monitor extents and negative origins. No conversion is authorized or verified here.
2. **Event mapping:** native left/right/middle transitions to the offline single generic held bit; overlapping presses; missing release recovery; and whether a global desktop double-click can be represented.
3. **Sampling/loss:** whether the producer sees hook events before movement coalescing; sequence gap policy; duplicate/out-of-order handling; long-pause/reset behavior; and window invalidation after lost samples.
4. **Timing/windows:** monotonic clock origin, 500/100/5/200-ms behavior, partial trailing windows, and how feature history resets across app/runtime boundaries.
5. **Packaging:** stable import/package path and version compatibility with both ML training and the desktop application.

The current offline extractor sorts nonmonotonic batch timestamps and permits duplicate timestamps. A streaming producer should not silently copy that behavior: it needs strict event order and explicit invalid-window results for duplicates, gaps, coalescing or state uncertainty unless the owners approve another policy.

## Required completion gate

Before connecting features to `AsyncInferenceService`:

1. Resolve the coordinate, event, button, time, coalescing and reset decisions above.
2. Provide a shared versioned API and synthetic/non-sensitive raw-event fixtures covering all four interactions, idle/zero path, click/drag state, duplicate/order errors, event loss, irregular time, negative coordinates and scale changes.
3. Test the exact module import in the desktop runtime environment and compare feature names and all 46 values against the ML reference under an approved tolerance, including NaN/zero-path behavior.
4. Verify queue overload invalidates affected windows and no window crosses a trial/condition/reset boundary.
5. Use only an independently approved model bundle and existing fail-closed artifact/inference checks. This handoff does not approve a model or change provenance status.
6. Measure target-Windows feature and inference latency and verify fallback without actual cursor-output calls in parity tests; native end-to-end cursor validation remains a separate gate.

Until those gates pass, the current desktop filter may run without ML using its existing context fallback. This document is a proposal for the future boundary, not evidence of live inference or feature compatibility.
