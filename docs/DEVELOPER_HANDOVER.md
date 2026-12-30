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

## Implementation status by phase

Status describes the checked-in implementation and recorded evidence, using
the current source tree. Implemented means a code path exists. Limited tests
and supervised sessions cannot establish continuous reliability or efficacy.

| Area | Status | Source and remaining verification |
| --- | --- | --- |
| Browser collection | Implemented, further testing | 01_DATA_COLLECTION/backend/main.py and frontend. Local FastAPI/WebSocket capture; validate consent, device and browser behavior before studies. |
| Collection methodology | Implemented, further validation | docs/DATA_COLLECTION_AND_PROVENANCE.md and docs/RESEARCH_EVIDENCE_REGISTER.md. Protocol and lineage limits apply; research-owner review remains necessary. |
| Cleaning and preprocessing | Implemented, further validation | 02_DATA_CLEANING/scripts/final_clean.py and phase audit. Verify participant separation, units and provenance on authorized inputs. |
| Synthetic tremor | Implemented, further validation | 03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py and src/pipeline.py. Outputs depend on authorized input and declared timestamp units. |
| Synthetic validation | Implemented, further validation | 04_DATA_VALIDATION/scripts/run_validation.py. Signal/spatial checks do not establish patient benefit. |
| Feature extraction and windows | Implemented | 05_ML_MODELS/common/windowing.py, feature_extraction.py and schema.py. Preserve ordered feature contract and causal live-window tests. |
| Training and evaluation | Implemented, research workflow | 05_ML_MODELS/scripts/train_models.py and evaluate_models.py. Requires exact authorized datasets for reproduction; do not train during ordinary setup. |
| Final Random Forest | Implemented, separately distributed | Approved identifier and checksum above. Recorded held-out reproduction exists; inference requires trusted local artifact and pinned environment. |
| Adaptive Kalman and EMA | Implemented, further validation | 06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/filters/. Mathematical behavior is retained; quantitative effectiveness remains open. |
| Windows capture and stabilization | Implemented, further native testing | windows_io/win32.py and runtime.py provide hooks, bounded processing and guarded output. Device, DPI and long-session coverage remain incomplete. |
| Live feature extraction | Implemented, further testing | 07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/live_features.py. Uses the shared 46-feature contract and causal windows. |
| Asynchronous inference and contexts | Experimental, limited native evidence | services/inference_service.py, sklearn_backend.py, prediction_adapter.py and live_context.py. Expiry and fallback remain possible. |
| ML and Kalman integration | Experimental, functionally demonstrated | runtime_factory.py and Phase 06 policy.py. Supervised sessions observed accepted contexts and Q/R selection; extended availability is unverified. |
| Desktop application | Implemented, further testing | application.py, settings_widget.py, tray.py and runtime_controller.py. Profiles and onboarding remain connected to the UI. |
| Safety and fallback | Implemented, further testing | windows_io/runtime.py, display_geometry.py and policy.py. Boundary protection, processing guard and independent fallback remain active. |
| Global shortcuts and emergency bypass | Implemented, limited native evidence | windows_io/win32.py and application.py. Repeat across devices and failure conditions before release. |
| Logging and diagnostics | Implemented, further testing | windows_io/motion_trace.py and services/context_diagnostics.py. Keep opt-in traces private and bounded. |
| Standalone executable | Prototype implemented | 07_DESKTOP_APPLICATION/packaging/TREMORSHIELD.spec and scripts/build_desktop.ps1. Existing smoke evidence is local; clean-machine portability remains pending. |
| External artifact restoration | Documented, manual | EXTERNAL_ARTIFACTS.md and the setup guide. Model is optional for basic stabilization. Separate installer/import/download workflows remain planned. |
| Installer and public portal | Future development | scripts/build_installer.ps1 and packaging/TREMORSHIELD.iss are prototype tooling. A validated core/optional-ML installer and portal remain pending. |

## Pending work and acceptance

All items below are future work. P1 means prioritize for a safer prototype,
P2 means before a supported release, and P3 means later or research-dependent.
Acceptance describes proposed outcomes. Agree on protocols before testing.

