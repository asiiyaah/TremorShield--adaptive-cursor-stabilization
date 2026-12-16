# Live ML Integration Implementation Checklist

Use this checklist only after reviewing `LIVE_ML_INTEGRATION_READINESS_AUDIT.md`. It is a dependency-ordered work plan; unchecked items are not evidence of completion.

## Phase A — Interface decisions (must finish before coding)

- [ ] Confirm the target interaction surface (training browser/task, TremorShield UI, or whole desktop).
- [ ] Approve coordinate space, origin, units, and mapping from Windows physical screen pixels to training viewport fractions.
- [ ] Specify required window/client origin and size, DPI/display-scale, browser zoom/device-pixel ratio, multi-monitor and negative-origin handling.
- [ ] Choose the ML event source and safe subscription point outside the hook callback and filtering worker.
- [ ] Define whether source movement events are raw or coalesced; expose sequence gaps, overflow, bypass, and stream resets to ML.
- [ ] Approve native left/right/middle button mapping to offline generic press/release, overlap behavior, and missing-release recovery.
- [ ] Define drag and double-click semantics; explicitly decide whether desktop double-click is emitted and by which rule.
- [ ] Define how Idle windows are emitted without mouse events; do not invent heartbeat samples until approved.
- [ ] Define timestamp clock domain, source/window sequence scope, equal/late timestamps, gaps, long pauses, partial/trailing windows, and reset boundaries.
- [ ] Specify how absolute monotonic source-window end time is preserved separately from trial-relative feature time.
- [ ] Agree pending-window replacement and prediction sequence linkage, expiry policy, and behavior for missing/stale results.
- [ ] Approve a numeric tolerance policy and NaN-mask comparison policy for all 46 features.
- [ ] Record decisions in a versioned ML/desktop contract and create synthetic, non-sensitive golden raw-event fixtures.

## Phase B — ML-owned live event adapter

- [ ] Implement an ML-owned adapter only against the approved event contract.
- [ ] Reuse approved event enrichment logic; do not duplicate or approximate the 46 formulas in desktop code.
- [ ] Preserve native source sequence, timestamp, button state, injected marker, and discontinuity/loss evidence.
- [ ] Reject unsupported or incomplete inputs explicitly; never fabricate coordinates, button state, or missing samples.
- [ ] Unit-test every native event kind, button transitions, coordinate conversion, duplicate/out-of-order events, event gaps, and injected-event policy.

## Phase C — Bounded streaming window builder

- [ ] Implement bounded history outside the hook callback and filter worker.
- [ ] Match the approved 500 ms width, 100 ms stride, 5-event minimum, and 200 ms observed-span rule unless a separately versioned decision changes it.
- [ ] Specify behavior for short trials, partial/trailing windows, no-motion intervals, large pauses, and equal timestamps.
- [ ] Reset and invalidate history at every approved stream/trial/session/reset/loss boundary.
- [ ] Preserve source monotonic `window_end_s` independently of the feature extractor's relative elapsed axis.
- [ ] Test bounded memory, overlapping windows, loss invalidation, sequence progression, and no cross-boundary windows.

## Phase D — Canonical feature extraction parity

- [ ] Reuse `05_ML_MODELS/common/feature_extraction.py` and the existing optimized offline calculation path.
- [ ] Keep schema version `1.0.0`, approved 46 feature formulas/order, and four classes unchanged unless separately approved/versioned.
- [ ] Run every approved raw-event fixture through both live and offline paths.
- [ ] Require exact feature names/order, integer counts, window acceptance, boundaries, and NaN locations.
- [ ] Compare finite float values using the jointly approved tolerance; record per-feature failures and environment.
- [ ] Verify negative/multi-monitor coordinates, zero distance, coalescing/loss, buttons, drag, click/double-click, and idle scenarios.
- [ ] Test import/packaging in the actual desktop Python/runtime environment.

## Phase E — Approved model and concrete backend

- [ ] Resolve upstream training dataset and model training provenance.
- [ ] Select an artifact through an explicit owner approval process; do not use the current `UNVERIFIED` experimental run by default.
- [ ] Supply immutable model version/revision, model and preprocessing artifacts, supported Python/runtime pins, and exact class-label mapping.
- [ ] Supply independently authenticated release metadata/trusted hashes for every downloaded file.
- [ ] Implement a concrete application `InferenceBackend` wrapper around the actual model API.
- [ ] Verify preprocessor inclusion/order, NaN handling, feature order, class strings, `load/predict/close`, and thread safety using the approved artifact.
- [ ] Do not add confidence thresholds or probability behavior until model output semantics are reviewed.

## Phase F — Desktop runtime adapter and wiring (desktop-owner work)

- [ ] Construct the configured `ModelManager`, concrete backend, `AsyncInferenceService`, and `PredictionAdapter` through an explicit application lifecycle.
- [ ] Provide a safe ML event stream without changing hook, queue, filter, cursor output, or fail-open behavior.
- [ ] Submit only complete, valid windows asynchronously; never run feature extraction or inference in the hook callback or filter worker.
- [ ] Connect `PredictionAdapter` as a `ContextProvider` only through an approved runtime composition point.
- [ ] Define model startup/shutdown, offline cache, download failure, worker timeout, pending replacement, and service reset behavior.
- [ ] Verify no-current-prediction and every invalid/stale/wrong-version result preserve existing safe fallback.

## Phase G — Joint end-to-end validation

- [ ] Run synthetic event-to-feature parity tests on Windows against approved fixtures.
- [ ] Load and run the real approved model bundle; verify exact model/schema versions and preprocessing.
- [ ] Measure cold/warm load, feature production, inference p50/p95/p99 and worst latency, memory, and CPU on supported hardware.
- [ ] Exercise slow backend, exceptions, cancellation, shutdown, overflow, coalescing, lost events, stale predictions, wrong labels, and wrong schema.
- [ ] Verify event capture and cursor processing remain nonblocking and existing bypass/fail-open behavior is unchanged.
- [ ] Separately complete any native cursor-output safety validation; model parity alone does not establish cursor safety.
- [ ] Preserve evidence, hashes, environment, test outcomes, and remaining limitations in the integration release record.
- [ ] Keep model approval/provenance `UNVERIFIED` until the independent evidence and owner approval process is complete.
