# Developer handover

## Scope and starting point

TREMORSHIELD is a Windows cursor-stabilization research prototype intended to explore interaction support for people with hand tremor. Adaptive Kalman stabilization runs independently of optional experimental Random Forest context assistance. Clinical effectiveness and production readiness remain unverified.

The tray application, global input, guarded cursor output, shortcuts, emergency bypass, context-driven parameter policy and standalone one-directory build tooling are implemented. The model and live feature pipeline have been exercised in supervised development sessions. Extended reliability, accessibility effectiveness and cross-device validation remain open. The standalone prototype is not a supported installer.

## Get started

Follow the [developer setup guide](../07_DESKTOP_APPLICATION/DEVELOPER_SETUP.md) for clone, Python 3.12.10 x64 environment, dependencies, launch, tests and build commands. Clean-machine installation remains unverified. From the repository root run

~~~powershell
git status --short --branch
.\scripts\setup.ps1
.\.venv\Scripts\python.exe -B -m pip check
.\scripts\run_desktop.ps1
~~~

Startup defaults to stabilization and ML OFF. Enable Balanced stabilization first. Ctrl+Alt+S enables and Ctrl+Alt+D disables stabilization. Use Emergency bypass if control is unexpected. Enable experimental ML in settings and restart stabilization to apply it. The ML Assistance page distinguishes loading, prediction, confirmed context and fallback. Close to the tray or use tray Exit to stop workers. Logs and settings live under %APPDATA%\TREMORSHIELD, with the application log under logs\tremorshield.log.

## Architecture and repository map

The [architecture guide](ARCHITECTURE.md) describes data and runtime paths. The [schema contract](DATA_AND_ML_SCHEMA_CONTRACT.md) and [ML integration contract](ML_INTEGRATION_CONTRACT.md) explain feature and inference boundaries.

| Area | Implementation and ownership |
| --- | --- |
| 01_DATA_COLLECTION | Browser collector and FastAPI WebSocket service. Change capture here with consent and event-contract review. |
| 02_DATA_CLEANING | Cleaning scripts and derived kinematics. Preserve participant separation and source lineage. |
| 03_SYNTHETIC_TREMOR_GENERATION | Synthetic perturbation pipeline. Generated outputs require separate storage. |
| 04_DATA_VALIDATION | Signal and spatial validation scripts and reference comparisons. |
| 05_ML_MODELS | common/windowing.py, feature_extraction.py, schema.py and training.py implement the offline contract. scripts contains training and evaluation entry points. |
| 06_ADAPTIVE_KALMAN_FILTER | src/tremorshield_filter contains filters, pipeline and bounded context policy. windows_io contains the hook, bounded worker, display geometry, guarded output and shortcuts. |
| 07_DESKTOP_APPLICATION | src/tremorshield_desktop/application.py owns UI and lifecycle. runtime_factory.py connects the filter and bridge. services/live_features.py extracts causal windows, inference_service.py schedules background inference, sklearn_backend.py loads the verified model and prediction_adapter.py enforces freshness and labels. |
| Packaging and scripts | 07_DESKTOP_APPLICATION/packaging contains the PyInstaller spec and future installer definition. scripts/setup.ps1, run_desktop.ps1, run_portable_tests.ps1 and build_desktop.ps1 are the supported entry points. |
| AUDIT and docs | Audit evidence, contracts, decisions and historical research records. Read the latest status sections before interpreting older phase notes. |

Physical input is separated from injected events. Runtime coordinate validation and display-aware output protect the cursor path. The processing guard uses a 25 ms limit and can enter bypass. The ML bridge uses the training feature extraction, delivers predictions asynchronously and requires three distinct predictions within a 500 ms freshness window. Accepted contexts select bounded base Q/R values. The filter retains residual adaptation. Missing, stale or rejected predictions fall back to independent stabilization. Do not block the hook on inference.

## External artifacts and access

Only obtain materials you are authorized to use. The public source excludes participant data, generated datasets, trained models and builds. No private links belong in Git.