| Priority and status | Objective and relevant modules | Dependencies | Approach | Deliverable and acceptance |
| --- | --- | --- | --- | --- |
| P1 pending | Runtime reliability and stress, windows_io/runtime.py | Interactive Windows, safe test desktop | Run long sessions and controlled fault tests; examine guard events without relaxing thresholds | Session report with duration, counters and safe bypass/recovery outcomes |
| P1 pending | Context availability and latency, services/live_context.py and inference_service.py | Trusted model and locked environment | Measure age, expiry, Q/R selection and CPU across sessions; optimize only measured bottlenecks | Reproducible timing report and regression evidence for unchanged policy |
| P1 pending | Interaction transitions, prediction_adapter.py and policy.py | Approved model, native sessions | Exercise navigation, clicks, drags, idle and rapid transitions | Transition report with accepted contexts, fallback reasons and correct confirmation behavior |
| P1 pending | Multi-device geometry, display_geometry.py and windows_io/win32.py | Multiple Windows devices, monitors and DPI settings | Test edges, gaps, scaling and display changes under supervision | Geometry matrix showing valid hotspot output and safe failure handling |
| P1 pending | Click and drag usability, windows_io/runtime.py | Supervised test desktop | Measure registration and drag completion across movement conditions | Task results with failures, recovery and limitations recorded |
| P2 pending | Quantitative stabilization and responsiveness, filters/ and comparison.py | Approved datasets and evaluation protocol | Compare raw, EMA and Adaptive Kalman outputs across tremor characteristics | Reproducible accuracy, delay and unintended-motion measures with uncertainty |
| P2 pending | ML performance across devices, sklearn_backend.py and inference_service.py | Approved model, varied hardware | Measure inference latency, memory and fallback under load | Device-level results and evidence-based optimization plan |
| P2 pending | Accessibility and interface, settings_widget.py, onboarding_widget.py and application.py | Accessibility review and approved feedback | Evaluate keyboard access, legibility, settings and onboarding | Reviewed interaction changes with task completion and regression evidence |
| P2 pending | User-facing errors, model_widget.py and runtime_controller.py | Failure scenarios and UX review | Test missing/incompatible model and hook failures; clarify recovery guidance | Accessible status and safe recovery tests for each failure |
| P2 pending | Windows compatibility, runtime and packaging | Supported Windows machines | Test startup, tray, shortcuts, shutdown and native output across Windows builds | Compatibility matrix with explicit pass/fail and unsupported cases |
| P2 partial | Core installer, packaging/TREMORSHIELD.iss and scripts/build_installer.ps1 | Windows build tools, release ownership | Validate install paths, permissions, startup and removal | Clean-machine core install/uninstall test with basic stabilization available |
| P2 planned | Optional ML installation, services/local_model.py and installer | Trusted artifact, redistribution approval | Design offline import with hash and environment checks | Valid artifact accepted, invalid artifact rejected, basic mode remains usable |
| P2 pending | Clean-machine packaging, scripts/build_desktop.ps1 and spec | Fresh Windows machines, pinned wheels | Test standalone startup and model check from complete distribution | Versioned smoke results including Qt and numerical-library loading |
| P2 planned | Updates and removal, installer and startup.py | Release policy and installer | Define versioning, rollback and user-data retention | Tested upgrade/uninstall procedure without unintended data loss |
| P3 planned | Optional online model download, model_manager.py | Approved hosting, integrity and access policy | Design download progress, cancellation and verification | Tested offline fallback and verified download failure/success paths |
| P3 planned | Download portal, release documentation | Hosting and publication approvals | Prepare accessible release page and checksums | Reviewed portal with versioned trusted downloads and support links |
| P2 research pending | Intended-user evaluation and real tremor data, research pipeline and docs/RESEARCH_EVIDENCE_REGISTER.md | Ethics, consent, research owner and secure storage | Agree on protocol, accessibility measures and data handling before recruitment | Approved study report with limitations and controlled data access |
| P2 research pending | Research replication and limitations, phases 03–05 | Authorized exact inputs, run manifests and compatible environment | Reproduce approved runs and compare synthetic versus real conditions | Traceable evaluation records and explicit generalization limits |
| P2 pending | End-to-end release validation, tests/ and packaging | Resolved test baseline, clean machines and approved model | Run portable and supervised native suites; investigate failures | Versioned release checklist with known failures and rollback criteria |
| P2 pending | Release and user documentation, README.md and setup guide | Tested packaging and support ownership | Write accessible installation, safe-use and troubleshooting instructions | Reviewed user guide matching the actual release |
| P2 pending | Final deployment decision, AUDIT/PROJECT_AUDIT.md | All preceding evidence and owner approvals | Review unresolved safety, privacy, compatibility and usability risks | Recorded go/no-go decision with owners for residual risks |

## Implementation file review

No implementation files were removed. The following is a review list for
maintainers, including exact paths where removal might be considered.

- ml_feature_extraction_review.patch was removed from the current tree after
  confirming its diff matches historical commit 703b1dd (apart from console
  encoding). The implementation and tests are retained and have evolved.
  Historical audit references describe the original review; Git history
  retains the patch.
- requirements/desktop-environment-before.txt is a historical environment
  snapshot, not an installation entry point. Retain for provenance unless
  maintainers decide its evidence is redundant.
- 07_DESKTOP_APPLICATION/src/tremorshield_desktop/onboarding_widget.py and
  07_DESKTOP_APPLICATION/src/tremorshield_desktop/profiles_widget.py are
  imported by application.py. Retain them and their settings connections.
- 07_DESKTOP_APPLICATION/src/tremorshield_desktop/services/experimental_inference.py
  is shared by the live context integration and model observation UI. It is
  imported by live_context.py, model_widget.py and tests. Retain it.
- 06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/calibration_experiments.py
  and recorded_experiments.py in the same directory are research tools.
  Lack of a desktop import does not establish obsolescence. Retain for
  research. The package initializer exports them, and experiment entry points
  and tests reference them. Removing them would break those consumers.

Historical notebooks, validation scripts, comparisons, schemas and training
manifests remain research resources. Review their provenance and intended
use before proposing removal. Generated environments, caches, models and
builds belong outside Git. The current file tree and historical objects
have different retention and privacy considerations.
