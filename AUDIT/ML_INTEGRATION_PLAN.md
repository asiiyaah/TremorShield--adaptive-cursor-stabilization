# ML Integration Plan

Status date: 2026-12-16  
Target: integrate approved, reproducible mouse-intent inference into the Phase 06 context pipeline and Phase 07 desktop application.  
Current status: **blocked on ML handoff evidence, coordinate compatibility, and an approved model bundle**. The integration branch contains interfaces and artifact gates, not a production live inference path.

## Objective and boundaries

Build a bounded, asynchronous pipeline that converts ordered desktop input events into the repository's canonical 46-feature windows, runs an approved intent model, validates and expires predictions, and supplies eligible context to the existing context policy. Filtering must remain safe and usable without ML. Startup remains OFF. No model download, inference, native hook, or cursor output should occur implicitly.

The application must not claim a production model is available merely because joblib files exist. Three artifacts are tracked; an additional 219 MB Random Forest file exists locally but is ignored and untracked. No supplied artifact has verified provenance and independent release approval. Do not load or commit the local file. Research efficacy, user benefit, and clinical claims require separate evidence and are outside this software integration plan.

## What the ML teammate must provide

Provide an immutable, reviewable handoff containing:

1. **Dataset and lineage:** exact source archive/revision, permitted-use and consent status, dataset hashes, label-generation rules, exclusions, train/validation/test split identities, leakage controls, and reproducible preprocessing/windowing configuration. The corrected dataset and training-run paths cited by older documents are absent from this checkout; do not assume they can be reconstructed from derived tables.
2. **Feature contract:** the canonical ordered feature list from `05_ML_MODELS/models/feature_columns.json` (46 columns), schema version, dtypes, units, missing-value behavior, window boundaries, stride, minimum event/span rules, and a versioned preprocessing implementation. Current source/schema settings are 500 ms window, 100 ms stride, at least 5 events, and at least 200 ms observed span. Confirm these values against the delivered artifact rather than silently changing them.
3. **Coordinate and event contract:** define coordinate origin, units, axis direction, screen/viewport dimensions, normalization, DPI awareness, virtual-desktop behavior, and treatment of negative origins. Define event timestamps, move/click/double-click/press/release/drag semantics, button identity, injected-event handling, resets and gaps. Supply golden raw event windows and expected feature vectors from the canonical extractor. Browser client coordinates normalized by viewport dimensions are not interchangeable with signed Windows desktop pixel coordinates.
4. **Model bundle:** immutable model files plus a signed or otherwise trusted provenance manifest containing model ID/version, framework/runtime versions, schema hash, feature ordering, label mapping, training-data lineage, preprocessing version, artifact hashes, and approval status. Include license and redistribution terms for any Hugging Face source. Identify the immutable repository revision and exact files; do not rely on a mutable branch or tag.
5. **Prediction semantics:** exact class labels and order, probability meaning and calibration status, confidence thresholds if justified, expected inference cadence/latency, prediction identifiers, monotonic timestamps, expiry/freshness limits, and behavior for malformed, late, duplicate, or out-of-order results.
6. **Acceptance evidence:** reproducible training/evaluation commands, metrics with split and class detail, calibration/robustness results, known limitations, artifact checksums, and test vectors. Evidence must distinguish researcher attestation from independently inspectable files.

## Existing interfaces and compatibility

- Canonical feature ordering is `05_ML_MODELS/models/feature_columns.json`; schema, windowing, training, and inference checks enforce it.
- `05_ML_MODELS/common/windowing.py` is the reference windowing implementation. The desktop builder must reuse it or prove exact feature parity; do not duplicate formulas independently.
- Browser collection records `clientX/clientY` with viewport dimensions. The cleaning pipeline normalizes positions and derives movement features on normalized coordinates. The Windows hook emits signed desktop pixel coordinates. Position spreads, ranges, paths, displacement, axes, velocity, and acceleration are scale-sensitive; absolute coordinates also depend on origin.
- Phase 06 context labels are `Navigation`, `Clicking`, `Dragging`, and `Idle`. The context pipeline already handles freshness, duplicates, fallback, hysteresis, bounded updates, and gradual parameter changes. The core must continue to work without importing ML dependencies.
- Phase 07 includes a model manager, asynchronous inference abstractions, and prediction adapters, but the current runtime factory still supplies `ScriptedContextProvider(())`. There is no live feature-window builder or end-to-end mouse-sample → feature → inference → context wiring.
- The artifact loader fails closed without approved manifest/schema/hash/runtime information. Preserve this gate. Hugging Face downloads must use an explicit immutable revision, verify the manifest and checksums before loading, and fail closed on unavailable network, revision drift, unsupported format, or validation errors. Do not load an untrusted production model.
- The desktop `ModelManager` can download files from a pinned 40-character Hugging Face revision, verify configured SHA-256 values, validate and reuse an offline cache, and require an explicit `allow_download` choice. The desktop contracts do not verify a cryptographic signature or authenticate where the configured digests came from; no approved deployment configuration is currently wired. Treat configured digests as trusted only after the release-authentication mechanism is defined and reviewed.
- The desktop `InferenceBackend` is a protocol with no concrete production scikit-learn/joblib adapter in the app. Phase 05's `load_approved_model` and the desktop model manager are not connected by current runtime code. The root lock pins Python 3.12, NumPy 2.4.6, scikit-learn 1.6.1 and joblib 1.6.0, but artifact compatibility has not been demonstrated by loading an approved bundle.
- Offline metadata uses lowercase class strings in `training_metadata.json`; `ml_schema.json` and the desktop schema use title-case labels, and the Phase 06 adapter normalizes supported names. Freeze the label mapping in the delivered manifest and golden tests. `InferencePrediction` carries label and timing/version fields but has no probability or confidence field; probability calibration and task-confidence semantics are not established.
- No feature-window builder consumes desktop samples. The UI has settings/diagnostics views, but current desktop runtime does not connect them to an approved model workflow or model status. No real model latency, CPU, or memory measurement exists.

