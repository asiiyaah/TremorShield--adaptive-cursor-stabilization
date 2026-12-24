# TREMORSHIELD repository audit

## Scope and evidence

Source inspection at 7173a86 on integration/ml-adaptive-kalman. The working tree was initially clean. The branch tracks origin/integration/ml-adaptive-kalman with no local divergence against the cached tracking ref. A live ls-remote failed because GitHub was unreachable, so remote freshness remains unverified. Main is ten commits behind its cached upstream. No merge or pull was performed.

The ancestry retains the desktop and filter work from a64133d. Subsequent ML commits c0d6e3e, 3cab823, 997ac05, c1b91a5 and 7173a86 add scaled training, feature extraction, evidence and validation changes. The diff also includes Windows I/O, lifecycle and desktop changes. No duplicate live inference connection was found. Historical experiments and audit documents remain useful evidence.

## ML

PARTIALLY IMPLEMENTED — Offline feature extraction and training. The common windowing and feature_extraction modules implement causal button state, explicit timestamp units, ordered features and trial windows. Schema 1.0.0 has 46 features, 500 ms windows, 100 ms stride, at least 5 events and 200 ms observed duration. Labels are Navigation, Clicking, Dragging and Idle. Training includes median imputation and scaling for SVM; model-specific preprocessing must remain inside the fitted pipeline.

The actual_final_windows_4model_actualFinalML run manifest records these test results on 54,542 rows. Values are accuracy / macro precision / macro recall / macro F1.

| Model | Accuracy | Precision | Recall | F1 |
|---|---:|---:|---:|---:|
| Logistic regression | 0.9369 | 0.9415 | 0.9168 | 0.9274 |
| KNN | 0.8630 | 0.8387 | 0.8037 | 0.8136 |
| Linear SVM | 0.9391 | 0.9469 | 0.9135 | 0.9271 |
| Random forest | 0.9498 | 0.9575 | 0.9310 | 0.9426 |

These are recorded results, not a new evaluation. The manifest marks approval and provenance UNVERIFIED and the training tree dirty. Window overlap and participant/session separation require independent confirmation before treating the scores as generalization evidence. Inspect split identifiers and provenance, and evaluate on held-out participants and real desktop traces. Idle performance may reflect constructed examples.

IMPLEMENTED BUT UNVERIFIED — Local run contains joblib files for KNN (39,404,160 bytes), logistic regression (4,265) and SVM (5,605). The RF metrics exist but its joblib was absent from the inspected run directory. The manifest records Python 3.12.10, NumPy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1 and joblib 1.6.0. Repository pins differ for scikit-learn and numerical libraries. Verify compatibility before loading. Joblib is executable pickle data and requires an independently trusted digest and source.

BLOCKED — Release model selection, approval, immutable Hub revision, trusted hashes and a verified desktop-compatible environment are outstanding. Hub upload/download scripts and desktop model management exist; MODEL_DEPLOYMENT_CONFIG is None. No approved release is configured.

## Filtering and Windows

COMPLETE at source level — Standard Kalman, EMA and residual-based adaptive Kalman implementations exist under filters. Motion analysis and bounded Q/R policy support context profiles, speed adaptation, hysteresis and rate limiting. Calibration, personalization and profile serialization exist. Scripted contexts support replay and fallback.

PARTIALLY IMPLEMENTED — Strong-tremor behavior has residual adaptation and recorded/synthetic comparison infrastructure. Source changes and tests are evidence of mitigation, but no fresh physical strong-tremor validation was performed. The earlier mouse-output fault has fault latching, bypass, explicit recovery and lifecycle handling in windows_io/runtime.py, win32.py and desktop runtime_controller.py. Native output behavior remains IMPLEMENTED BUT UNVERIFIED on a real desktop. Do not infer resolution from mocks alone.

## Desktop

| Component | Status | Evidence and remaining work |
|---|---|---|
| Onboarding and model setup | PARTIALLY IMPLEMENTED | onboarding_widget and settings UI exist, actual model release missing |
| Overview and settings | COMPLETE | application, widgets, settings_widget and persistent settings |
| Calibration and profiles | PARTIALLY IMPLEMENTED | capture, profile services and widgets exist; real capture validation pending |
| Diagnostics and tray | COMPLETE | diagnostics_widget and tray implement status and actions |
| Global shortcuts | IMPLEMENTED BUT UNVERIFIED | Ctrl+Alt+S enables and Ctrl+Alt+D disables through Windows hotkey handling; native registration requires verification |
| Desktop-wide stabilization | IMPLEMENTED BUT UNVERIFIED | runtime_factory builds Win32 I/O and filter; physical input/output not exercised |
| Startup and shutdown | PARTIALLY IMPLEMENTED | explicit lifecycle and safe bypass with output recovery latch; native shutdown requires validation |
| Packaging | PARTIALLY IMPLEMENTED | PyInstaller spec and Inno Setup script exist; EXE and installer are present, dated December 16 and 14 respectively. Their correspondence to current source is unverified |

## Repository consistency

A shared .venv and requirements/all.txt, per-component requirements and a lock file exist. Use Python 3.12 and the documented setup scripts. pytest is absent in the current environment; tests use unittest. The model run dependency versions differ from requirements-lock.txt. Source imports use path helpers across phases, including frozen application handling. Validate clean installation and packaging dependency inclusion before release. Large datasets, outputs and model files may be ignored or unavailable in a fresh clone. Preserve the research evidence register and historical reports; older phase audits are historical snapshots, not current release approval.

## Verdict

ML is not release-ready for desktop integration. Desktop infrastructure is ready for connection work, with native validation outstanding. Live inference is not connected to desktop mouse events. Predictions do not control the production Kalman policy. The complete context-aware pipeline is not operational. The next step is to agree an approved model and feature parity contract, then connect and test the runtime path described in ML_INTEGRATION_PLAN.md.

## Phase 1 live feature pipeline

PARTIALLY IMPLEMENTED � An opt-in raw-event tap now feeds a bounded worker in
services/live_features.py. The desktop runtime accepts the sink through
create_default_runtime(raw_event_sink=worker). Extraction is outside the hook
and precedes the filter queue's movement coalescing. Injected events are
excluded. Activation, bypass, input ordering errors and queue overflow mark
discontinuities. The worker uses the shared ML window extractor and the
Phase 03 kinematic derivation. No model or filter formula changed.

The previous audit's 45-feature count was a counting error. The current
feature_columns.json, training_metadata.json, run manifest feature_order
and desktop constant all contain the same 46 names in the same order.
The historical handoff also describes 46. No separate authoritative
45-feature schema was found in the inspected files or feature-list history.

Simulated parity passed for 99 windows across navigation, clicking, dragging,
stationary input and rolling history. Maximum absolute difference across
finite corresponding values was 0.0, with matching NaNs. This comparison
uses an explicitly supplied viewport mapping and the same shared formulas.
It does not validate arbitrary Windows coordinates or native capture.

The browser training coordinates are clientX/clientY divided by viewport
width/height. The live adapter requires an explicit physical rectangle and
CSS dimensions. A desktop-wide mapping, mixed-DPI behavior, task-dependent
double-click semantics and synthetic idle rows remain unresolved. The
default application does not enable feature capture. Native Windows
validation and model approval remain outstanding.