- 01_RESTRICTED_RESEARCH_DATA — [RESEARCH_DRIVE_LINK_PENDING]. Research owners supply approved inputs and private manifests. Restore files to the repository-relative paths in the private manifest. Examples include 02_DATA_CLEANING/data/raw/ and 03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv. The approved final evaluation inputs live under 05_ML_MODELS/data/windows/actual_final_windows/ and 05_ML_MODELS/runs/actual_final_windows_4model_actualFinalML/. Obtain provenance and consent records separately. Some historical inputs and lineage remain unverified.
- 02_DEVELOPER_ARTIFACTS — [APPROVED_MODEL_DRIVE_LINK_PENDING]. Authorized developers may obtain the approved model and checksum instructions. Restore the approved model as described below. Public schemas remain in 05_ML_MODELS/models/.
- 03_APPLICATION_BUILDS — [BUILD_DRIVE_LINK_PENDING]. Contains the existing standalone distribution. Keep the complete application directory and its _internal folder together. Confirm build provenance and sharing rights before distribution.

Desktop development and basic stabilization do not require participant data. Model inference requires the approved model and pinned environment. Full evaluation requires separately authorized exact inputs and run records, including random_forest_task_predictions.csv from the matching run. Follow docs/EXTERNAL_ARTIFACTS.md and the private restoration manifest. Do not substitute historical files or commit restored artifacts.

## Approved model

Identifier actual_final_windows_4model_actualFinalML. Filename random_forest.joblib. Size 221854034 bytes. SHA-256 072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8. Install at 05_ML_MODELS/models/random_forest/random_forest.joblib. Use the size/hash-checked copy procedure in the setup guide. Joblib loading can execute code. Verify the trusted origin independently of the hash.

The exact 46-feature order is in 05_ML_MODELS/models/feature_columns.json and the versioned contract in ml_schema.json. Input order must match services/ml_contract.py. The fitted pipeline supplies preprocessing. Classes are Navigation, Clicking, Dragging and Idle, normalized to lowercase internally. Recorded held-out accuracy is 0.9498, balanced accuracy 0.9310 and macro F1 0.9426. These results do not measure clinical benefit or guarantee live desktop accuracy.

Use the setup guide's packaging_model_check source command for a synthetic prediction without mouse I/O. Full evaluation requires authorized exact held-out files and run records. Run scripts/validate_final_random_forest.py with the pinned environment only after verifying provenance. Neither check retrains the model.

## Evidence and limitations

The approved model reproduced the saved 54,542 held-out predictions in the cleanup lab. The root suite has a pre-existing KNN pipeline-order assertion failure, reproduced against the original source. Desktop tests normally skip four opt-in real-model tests. The standalone smoke and embedded-model checks passed on the existing local build, without rebuilding or exercising native cursor control. These checks do not establish clean-machine compatibility.

Supervised native observations reported smooth controllable Balanced movement, working clicks and dragging, and actual context-driven Q/R selection. One ML-enabled session estimated 81.20% steady-state active assistance, with 40 invalid raw positions recorded. Earlier sessions had processing-delay bypasses, particularly during stronger simulated movement. Prediction expiry and fallback remain possible. Extended reliability, high-intensity movement, cross-device behavior, quantitative effectiveness and clinical outcomes remain unverified. Manual simulation is not clinical validation.

## Testing responsibilities

Status V means limited evidence exists, P means pending and R means repeat or extend. Record Windows build, device, DPI, settings and session duration for each native run. Use a desktop without unsaved work and keep bypass available. Store sensitive input traces in restricted storage. Dependency N means ordinary supervised development, M requires the approved model, H requires research or ethical approval.