## Implementation phases

### Phase 0 — Handoff and contract

**Dependency:** ML teammate supplies the complete package above.  
**Work:** review provenance and approval, freeze labels/schema/window configuration, define coordinate transform and prediction timing. Record the chosen versions in the schema/ML integration contract.  
**Acceptance:** approved immutable bundle exists; its manifest and hashes verify; feature order, labels, coordinates, window behavior, probability semantics, freshness, and fallback are unambiguous. Golden vectors agree across ML and desktop implementations.

### Phase 1 — Desktop feature-window builder

**Dependency:** Phase 0 contract.  
**Work:** implement bounded buffering of timestamped desktop samples, ordered windows, coordinate metadata/transform, gap and reset handling, button state, invalid samples, and overload behavior. Run extraction off the hook thread and reuse the canonical windowing/extraction code.  
**Acceptance:** exact feature parity on golden vectors; tests cover boundaries, stride, minimum span/count, missing/gapped samples, resets, coordinate scaling/origin, ordering, overload, and shutdown. The input hook never blocks on feature generation or inference.

### Phase 2 — Verified model acquisition and loading

**Dependency:** approved Phase 0 artifact.  
**Work:** support local verified bundles first. If Hugging Face is required, fetch only the pinned repository revision and allowlisted files into a bounded cache; verify provenance, schema, hashes, runtime compatibility, and approval before deserialization. Do not perform downloads at startup. Define cache deletion/update behavior and offline errors.  
**Acceptance:** valid approved bundle loads through the concrete production adapter; missing, modified, unapproved, incompatible, or unavailable bundles fail closed with actionable diagnostics; release metadata authenticity and artifact hashes are verified before deserialization; offline cache behavior is documented. Tests use fixtures and do not activate native cursor output. Record measured load/inference latency and resource use only after an approved artifact is available.

### Phase 3 — Asynchronous inference and context wiring

**Dependency:** Phases 1 and 2.  
**Work:** connect the builder to the model manager/inference worker and prediction adapter. Attach sequence IDs and monotonic timestamps. Validate class, probability shape/range, schema/model version, duplicates, ordering, and expiry. Feed only eligible predictions to the existing context policy. Keep filtering independent of model availability and preserve safe fallback.  
**Acceptance:** end-to-end tests cover event/button semantics, golden feature parity, valid/stale/malformed/duplicate/late/out-of-order results, load failure, worker shutdown, model update failure, deterministic fallback, bounded queues, and no hook-thread blocking. Define probability/confidence semantics or explicitly keep them out of the context interface. Add UI for explicit setup, model status, offline state, and errors. Startup remains OFF and ML is opt-in.

### Phase 4 — Passive Windows and coordinate verification

**Dependency:** Phases 1–3; supported interactive Windows environment.  
**Work:** first verify passive hook lifecycle, timestamps, DPI awareness, virtual-desktop origins, and transformed features without cursor output. Review the safety boundary separately before any controlled output experiment. Test supported display topologies and document unsupported cases.  
**Acceptance:** passive native evidence matches contract and golden-vector tolerances; cleanup, bypass, and fault behavior are recorded. Cursor output remains disabled unless separately approved and controlled.

### Phase 5 — Packaging, accessibility, and release gate

**Dependency:** prior phases and release review.  
**Work:** build with the shared pinned Python 3.12 lock, validate model cache and offline behavior, then test install/upgrade/uninstall on a clean supported Windows machine. Review accessibility, diagnostics/privacy, data retention/deletion, signing, and failure recovery.  
**Acceptance:** reproducible build and lifecycle evidence; no implicit startup, inference, download, or cursor activation; support and security limitations documented; any user-efficacy claim backed by an approved study protocol and evidence.

## Blockers and independent work

**Blocked:** production inference, desktop feature parity, live ML-to-context operation, research efficacy, and any cursor-output release decision. These depend on the ML handoff, coordinate contract, approved artifact, and required platform evidence.

**Can proceed independently:** portable tests and deterministic replay, contract review, diagnostics, UI accessibility requirements, and a packaging build-only exercise. A build does not establish installer lifecycle or production readiness.

## Acceptance summary

The integration is ready for controlled release only when the approved bundle and lineage are reviewable; canonical 46-feature vectors match on agreed coordinates; inference is bounded, asynchronous, validated, and expires stale results; fallback works without ML; startup remains OFF; and native/deployment evidence is recorded for the supported environment. No phase may weaken tests or infer approval from the mere presence of model files.