| Objective | Procedure | Acceptance | Module | Status | Evidence | Dependency |
| --- | --- | --- | --- | --- | --- | --- |
| Normal navigation | Move slowly and rapidly with ML off | Direction and control remain natural | windows_io | V | Session and bypass counts | N |
| Clicks | Single-click test controls | One registration per click | windows_io | V | Registration counts | N |
| Double-clicks | Open and close a test item | Correct recognition | windows_io | V | Success count | N |
| Dragging | Drag and release a test window | No stuck button or jump | windows_io | V | Task outcomes | N |
| Idle | Leave mouse still | No unintended output | filters | R | Idle duration and drift | N |
| Profiles | Repeat across smoothing profiles | Controllable movement | policy.py | P | Profile and outcomes | N |
| ML comparison | Repeat with ML on and off | Safe fallback and accepted contexts | runtime_factory.py | R | Context and Q/R trace | M |
| Rapid transitions | Alternate move, click and drag | Fresh confirmed contexts or fallback | live_context.py | R | Ages and transitions | M |
| Mouse devices | Repeat with different sensitivity and hardware | Controllable movement | windows_io | P | Device and settings | N |
| DPI and resolution | Test scaling and screen edges | Valid hotspot and accessible controls | display geometry | P | Geometry and failures | N |
| Multiple monitors | Test negative origins and gaps | No output outside real monitors | display geometry | P | Layout and trace | N |
| Lifecycle | Start, stop and restart | Workers stop and no stale policy | application.py | R | Logs and worker status | N |
| Tray and shortcuts | Minimize, restore, enable and disable | Correct state and no duplicate hooks | application.py | R | State transitions | N |
| Emergency bypass | Trigger bypass on test desktop | Output stops promptly | windows_io/runtime.py | R | Stop and recovery log | N |
| Missing model | Start without the model | ML unavailable, basic stabilization works | sklearn_backend.py | R | Status and fallback | N |
| Incompatible model | Use a non-loaded invalid fixture | Rejected before deserialization | local_model.py | R | Rejection result | N |
| Failure recovery | Mock output and worker faults | Guarded bypass or fallback | runtime.py | R | Regression result | N |
| CPU and memory | Observe a timed session | Record bounded resource use | inference_service.py | P | CPU and working set | M |
| Inference latency | Run approved model check and session | Record age, latency and expiry | inference_service.py | R | Percentiles and fallback | M |
| Processing latency | Use safe instrumentation | Preserve 25 ms guard and report spikes | runtime.py | R | Stage timings and bypasses | N |
| Long duration | Supervise extended sessions | No unsafe drift or resource growth | runtime.py | P | Duration and counters | M |
| Clean installation | Install lock on clean Windows | pip check and startup succeed | setup.ps1 | P | Versions and logs | N |
| Standalone portability | Run full build on another Windows machine | Startup and model check succeed | packaging | P | OS, hash and smoke results | M |
| Quantitative benefit | Design controlled baseline comparison | Report accuracy and unintended motion | filters/comparison.py | P | Protocol and aggregates | H |
| Usability | Observe authorized users with consent | Record task success and accessibility feedback | desktop UI | P | Approved study summary | H |
| Tremor-user research | Obtain ethical approval and protocol first | Report outcomes and limitations | research workflow | P | Approved de-identified evidence | H |

## Prioritized development backlog

1. Extend Windows safety, long-duration, device and mixed-DPI testing. Resolve the root test mismatch and investigate measured bypass incidents without weakening guards.
2. Measure live context availability, inference latency and resource use across devices. Optimize only after measurement and preserve feature and Q/R semantics.
3. Refine accessibility and interaction UX with approved usability feedback, including tremor-aware clicking and dragging.
4. Validate clean-machine builds and establish versioned release checks. Develop the installer wizard, onboarding and uninstall with separate optional model import, integrity and compatibility verification.
5. Design optional online download, update and rollback policy, signed releases, user documentation and a download portal. Obtain model and build redistribution rights before publishing.
6. Plan quantitative and real-world evaluation with the research owner and appropriate ethical approval.

## Known issues and development rules

The KNN contract test expects no scaler while the existing factory returns a scaler. The original source reproduces the failure. Clean environment installation remains unverified after a prior network interruption. Native processing-delay bypasses and ML expiry have occurred. Historical data lineage and redistribution permission remain unverified. Existing build smoke tests do not establish multi-device or clinical readiness.

Create a feature branch from the current main after publication. Follow the Git workflow in the desktop setup guide. Inspect git status and git diff before staging. Run the root, filter and desktop suites using the setup guide. Keep private inputs and logs outside Git and check git check-ignore before restoring artifacts. Preserve the 46-feature order, preprocessing, labels and model hash together. Use mocked I/O for automated tests and supervised native testing with emergency bypass for cursor changes. Update the relevant contract and audit when behavior changes.

## Handover checklist

- [ ] Confirm repository and authorized artifact access.
- [ ] Install the pinned environment and run pip check.
- [ ] Restore the approved model if needed and verify its checksum.
- [ ] Launch with stabilization and ML initially OFF.
- [ ] Run the portable suites and review the known root failure and skips.
- [ ] Read architecture, contracts, audit evidence and the testing backlog.
- [ ] Agree on ownership of native validation, installer work and privacy approvals.
