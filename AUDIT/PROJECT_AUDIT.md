# TREMORSHIELD repository audit

## Final sanitized handover verification

The sanitized checkout preserves the desktop, filter, research source and feature schema. Participant-level data, generated artifacts, trained models and application builds are supplied separately. The original repository and its ignored artifacts remain intact. No remote push or build was performed.

The filter suite passed 157 tests. The desktop suite ran 157 tests with four opt-in skips and no failures. The four opt-in real-model modules passed 6, 10, 4 and 6 tests. The root suite ran 37 tests with one pre-existing KNN pipeline-order failure, independently reproduced from the original source. The installed environment passed pip check.

The approved Random Forest matched the expected size and SHA-256. Full held-out evaluation matched all 54,542 saved predictions. Accuracy was 0.9497635, balanced accuracy 0.9309920 and macro F1 0.9425874. The existing standalone build passed offscreen startup and embedded-model checks. No native cursor injection or executable rebuild was performed.

The original Git recovery bundle was verified and the external snapshot rechecked 1,495 unique files. The local upload preparation had 1,882 verified unique artifacts. Google Drive downloads and redistribution permission remain unverified. Do not publish until the responsible owners approve the migration. The public repository must exclude restricted history as well as current files.

Historical verification found no unexpected forbidden paths, no tracked model or build binaries, and only 16 reviewed small aggregate CSV versions. The approved model and evaluation inputs are required only for authorized ML work. See the [developer handover](../docs/DEVELOPER_HANDOVER.md) for testing responsibilities and the [external artifact guide](../docs/EXTERNAL_ARTIFACTS.md) for restoration. Existing phase notes below retain their historical scope.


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

PARTIALLY IMPLEMENTED — An opt-in raw-event tap now feeds a bounded worker in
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

## Phase 2 coordinate and event compatibility

PARTIALLY IMPLEMENTED — Coordinate comparisons, a passive diagnostic and focused
compatibility tests are available. Production mapping is BLOCKED pending owner
approval and representative desktop validation. The existing filter, Q/R
policy, EMA, schema and default runtime remain unchanged.

The collector uses clientX/clientY and records window.innerWidth/innerHeight
per event. Its resize handler updates the canvas dimensions. No devicePixelRatio
or screenX/screenY conversion appears in the collector. Cleaning divides x by
screen_width and y by screen_height. Synthetic generation preserves these
fractions and converts tremor amplitude using the recorded dimensions. Feature
extraction uses normalized observed coordinates and their derivatives.

The historical processed train/test CSV headers available in this checkout
contain 37 of the current 46 feature names and omit the nine held-button
features. They cannot establish current raw-event parity. The original
combined/raw files and current window CSVs named in the local dataset manifest
were absent at the inspected paths. The current run manifest and schema provide
the feature order, and source establishes the transformation. Historical
provenance remains unverified.

The collector records press and release with button identity. It adds a
double_click row after a press only for the double_click task, using a
400 ms / 15 CSS-pixel heuristic. The feature code reduces button transitions
to one held bit. The idle reconstruction script adds stationary rows at 10 ms
intervals with missing event/button fields through the known 30-second task.
Those rows count toward n_events but do not count as moves. Windows emits
mouse messages on input changes and supplies no equivalent idle heartbeat.
The safe fallback is to emit no vector when real samples cannot satisfy the
window requirements. No stationary or movement rows are fabricated.

The diagnostic's Windows click observer uses the system double-click time
and rectangle as a candidate classifier, with same-button and completed-click
checks and drag interruption. It does not add training events to live vectors.
Windows double-click messages depend on the receiving window class and target,
which a global hook cannot reproduce. Keep the Phase 1 browser heuristic off
for desktop experiments until the ML owner approves event semantics.

## Candidate coordinate policies

| Policy | Compatibility and tradeoffs |
|---|---|
| Primary/full-screen | Fractions change with resolution and aspect ratio. Secondary monitors can lie outside the frame. Simple calculation, poor system-wide coverage. |
| Virtual desktop | Signed physical origin and bounding dimensions cover the desktop. Stable across monitor crossings for a fixed topology, but gaps and display changes matter. Fractions differ from viewport fractions and from each other across layouts. Low overhead. |
| Per-monitor | Handles each display's bounds and orientation. Fractions jump at boundaries; reset windows when changing monitor. Mixed DPI and unequal aspect ratios change feature distributions. |
| Active client area | Closest candidate to a browser viewport if the actual content rectangle and zoom are known. A Windows client rectangle may include browser chrome. Resizes, minimization, occlusion and focus changes require invalidation. More queries and no universal content rectangle. |
| Physical pixels | Available to the PMv2 hook, but displacement and speed have different units and resolution dependence from training. Unsuitable for the current model without validation and a different training contract. |
| DPI-aware logical | Per-monitor logical fractions equal physical fractions within a consistently scaled monitor. Global logical coordinates across mixed DPI require explicit mapping. DPI alone cannot recover browser viewport dimensions or zoom. |

Recommend a controlled pilot of virtual-desktop physical fractions, subtracting
the signed origin and dividing each axis by its extent. Reject monitor gaps,
reset on topology or DPI changes and preserve raw filter coordinates. This is
an engineering candidate for system-wide continuity. It requires explicit
owner approval and representative feature-distribution and held-out desktop
evaluation before enabling inference. Per-monitor mapping is a comparison
candidate when boundary resets are acceptable. Active content rectangles
remain the closest training reference where a verified viewport is available.
No production policy is enabled by this phase.

The hook uses SetThreadDpiAwarenessContext PMv2 and fails if unavailable.
This does not establish process-wide DPI awareness. The passive diagnostic
reports process awareness separately, enumerates signed monitor bounds and
queries effective DPI via temporary invisible PMv2 windows. It refreshes
geometry every two seconds and resets experimental windows when geometry
changes. Mixed-DPI behavior, portrait displays, hot-plug and native hook
operation require manual Windows verification. Microsoft documents the
thread context and DPI behavior in
[the DPI awareness overview](https://learn.microsoft.com/en-us/windows/win32/hidpi/dpi-awareness-context)
and [GetDpiForWindow](https://learn.microsoft.com/en-us/windows/win32/api/winuser/nf-winuser-getdpiforwindow).
The [mouse input overview](https://learn.microsoft.com/en-us/windows/win32/inputdev/about-mouse-input)
describes double-click message restrictions.

## Passive Windows validation

Close TREMORSHIELD or leave stabilization off. In PowerShell from the repository
root run the following commands separately.

    .\.venv\Scripts\python.exe scripts\coordinate_diagnostic.py --seconds 30
    .\.venv\Scripts\python.exe scripts\coordinate_diagnostic.py --seconds 30 --events
    .\.venv\Scripts\python.exe scripts\coordinate_diagnostic.py --seconds 30 --vectors --mapping virtual

During each run move across displays, click once and twice, drag, hold still,
then hold a button while stationary. Repeat with different scaling and a
portrait monitor if available. Connect or disconnect a display during a run
and inspect geometry refresh and window resets. Compare virtual and monitor
mappings using separate runs. Ctrl+C stops the observer. The script installs
a passive mouse hook that always passes input through and creates no cursor
output. Raw coordinates and vectors appear only when explicitly requested;
they can reveal user activity, so avoid sharing logs without review.

Native interaction has not been performed. Capture the diagnostic results
and inspect dropped counts, DPI, bounds, timestamps and candidate clicks
before approving a mapping. Phase 3 model loading may be developed behind
the existing trust gates. Production inference remains blocked until mapping,
event policy, data provenance and real desktop evaluation are approved.

## Phase 2.1 experimental validation

VERIFIED — The branch was integration/ml-adaptive-kalman at d564b67 with a
clean working tree. No changes followed that commit at the start of this work.

SIMULATED — The exact Phase 2 client-versus-virtual fixture reproduces 28
changed features out of 46. The mapping applies x' = 0.25x + 0.43125 and
y' = (5/9)y + 5/54 to client fractions in that fixture. The unequal axis
scales explain the magnitude and angle changes. Counts and times remain
unchanged. No implementation error was found in this controlled comparison.

SIMULATED — Four layouts and four interaction sequences compare browser
client, primary screen, virtual desktop and per-monitor fractions. Virtual
mapping covers the simulated secondary displays continuously. Primary-only
mapping cannot cover the two secondary-display sequences. Per-monitor
mapping requires resets at monitor boundaries. Feature changes alone do not
measure classification accuracy.

UNVERIFIED — Native Windows geometry, DPI, timing, clicks, idle and feature
output require the user's passive diagnostic run. Multi-monitor validation is
pending if a second display is unavailable.

BLOCKED — Production mapping and inference remain disabled. Available local
logistic regression, KNN and SVM artifacts match their run-manifest hashes,
which mark approval and provenance UNVERIFIED. The random forest artifact
is missing. No model was deserialized. A manifest hash match does not confer
approval. See the integration plan for the pilot results and manual gate.

The experimental virtual mapping is suitable for further controlled
evaluation. It is mathematically defined for a known physical topology,
with gaps rejected and history reset when topology changes. It has not been
validated as a substitute for the training viewport. Native idle produces
no training-style 100 Hz stationary rows, and global click detection cannot
reproduce task-dependent browser double-click events.

## Phase 2.2 native diagnostic review

VERIFIED from the supplied native logs — The single display was 1366 x 768
at origin (0, 0), DPI 96, with per-monitor awareness and PMv2 hook enabled.
Windows reported a 500 ms double-click threshold and a 4 x 4 rectangle.
The geometry run's last periodic summary contained 1,098 events. The event
file contained 678 records, comprising 664 moves, 7 left presses and 7
releases, with 284 held moves and 2 double-click candidates. No timestamp
ordering violations occurred. All 678 virtual fractions matched the physical
bounds calculation exactly. Available periodic summaries reported zero drops.
The vector file contained 81 vectors with 46 canonical ordered features,
zero nonfinite values and durations of 0.202–0.498 s. Periodic summaries
are snapshots and can precede the final detailed records.

VERIFIED — All 81 vectors had zero double-click features. The native
ClickObserver counts approximate candidates separately from the feature
buffer. Native down/up events enter the buffer without a double-click row.
The browser collector adds a separate double_click row only in the
double-click task using its own time and distance thresholds. Window
eligibility alone does not explain the zeros. Forwarding native candidates
would introduce task-independent extra rows and alter feature counts.
A regression test confirms that a candidate can occur in an accepted
window while its press counts remain intact and double-click count stays zero.

VERIFIED by source review and a synthetic regression — Negative ages came
from sampling the monotonic clock before a blocking queue read. A later event
could therefore have a timestamp beyond the snapshot. The diagnostic now
samples after the read using the same clock. This affects diagnostic age
reporting; feature windows use event timestamps. The fix has not been
rechecked in a new native run. The supplied logs included ages down to
-0.043 s. No clamping was added.

VERIFIED — The vector end gap reached 2.8 s. The buffer requires real
events and rejects insufficient windows. Stationary holds do not create
movement samples. The vector log alone cannot identify the cause of every
gap or locate both candidates within accepted windows. Browser collection
can supply periodic stationary samples that the native hook does not emit.

VERIFIED for this single-monitor configuration — Approve virtual-desktop
normalization for experimental single-monitor evaluation. Training-domain
equivalence and classification accuracy remain UNVERIFIED. Native multi-monitor,
negative-origin and mixed-DPI configurations remain UNVERIFIED. Production
inference remains BLOCKED. See the integration plan for Phase 3 gates.

## Phase 3 model readiness and experimental inference

VERIFIED — Branch integration/ml-adaptive-kalman began at ffd812f with a
clean working tree. Recent ML changes include c1b91a5 (training outputs),
997ac05 (lineage documentation) and 3cab823 (remediation documentation).
Remote verification could not connect to github.com. No pull, merge or push
was performed.

### Local artifact inventory

The following hashes were computed from local bytes without deserialization.
All artifacts remain UNVERIFIED for approval. Reproduce with
`python scripts/inspect_model_inventory.py`.

| Local artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| `05_ML_MODELS/models/knn/knn.joblib` | 39,023,248 | `3f66f4e4cd978a65212959e1c76d8ebbd2f020dd8c65da98f66ff3d56407a316` |
| `05_ML_MODELS/models/logistic_regression/linear_regression_(logistic).joblib` | 4,281 | `b8658d8a50b06ce79dab797e715d3e6067dee93d51140f39d4db19bb179fc06b` |
| `05_ML_MODELS/models/random_forest/random_forest.joblib` | 219,421,010 | `493efeb421e786e3c6900f6aebcf25e0c971a0ec3e12f2e5754a2a03b07ad377` |
| `05_ML_MODELS/models/svm/svm.joblib` | 5,621 | `30148f432d990688ee2be892ef3a7dbe2523667b53ddfe44d1afb69090e87890` |
| `05_ML_MODELS/runs/actual_final_windows_4model_actualFinalML/knn.joblib` | 39,404,160 | `3356fa57920f91a048c882df2924aa797c0fd16416f50d1a7cdad3ef50f0727a` |
| `05_ML_MODELS/runs/actual_final_windows_4model_actualFinalML/logistic_regression.joblib` | 4,265 | `fb22c44ce5b8562d42b8769e0d5625a81809e0da01e317ccb7b8319698483870` |
| `05_ML_MODELS/runs/actual_final_windows_4model_actualFinalML/svm.joblib` | 5,605 | `680df8170f4e5f44278beea3b50f915220e645d43f55b2445f22b50ef11f21d8` |

The three files in the actual_final_windows_4model_actualFinalML run match
their manifest hashes and sizes. The run also records random_forest.joblib
(221,854,034 bytes, SHA-256
`072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8`)
but that file is absent from the run directory. The older models/ files
have different hashes. Their exact run identity, fitted preprocessing,
evaluation linkage and approval are unverified. The global legacy
training_metadata.json names Random Forest by macro F1 and lists the
same 46 columns, lowercase labels and NumPy 2.4.6 / scikit-learn 1.6.1.
This metadata does not bind those files to an approved run.

### Recorded latest run evaluation

| Model | Accuracy | Macro F1 | Probability support for expected estimator |
| --- | ---: | ---: | --- |
| Logistic Regression | 0.936929 | 0.927433 | Yes |
| KNN | 0.863005 | 0.813628 | Yes |
| LinearSVC | 0.939129 | 0.927096 | No |
| Random Forest | 0.949763 | 0.942587 | Yes |

The latest manifest reports 104,791 training rows, 54,542 test rows,
53/13 participants and zero participant overlap. These are recorded results
from the run, without independent rerunning or provenance approval. Its
source revision 747464f1b9c3c0b606f60e418259ec56ee7c9586 was dirty.
Random Forest leads the recorded macro F1 and accuracy and is the first
candidate for owner review if the matching artifact can be recovered.
Logistic Regression is a practical available alternative with slightly
higher macro F1 than SVM and probability output. SVM has slightly higher
accuracy and lacks native probabilities. No model is automatically selected.

The run manifest marks approval and provenance UNVERIFIED. It records
Python 3.12.10, NumPy 2.5.3, pandas 3.0.5, scikit-learn 1.9.1 and joblib
1.6.0. SciPy and threadpoolctl were not recorded. Local Python 3.12.16,
NumPy 2.4.6, pandas 3.1.2, scikit-learn 1.6.1, SciPy 1.18.1,
joblib 1.6.0 and threadpoolctl 3.8.0 differ materially. Scikit-learn
pickle compatibility across versions is unsupported. Preserve the shared
desktop environment. Use a separately validated pinned environment for
experiments, or request an owner-approved compatible export with verified
predictions. No environment changes or retraining were performed.

### Implementation and verification

Added sklearn_backend.py, experimental_inference.py, the passive
scripts/experimental_inference.py entry point, the inventory script and two
focused test modules. Updated the inference worker, ML contract and live
feature buffer for bounded observation, validation, timing and counters.
The default runtime and filter composition remain unchanged. The passive
entry point never starts cursor output. The model configuration remains
unset and no trained artifact was deserialized or downloaded.

Focused tests passed for backend mocks (3), observation (3), model
lifecycle and prediction integration (26), live features (7), and desktop
services (21). Three additional focused fallback/policy tests passed.
Tests use synthetic events, temporary fake artifact bytes and stubbed
joblib loading. Actual trained-model inference remains unverified.

## Desktop cleanup Phase A

### Dependency findings

Default stabilization constructs built-in filter parameters and runs without
calibration. Explicitly applied saved profiles supply personalized initial
uncertainty, base Q/R and policy settings through the existing Phase 06
profile API. That optional runtime path is preserved, including the off or
bypassed application guard and reset. Calibration capture used a separate
pass-through hook and worker, unrelated to the ML feature and inference
workers. No filter, adaptation, hook, ML schema or default behavior changed.

### Desktop inventory and disposition

| Component | Classification | Phase A disposition |
| --- | --- | --- |
| Overview, stabilization toggle, emergency bypass | Essential | Retained with clear state and recovery |
| Tray quick panel, menu, exit and global ON/OFF shortcuts | Essential | Retained; calibration entry removed |
| Mouse runtime, health timer, fault recovery and logging | Essential | Retained |
| Profiles page, refresh, load, apply, reset | Optional | Retained for existing personalized files |
| Calibration wizard, capture, task progress and recalibration | Unnecessary for default runtime | Removed from desktop |
| Settings startup, tray behavior, smoothing, notifications, save and defaults | Essential | Retained |
| Saved profile directory | Optional | Retained for existing profiles |
| Log detail, runtime metrics and technical overview indicators | Developer-only | Hidden from ordinary navigation and settings |
| About | Optional | Retained |
| First-launch welcome and model status | Optional | Retained for setup and future approved model installation |
| Model status and download infrastructure | Essential for future ML | Retained with release configuration unset |
| Live feature extraction, asynchronous inference and passive diagnostics | Developer-only | Retained independently of stabilization |
| Model installation future-update label | Incomplete | Removed redundant settings placeholder |
| Repeated overview health and ML indicators | Optional | Visible in developer mode only |

First-launch currently presents model availability information. Actual
installation controls remain unimplemented. The model manager retains
explicit download and cache support. No model was loaded or downloaded.

### Compatibility and remaining decisions

Legacy settings use the existing schema. Unknown calibration keys are ignored
and the saved profile directory remains supported. Existing profile files
are untouched. The desktop capture and wizard modules and their dedicated
tests were removed. The desktop profile service now handles existing files
only. Phase 06 calibration and personalization APIs remain intact.

Developer diagnostics can be enabled with
`TREMORSHIELD_DEV_DIAGNOSTICS=1` before startup. Further consolidation of
About and Profiles navigation, and a real approved-model installation flow,
require product decisions. Removing saved-profile support would discard
optional personalization and requires separate approval. Native tray and
shortcut behavior still needs target-machine validation.

### Navigation and controls

- Overview contains the runtime state, ON/OFF toggle, emergency bypass,
  saved-profile summary and navigation to Profiles. Technical indicators
  and Diagnostics appear in developer mode.
- The tray provides ON, OFF, bypass, Dashboard, Profiles, Settings, About
  and Exit. The quick panel provides toggle, bypass, Dashboard and Close.
  Ctrl+Alt+S and Ctrl+Alt+D retain the existing global shortcut behavior.
- Profiles provides refresh, load, apply and reset for existing files.
  Expired or invalid profiles cannot be applied. Applying never starts
  stabilization.
- Settings provides Windows sign-in startup, minimize to tray, smoothing
  preference, error notifications, profile folder, Save and Restore defaults.
  Model status and shortcut guidance remain visible. Log detail is available
  in developer mode and remains persisted in existing settings.
- About provides the app identity and version. First launch retains the
  welcome acknowledgement and model status. There is no active installation
  button in the existing setup screens.
- Diagnostics reads runtime health, queue, timing, output faults, adaptation
  and model lifecycle state. It never starts the runtime. The model manager,
  verified cache and explicit download APIs remain available internally.
  Experimental feature extraction and inference remain separate from
  production stabilization.

### Verification

104 focused tests passed across offscreen application lifecycle, navigation,
settings, diagnostics, runtime controls, profiles and ML infrastructure.
An additional offscreen profile-control test passed after the suite,
covering refresh, load, apply and reset without starting the runtime.
Legacy settings with unknown calibration fields were tested. Source and
packaging references to the removed desktop modules were checked. Native
mouse output, hooks and tray behavior were not exercised by these tests.

## Desktop cleanup Phase B

### Navigation and behavior

The previous Overview, Profiles, Settings and About tabs are now Overview,
Settings, ML Model and Help / About. Developer Diagnostics remains a separate
tab only when TREMORSHIELD_DEV_DIAGNOSTICS=1. The tray profile entry was
removed. Existing profile controls are embedded in Settings. Overview retains
the stabilization toggle, bypass, current state, ML availability, the
existing smoothing slider with an explicit Save action, and shortcuts.
Smoothing still uses the same persisted value and next-session mapping.

Saved profiles contain personalized initialization, base noise and policy
parameters. The default runtime does not require them. Multiple profiles
can represent distinct existing personalization choices. Loading, applying
while off or bypassed, and resetting remain available. No profile files
were deleted or migrated. Further removal of profiles would remove an
optional runtime capability and requires approval.

Settings retains startup, tray behavior, notifications, profile directory,
profile controls, save and defaults. Log detail remains developer-only.
The first-launch welcome is nonmodal and the dashboard opens immediately.
Users can continue to basic stabilization or open optional model setup.
Existing onboarding settings remain compatible.

### Model installation and accessibility

The ML Model page displays lifecycle status, progress and failure details.
Explicit install/retry uses the existing verified model manager on a
background worker. Cancellation is supported and exit waits for the
worker to finish. No download is possible while deployment is unset.
Verified files do not imply active ML inference. Basic stabilization remains
available throughout. No model is loaded by this page.

The existing dark palette and branding are retained. Text size and visible
keyboard focus were strengthened. Primary actions have larger targets.
Overview, Settings and model content support scrolling. State and errors
have text labels in addition to color. Native keyboard traversal, screen
readers, display scaling and contrast still require manual validation.

### Files and verification

Updated application composition, dashboard, tray, settings, profile view,
onboarding, About, theme and the project audit. Added model_widget.py and
focused model installation tests. Updated navigation, settings and cleanup
tests. No filter, feature schema, model artifact or training data changed.
Offscreen tests use fake downloads and runtimes and do not exercise native
cursor output.

Phase B verification passed 109 distinct focused tests, including 29
application lifecycle tests, model installation with fake downloads,
profile compatibility, settings persistence, shortcut and tray controls,
resize checks, and ML infrastructure regressions. The final status wording
and cancellation changes were rechecked with focused tests.

Modified desktop files are application.py, widgets.py, settings_widget.py,
profiles_widget.py, onboarding_widget.py, about_widget.py, tray.py and
theme.py. Added model_widget.py. Updated test_desktop_application.py,
test_desktop_cleanup.py and test_desktop_settings.py, and added
test_model_widget.py. Updated the desktop README and this audit.


## Desktop UI Phase C — Professional redesign

The desktop shell now uses a labeled sidebar for Overview, Settings,
ML Assistance and Help / About. The existing developer diagnostics remain
available when TREMORSHIELD_DEV_DIAGNOSTICS is enabled. Emergency bypass
stays outside the scrolling page area. The Overview groups stabilization,
smoothing and model availability with keyboard shortcuts. Smoothing retains
its existing mapping and applies on the next stabilization start.

Settings now use compact sections. Profile storage is collapsed under
Advanced. Existing profile controls and saved settings remain available.
ML Assistance shows actions appropriate to the current installation state.
Help contains the application identity and short operating instructions.

The shared theme centralizes navy and teal colors, transparent labels,
scroll-area backgrounds, focus indicators, and control sizing. Checked
settings have a visible check mark. Windows dark title-bar attributes are
requested through DWM on the native Qt window when supported. Native window
decorations and controls are retained.

Added navigation.py and windows_appearance.py. Updated application.py,
widgets.py, settings_widget.py, profiles_widget.py, model_widget.py,
about_widget.py and theme.py. Updated the relevant desktop UI tests and added
test_desktop_ui_redesign.py.

Verification passed 124 desktop tests with Qt offscreen. Four pages were
rendered and visually inspected at 1280 x 720. Offscreen layout checks covered
1024 x 768, 1280 x 720, 1366 x 768 and 1920 x 1080 at Qt scale factors 1.0,
1.25 and 1.5. These checks used simulated scaling and did not verify Windows
display settings. Native title-bar appearance, screen-reader traversal,
global shortcuts and tray interaction still need manual Windows verification.
No native cursor injection or model loading was performed for UI checks.
Filter algorithms, runtime input/output, ML schema and training data are
unchanged. Launch with .\scripts\run_desktop.ps1.


## Phase 3.1 / 3.2 final RF verification

The nominated 05_ML_MODELS/models/random_forest/random_forest.joblib
is 221854034 bytes and SHA-256
072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8.
It matches the supplied identity and the random_forest.joblib record in
actual_final_windows_4model_actualFinalML/run_manifest.json. The run records
source revision 747464f1b9c3c0b606f60e418259ec56ee7c9586 with a dirty tree.
The manifest and artifact record still say UNVERIFIED for approval and
provenance. The owner supplied the expected digest and conditional approval.
A matching digest establishes identity with that record, with origin and
training reproducibility still subject to the recorded limitations.

The manifest, feature_columns.json and desktop contract agree on all 46
ordered names and the four label names. The training configuration specifies
median imputation without scaling for Random Forest. Fitted steps, class
order and actual probability behavior have not been inspected.

The run records Python 3.12.10, scikit-learn 1.9.1, NumPy 2.5.3,
pandas 3.0.5 and joblib 1.6.0. Desktop has Python 3.12.16, scikit-learn
1.6.1, NumPy 2.4.6, pandas 3.1.2, joblib 1.6.0, SciPy 1.18.1 and
threadpoolctl 3.8.0. The run does not record SciPy or threadpoolctl.
The configured package index did not supply scikit-learn 1.9.1 when resolving
an isolated wheel download. No shared environment was changed.

Recomputed metrics from the saved prediction CSV, 54542 rows, are accuracy
0.949763485020718, balanced accuracy 0.9309919904192608 and macro F1
0.9425873688688751. The confusion matrix matches the manifest. This checks
recorded predictions only. The original test feature file and training file
at the manifest paths are absent. The available processed CSVs have different
hashes. Actual model predictions and full evaluation reproduction remain
unverified. No loading time, inference latency or memory measurement exists.

The preflight script reports the identity, schema and dependency evidence
without loading the model. Its nonzero exit is expected while gates fail.
36 existing backend, feature and ML integration tests passed with test doubles,
along with one new preflight test using dummy bytes. No native hook was run.

Phase 3.2 remains blocked. The model was not deserialized, no local deployment
was enabled, and no production or filter behavior changed. Obtain a trusted
training environment lock including SciPy and supporting dependencies, an
available compatible environment, and the original hashed held-out features
or an explicitly accepted sample. Resolve the provenance limitations before
loading. Native passive observation remains pending.


## Shared desktop dependency alignment

The requested versions are published on official PyPI with Windows x86-64
CPython 3.12 wheels for NumPy, pandas, scikit-learn and SciPy. The earlier
package lookup was blocked by the sandbox network policy (Windows socket
error 10013). An authorized official PyPI query and isolated wheel installation
succeeded. Sources include https://pypi.org/project/scikit-learn/1.9.1/,
https://pypi.org/project/numpy/2.5.3/,
https://pypi.org/project/pandas/3.0.5/ and
https://pypi.org/project/scipy/1.18.1/.

The shared environment now uses Python 3.12.10, scikit-learn 1.9.1,
NumPy 2.5.3, pandas 3.0.5 and joblib 1.6.0. SciPy 1.18.1 was selected
as a compatible tested version. Its PyPI metadata requires NumPy >=2.0,<2.8.
The training manifest omits the original SciPy and threadpoolctl versions.
Scikit-learn requires SciPy >=1.10, narwhals >=2.0.1 and threadpoolctl
>=3.5. The lock includes narwhals 2.31.0 and threadpoolctl 3.8.0.

The original package snapshot is requirements/desktop-environment-before.txt.
The original .venv is retained as .venv-before-ml-alignment. To roll back,
close Python applications, move the current .venv aside and restore that
backup to the exact .venv path. Virtual environments are not generally
relocatable. Python 3.12.10 is required to recreate the aligned environment.
The setup script checks the interpreter version and installs binary wheels
from official PyPI. The local uv-managed interpreter and validation environment
are ignored by Git.

The isolated combination passed dependency checks, 136 filter tests and
125 desktop tests. The recreated shared environment passed pip check and
an offscreen startup smoke test with stabilization off and native runtime
disabled. Windows hooks, tray behavior and cursor output were not exercised.
No EXE was built.

The nominated model remains unloaded. The hash matches the supplied run
record, but its provenance and approval remain UNVERIFIED in the manifest
and the source tree was dirty. The environment change does not establish
that missing provenance. Actual predictions, memory, latency and live
observation remain blocked pending trusted origin evidence. The original
held-out feature CSV remains unavailable.


## Final Random Forest validation and experimental observation

The owner confirmed that the ML teammate personally performed the final training
run and authorized deserialization of the artifact with SHA-256
072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8
for experimental inference. The original manifest retains its historical
UNVERIFIED fields and dirty source revision 747464f1b9c3c0b606f60e418259ec56ee7c9586.
The confirmation establishes the authorized origin for this experiment.
The dirty tree limits exact historical reproducibility.

The model (221854034 bytes), training CSV (73402320 bytes) and test CSV
(37521142 bytes) match the supplied hashes and original manifest. The
training and test hashes are fd8f705748c55ec6e717bcfba5880eef68ed68efe3bd625c2e5dd198624c5b27
and 0914b69afdaa5aaf49c9faeec5e06ab6365d483c0831f96e4397ec93c6be7527.
The datasets contain 53 and 13 participants respectively, with zero overlap.
The ordered 46 features match the desktop contract. The serialized pipeline
contains a fitted median SimpleImputer and RandomForestClassifier with
300 estimators, random_state 42 and balanced_subsample class weights.
Class order is Clicking, Dragging, Idle, Navigation. Probability columns are
mapped through the estimator class order.

Fresh predictions on 54542 held-out windows match all 54542 saved predictions.
Accuracy is 0.9497634850, balanced accuracy 0.9309919904, macro precision
0.9574517161, macro recall 0.9309919904 and macro F1 0.9425873689.
All recorded metrics agree within floating point tolerance. The confusion
matrix in Navigation, Clicking, Dragging, Idle order is
[22167,304,219,0], [763,17841,80,0], [407,921,5284,0], [0,46,0,6510].
Per-class F1 is 0.963217, 0.944068, 0.866585 and 0.996479 respectively.

On the aligned Windows environment, loading took 2.004 seconds. Process
working set increased from 149577728 to 374808576 bytes. First probability
prediction took 1.579 seconds. Across 30 warm single-window calls, mean was
142.47 ms, median 137.19 ms, p95 167.03 ms and maximum 172.84 ms.
Throughput was 7.02 windows per second. The feature stride is 100 ms, so
the latest-only queue may replace windows when inference falls behind.
Measurements are specific to this machine and include probability calculation.

The desktop offers explicit experimental observation for the authorized local
file. The existing feature worker, inference worker and prediction adapter
remain independent of stabilization. A local manager verifies the pinned
size and digest before loading. Hub configuration remains separate. The
passive diagnostic uses a single monitor and never starts cursor output.
Native live observation and mixed DPI behavior remain unverified.


### Verification and native observation

The filter suite passed 136 tests. The desktop suite ran 129 tests with
128 passing and one opt-in actual-model test skipped. The opt-in run passed
all four local observation tests, including actual model loading, prediction,
expiry and restart. The offscreen desktop startup check confirmed that
observation and stabilization start off. Dependency consistency passed.

Run the passive Windows diagnostic from the repository root

    .\.venv\Scripts\python.exe .\scripts\experimental_inference.py --experimental-inference --seconds 30

Use one monitor. Move the pointer across the screen for navigation, click
repeatedly, then hold a mouse button while dragging. Leave the pointer still
for idle. Watch the label, confidence, latency, prediction age, rejected
windows, expired windows and dropped work. A stationary pointer may produce
no fresh window because the live stream does not synthesize idle events.
The diagnostic only observes input. Native live predictions remain unverified
until this manual check is performed.

For desktop observation, open ML Assistance and select Start experimental
observation. Stop it from the same page. This does not enable stabilization
or connect predictions to filter parameters. Phase 4 needs separate approval
and native validation evidence.

A second complete validation run also matched all 54542 predictions. It
measured 0.767 seconds to load, 150392832 to 374587392 bytes of working set,
0.349 seconds for the first probability call, and 111.0 ms mean, 111.2 ms
median, 117.3 ms p95 and 123.8 ms maximum over 30 warm calls. Throughput was
9.01 windows per second. Timings vary between runs.

## Phase 3.3 runtime reliability

The local startup path hashed the artifact three times before loading. It also
accepted feature requests during loading, and the diagnostic counted startup
against its activity duration. The legacy dropped count represented replacement
of a pending inference request, including during startup. It did not measure
raw mouse loss. The previous aggregate rejection and expiry counters cannot
establish the causes of the reported native counts retrospectively.

The local inference path now verifies the pinned artifact once immediately
before loading. Feature intake starts only when inference is ready. The
diagnostic reports startup stages and uses a separate startup timeout and
activity timer. Queues remain bounded and raw overflow stops observation so
that windows cannot cross lost events. Separate counters record raw loss,
feature replacement, pending inference replacement and expiry before or after
inference. Feature rejection counts distinguish insufficient events,
insufficient duration, skipped history, invalid features and missing values.
Event discontinuities are counted separately.

One local run without native hooks measured 5.43 s to readiness, including
0.98 s for integrity, 0.021 s for dependency checks, 0.00002 s for the local
contract check, 4.43 s for imports and deserialization, and 0.00012 s for
model compatibility checks. Worker initialization was under 0.002 s.
The first inference took 0.240 s with negligible queue wait. These are local
measurements and do not establish native startup timing. Import costs and
repeated hashing explain additional startup work. Native scheduling and CPU
contention remain possible contributors to the reported latency spikes.

All event and inference timestamps use monotonic seconds. Window timestamps
refer to the scheduled window end, and freshness includes time before submission,
queue wait and inference. The 0.5 s threshold is unchanged. A result may expire
before inference, after inference, or after publication. Diagnostic timing
statistics retain the most recent 4096 samples. Published expiry observations
are sampled by the diagnostic and may miss intermediate predictions.

Controlled event sequences with the actual authorized forest produced four
expected predictions for each of Navigation, Clicking, Dragging and Idle.
The Idle sequence contained stationary move records. A completely stationary
native mouse may emit no events and therefore cannot close new windows.
Button press and release history represents dragging during movement.
The focused suites passed 48 tests, including actual-model tests. A broad
desktop run was stopped during unrelated UI tests and was not completed.
Native Windows verification remains pending.

## Phase 3.4 runtime findings

The native_normal_test.txt log records 7.486 s readiness and 120.01 s of
activity. It contains 1,347 sklearn wrapper warnings and one worker timeout.
The 393 completed predictions included 12 that expired after inference.
381 were published. The mean latency was 252.90 ms, p95 304.34 ms and
maximum 4,395.53 ms. The mean published age was 305.66 ms. Counts are
predictions, not ground truth.

The saved forest uses n_jobs=-1. The installed sklearn forest uses its own
Parallel and delayed wrappers. Its _FuncWrapper emits the reported warning
when its captured configuration or warning filter list is empty. Reproducing
an empty filter list produced the same warning even with the correct
wrappers. The configuration is populated in this installation. Concurrent
parallel warning handling can expose an empty list, but the native log does
not establish which operation emptied it. Local inference now uses one tree
worker in the loaded copy. If the warning filter list is empty, a scoped
always filter allows sklearn to propagate a nonempty list without hiding
warnings. The serialized artifact is unchanged.

The benchmark script ran actual single row inference in a worker with a
latest-only queue and 100 ms arrivals. Results below are local measurements,
not native mouse measurements. CPU is process CPU time divided by elapsed
time, expressed as a percentage of one core.

Jobs | Mean ms | Median ms | P95 ms | Max ms | CPU % | Mean wait ms | Mean age ms | Replaced
--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---:
-1 | 292 | 283 | 403 | 459 | 57.8 | 39.4 | 331.5 | 62.5%
1 | 106 | 99 | 169 | 188 | 56.9 | 31.4 | 137.2 | 10.0%
2 | 156 | 149 | 200 | 289 | 30.4 | 41.6 | 197.7 | 35.0%
4 | 145 | 127 | 215 | 236 | 27.3 | 52.0 | 197.3 | 30.0%

At 200 ms arrivals, one worker completed 20 of 20 requests with no
replacements. Mean, median, p95 and maximum were 69.6, 64.9, 90.7 and
159.8 ms. CPU was 29.1%, mean wait 0.19 ms and mean age 69.8 ms.
The live observer now submits at most once per 200 ms. Feature extraction
still uses the original windows. The 500 ms freshness limit remains in force.

Full held out comparison of the saved setting and one worker passed for
54,542 rows. Every label matched and the maximum probability difference was
0.0 in this run. Accuracy was 0.9497635, balanced accuracy 0.9309920 and
macro F1 0.9425874. Reproduce with

    .\.venv\Scripts\python.exe .\scripts\benchmark_live_forest.py --seconds 4 --cadence 0.2 --jobs 1 --full-evaluation 1

The native run generated 953 windows, replaced 87 in the feature queue
and submitted 863 requests. 467 pending requests were replaced. The raw
queue peaked at 15 of 1024. One request expired before inference. Exact
accounting can also include pending work at shutdown. The new diagnostic
reports cancellation and separates completed and published activity counts.

Inactivity requires one second of physical silence, twice the 500 ms feature
window, a recent capture check, matching physical cursor position and all
mouse buttons released. The probe checks the input desktop and button state.
Unknown buttons, an unhealthy probe or a held button prevent Idle. The
context has source inactivity and no model confidence. Physical activity
clears it and blocks older predictions. A live hook thread and matching
position cannot prove that Windows has not silently removed a hook, so
native validation remains necessary.

The log records 15 events outside the half open viewport. It has no positions
or edge distances, so their cause cannot be determined. The diagnostic now
counts the affected edges and measures distance outside the frame without
recording cursor paths. The mapping remains unchanged.

The old shutdown message does not identify which worker timed out. Shutdown
now cancels pending work, waits within a shared budget and reports feature,
inference, forward and hook status. Restart is blocked while workers remain
active or hook removal has failed. In-flight prediction cannot be interrupted
safely. Simulated blocked-worker and restart tests passed.

The desktop regression suite completed 134 tests with two opt-in tests
skipped. Stack samples during the long UI run repeatedly showed Qt applying
the stylesheet in application construction. Tests progressed and completed.
The final focused run passed 53 tests including actual model checks.
The filter suite passed 136 tests. Native hook removal and the revised live
performance still require a manual Windows run. Phase 4 remains pending.

## Phase 4 integration

The two guided native diagnostics passed the observed runtime reliability
checks. Normal movement produced 414 completed and published predictions in
120.08 s with 5.359 s readiness, 90.75 ms mean latency, 201.77 ms p95 and
276.90 ms maximum. Maximum published age was 489.92 ms. Tremor-like movement
produced 429 completed and published predictions in 120.04 s with 5.527 s
readiness, 96.96 ms mean latency, 211.89 ms p95 and 295.12 ms maximum.
Maximum published age was 479.73 ms. Pending replacements were zero and one
respectively. Both logs reported no errors or warnings and all four shutdown
components succeeded.

Sampled context availability ranged from 65.8% to 97.3% for normal movement
and 73.3% to 97.9% for tremor-like movement. Clicking and dragging predictions
sometimes disagreed with the announced activity. Guided activities are not
ground truth and these results do not measure tremor suppression.

The experimental bridge reuses the physical input hook, feature worker,
Random Forest worker and prediction adapter. A coordinator publishes an
immutable context snapshot. The filter reads that snapshot with a freshness
check and never waits for inference. Injected events are excluded by the
existing input boundary. A failed or unavailable context selects the
existing fallback policy. Disabling the opt-in clears the snapshot.

The existing policy selects process and measurement noise multipliers of
1.00 and 1.00 for Navigation, 1.15 and 0.90 for Clicking, 1.40 and 0.75 for
Dragging, and 1.00 and 1.00 for Idle. The existing speed adjustment, bounds,
three confirmations and 10% rate limit still apply. The residual adaptation
continues inside RSA-KF after base parameters are selected. Missing context
selects the bounded base targets and the rate limiter returns to them.
The policy has no numeric confidence threshold. The bridge requires a valid
model probability and the policy counts each ML sequence once. The maximum
prediction age remains 500 ms. Inactivity Idle carries its own source and no
confidence. During complete silence the filter receives no mouse samples;
physical resumption clears the inactivity context before processing resumes.

The desktop opt-in is off on each application launch. The selected setting
applies when stabilization starts. Turning it off clears context immediately.
The bridge keeps startup and inference on background workers and retains
ownership during shutdown. Policy history is bounded to 4096 entries and the
filter reads the most recent decision without copying the history.

Manual integration validation remains pending. Launch with
.\scripts\run_desktop.ps1 from the repository root.
Open ML Assistance, select
Enable experimental ML driven stabilization, then start stabilization.
Use one monitor and exercise movement, clicking, dragging and idle periods.
The ML Assistance page shows context state and confidence. Check
%APPDATA%\TREMORSHIELD\logs\tremorshield.log for ML context entries containing
the policy source, active label and selected Q/R. Context gaps should show
fallback. Clear the checkbox to restore fallback, or use Ctrl+Alt+D or
Emergency bypass to stop stabilization immediately. Restart stabilization
after enabling the option. Capture the log for review. Phase 5 remains pending.

## Phase 4.1 recovery investigation

The native phase 4 log and application log record an output failure at
2026-12-27 12:29:09.804. The error is CoordinateOutOfBoundsError, followed
by failed raw restoration. The runtime latched output_faulted and disabled
filtering. Queue overflows, stale samples and processing delays were zero.
The preceding policy entry was fallback with Q=600 and R=4. The same bounds
error is present in the 2026-12-25 log, before Phase 4. The available logs
do not identify the rejected coordinates or establish the underlying cause
of the invalid raw position. Fault messages now include position and desktop
bounds, and distinguish rejected filtered and raw positions where applicable.
No bounds checks or filter mathematics changed. Portable Windows I/O tests
passed (31). Native integrated testing remains in progress.


## Phase 4.1 native boundary and timing correction

The application log at 12:41:16 records pipeline_failure with ML disabled.
The original handler discarded the exception, so its exact cause is unknown.
MotionAnalyzer rejects intervals below the configured 1 ms minimum. Native
hook timestamps use perf_counter for every event, making tightly spaced
button/move events a reproducible candidate. The runtime now skips filter
updates for subminimum intervals and preserves button transitions. Exceptions
are logged with traceback and event metadata.

At 12:41:24.598 the log records filtered (408,768), raw (412,777) and desktop
(0,0,1366,768). Both positions exceed the valid y range 0-767. The hook
copies MSLLHOOKSTRUCT.pt directly after requesting per-monitor v2 awareness.
Microsoft documents pt as per-monitor-aware screen coordinates. The output
adapter independently reads virtual screen metrics under PMv2 and validates
before SendInput. No scaling or rounding is applied to the integer raw point.
The cause of the out-of-range native point is still unverified. Geometry
changes, coordinate-space discrepancies or hook input before clipping remain
possibilities requiring native evidence.

The runtime now validates raw hook positions against refreshed virtual screen
metrics, passes invalid events through to Windows, discards older queued
positions and resets the filter segment on resumption. Held gestures remain
native through release. Valid raw positions remain the fallback for rejected
filtered positions. Invalid raw positions are never intentionally injected.
Boundary warnings are rate limited and include the observed point and bounds.
Output failures and existing safety protections remain active.

Portable regression tests cover the reported coordinates, screen edges,
negative origins, rapid direction changes, short double clicks and bypass.
Native verification with ML disabled remains pending. No clinical or
quantitative effectiveness has been established.

Automated validation passed: 143 filter tests and 19 focused desktop/ML
integration tests, including the authorized local model. Native retesting
remains pending. Begin with normal movement, ML disabled and Balanced
smoothing. Stop on recovery and collect the application log.


## Phase 4.1 display-aware protection

The shared reader enumerates physical monitor bounds, virtual geometry and
effective DPI. A background cache refreshes layout every two seconds and DPI
every fifteen seconds, with earlier refresh after invalidation. Hook checks use
cached monitor membership. Output checks live virtual metrics and monitor
membership before sending input. DPI metadata does not rescale physical pixels.

Invalid filtered positions use valid raw input. Invalid raw input, monitor gaps
and unavailable geometry skip injection. Held gestures pass through until
release. Existing output fault protection remains active. Filter mathematics
and the ML schema are unchanged.

Read-only Windows geometry discovery and cache refresh succeeded on the
available 1366 by 768 single-monitor desktop at 96 DPI. Simulated tests cover
other resolutions, negative origins, gaps, scaling metadata, layout changes,
rapid movement, button sequences and ML context. Native interactive testing
of the corrected pipeline, mixed DPI and multiple monitors remains pending.


## Phase 4.1 directional movement investigation

The native log at 13:27 recorded 548 invalid raw positions and 154 coordinate
fallbacks, with zero output failures and ML disabled. It contains no velocity
or per-event trace, so the exact cause of the reported native motion remains
unconfirmed.

Replay of the actual a02810a runtime showed that subminimum intervals could
inject the latest raw point while the Kalman state remained at an older point.
The next filtered output could move backwards. A 30-event, 0.4 ms interval
replay produced 9 opposite-axis steps and a 450 px output path for 58 px of
raw travel. The corrected runtime holds output for subminimum events, retaining
the actual elapsed time since the last filter update. The same replay produced
0 opposite-axis steps and a 10 px path. Its mean raw deviation increased from
7.13 to 23.40 px, so responsiveness needs native review.

Filtered-position fallback now uses the matching event's raw position and
resynchronizes motion state on the next update. Motion resynchronization
preserves the live context provider and policy. Existing boundary checks,
filter equations and Balanced Q=600, R=4 remain unchanged.

Replay through b834a1c matched the corrected runtime for slow, rapid,
vertical, diagonal, reversal and stop/start sequences at normal intervals.
Both had 5 opposite-axis steps during the reversal. Baseline bypassed on
subminimum and repeated timestamps and invalid coordinates. The corrected
runtime retains boundary protection and still bypasses on repeated timestamps.
Replay uses synthetic absolute positions and relaxed wall-clock limits, so it
does not reproduce the Windows cursor feedback loop or establish native
responsiveness. Run scripts/compare_runtime_motion.py with --baseline b834a1c
or --baseline a02810a for per-case metrics.

An opt-in bounded trace is available through TREMORSHIELD_MOTION_TRACE_PATH.
It retains up to 16384 hook and worker records in memory and writes a new
JSONL file on clean runtime shutdown. It records raw positions, timestamps,
injection flags, displacement, elapsed and effective intervals, prior-state
prediction, velocity, filtered and final output positions, decisions, resets
and Q/R. Coalesced moves have hook records only. The trace contains pointer
coordinates and should be kept private. Native integrated movement remains
unverified. Begin with normal movement, ML disabled and Balanced smoothing.

Automated validation passed 151 filter tests and 30 focused desktop/ML tests.
No native cursor injection was used in automated tests.


## Phase 4.1 native directional trace investigation

The saved 13:41 trace contains 4,122 worker records. The log reports one
processing_delay_bypass at 13:42:04.573, with zero output failures, stale
samples or queue overflows. The existing wall-time limit is 25 ms. The old
trace did not record processing duration or thread CPU time, so the source
of that delay cannot be determined from this capture.

A concrete excursion occurred at sequence 7354. The previous injected point
was (840,312), the raw point was (839,312), and the filtered output was
(1208,230). The interval was 148.35 ms and the previous velocity was about
(4510,-967) pixels per second. This is below the existing 200 ms gap reset
limit. Extrapolation retained motion across a pause and produced a large
opposing movement. The trace had no subminimum worker intervals or
subminimum-hold decisions. Ten boundary fallbacks were recorded. Balanced
Q=600 and R=4 were unchanged.

Across consecutive recorded outputs, the median raw displacement from the
previous injected position was 9.06 px and the median output step was 3.61 px.
These hook positions are desktop coordinates, not independent physical
device deltas. The median projected gain was 0.26. Some direction-opposed
steps occurred, including the 377 px excursion above. The earlier 10/58 px
synthetic result is consistent with possible suppression but is not a native
measurement. Idle gaps can change the filter's behavior without proving a
specific physical mouse lift.

The runtime now detects a gap longer than twice the median of up to 32 recent
worker intervals, after at least three intervals. If the rounded output moves
against the raw displacement or farther than that displacement, it uses the
validated raw sample and resynchronizes motion state on the next update.
This targets discontinuous extrapolation after a missed cadence interval.
The cadence window and guard can affect responsiveness and require native
verification. Existing filter mathematics, Q/R, display bounds and the
25 ms safety bypass remain unchanged.

Future opt-in traces include processing wall time and thread CPU time.
A delay warning records wall time even without tracing. CPU time is collected
only with tracing enabled. Native verification of the correction remains
pending. Automated checks passed 152 filter tests and 30 focused desktop/ML
tests without native cursor injection.

### Phase 4.1 processing-delay investigation

The latest log records sequence 8372 at 13:58:30 with 46.079 ms wall
time and 31.25 ms reported thread CPU time. The 25 ms processing guard
entered bypass. Queue depth, overflows, stale samples and output failures
were zero in the following health transition. The guarded interval covers
motion resynchronization and the pipeline update, excluding queue wait and
cursor output. Windows thread CPU time has coarse granularity, so the
reported CPU value cannot precisely apportion this single interval.

The latest saved motion trace found was the earlier 13:41 session. No saved
trace for the 13:57 session was available. Its per-stage cause remains
unverified. A local 4,000-update desktop-pipeline replay measured median
1.077 ms, p95 2.415 ms and p99 3.570 ms wall time. Kalman update was the
largest stage, with median 1.001 ms. This replay did not reproduce the
native 46 ms event and does not establish its cause.

Slow warnings now include stage wall times and queue wait. Opt-in traces
also record output-gate wait, coordinate validation and SendInput timing
when supported by the native adapter. Trace metadata reports record time
and lock wait. Queue wait and output timings are outside the existing
processing guard. Wall times can include scheduling delays. The filter
mathematics, Q/R, motion resynchronization and safety thresholds remain
unchanged. No native performance fix is verified yet.

Verification passed 153 filter tests and 28 focused desktop tests (3 skipped).
Full desktop discovery was interrupted after it did not finish. The focused
context test now respects the existing minimum sample interval.

### Phase 4.1 native timing follow-up

At 14:11:26 the processing guard bypassed at sequence 7159. The
47.317 ms wall interval exceeded the 25 ms limit. Kalman update took
47.068 ms, motion reset 0.008 ms, motion analysis 0.026 ms, context/reset
0.008 ms and policy 0.035 ms. Queue wait was 0.118 ms outside the guard.
Reported thread CPU was 31.25 ms, a coarse Windows measurement.
The log does not resolve individual numerical operations, scheduling or
internal library lock waits. No specific optimization is justified yet.

The latest saved file belongs to the preceding session. Its bounded ring
contained 15946 hook records and 439 boundary records, with no worker
timing records. The 14:11 session had not logged a trace save at inspection.
Earlier spikes in that session cannot be established from the available file.

Opt-in capture now freezes its ring on a processing-delay bypass, retaining
the failing worker record and preceding events until shutdown. The normal
25 ms guard and all filter mathematics and output protections remain intact.
This fixes evidence retention and does not establish a processing fix.

Verification passed 154 filter tests and 9 focused context tests (1 skipped).
Native validation of the trace retention change remains pending.

### Phase 4.1 latency investigation and benchmark

The native 14:11 bypass is localized to the Kalman wall interval. Its exact
CPU, scheduling and lock contributions remain unverified. The worker runs
NumPy operations on small matrices with repeated covariance checks and
allocations. The hook, geometry refresh, Qt health timer and trace writer
provide other potential sources of interference. No filter operation was
removed or changed. The 25 ms guard remains active.

Run ` .venv\Scripts\python.exe -B scripts/benchmark_runtime_latency.py --count 10000 `
from the repository. Each case runs in a fresh process with the requested
BLAS thread count. The portable runtime uses fake input/output, synthetic
timestamps and a 50 ms Qt health poll for desktop cases. It stops early on
a safety bypass. Wall measurements cover filter/pipeline update calls,
not end-to-end physical mouse latency. These runs are not randomized or
repeated under controlled system load. Percentiles are empirical.

| Case | n | median | p95 | p99 | p99.9 | max | >25 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Isolated, BLAS 1 | 10000 | 1.153 | 2.976 | 4.832 | 8.410 | 15.981 | 0 |
| Pipeline, BLAS 1 | 10000 | 1.253 | 4.081 | 9.417 | 66.161 | 116.245 | 36 |
| Runtime, BLAS 1 | 594 | 1.303 | 4.036 | 6.625 | 20.516 | 25.922 | 1 |
| Runtime trace, BLAS 1 | 10000 | 1.305 | 2.974 | 4.363 | 7.810 | 20.917 | 0 |
| Qt runtime, BLAS 1 | 10000 | 1.387 | 2.992 | 3.918 | 5.997 | 22.384 | 0 |
| Qt runtime trace, BLAS 1 (earlier instrumentation) | 9161 | 1.316 | 2.721 | 3.618 | 6.035 | 35.857 | 1 |
| Qt runtime probe, BLAS 1 | 10000 | 1.317 | 2.580 | 3.406 | 5.298 | 14.497 | 0 |
| Qt runtime probe, BLAS 4 | 10000 | 1.327 | 2.841 | 3.606 | 5.434 | 8.381 | 0 |
| Qt runtime trace, BLAS 1 (detailed timing) | 10000 | 1.329 | 2.715 | 3.539 | 5.207 | 17.088 | 0 |
| Qt runtime, BLAS 1 (repeat) | 8273 | 1.304 | 2.594 | 3.484 | 6.005 | 45.794 | 1 |
| Qt runtime trace/probe, BLAS 1 (detailed timing) | 5939 | 1.364 | 2.927 | 3.950 | 7.776 | 43.748 | 1 |

Times are ms. The initial trace cases preceded operation-level instrumentation.
OpenBLAS 0.3.34.106.0 was used. No consistent threading advantage or trace
causality was established. The probe caught a 19.607 ms event overlapping
17.240 ms of process GC. A separate 43.748 ms event had no observed GC
overlap and 7.64 million thread cycles versus a 2.73 million median.
GC overlap does not alone establish that the worker was blocked by GC.

Opt-in native traces now include Kalman prediction/covariance, innovation,
measurement covariance, gain solve, correction/validation and snapshot times.
They also collect Windows thread cycles and process GC overlap for slow
updates. Cycle counts cannot be converted to elapsed time. Windows thread
CPU time is coarse in this environment, and high-resolution wall time
includes preemption. GC callback overlap is process-wide. No permanent
BLAS, GC or scheduler settings were changed.

WPR is present and was not recording at inspection. A short, authorized
ETW CPU capture with WPA CPU Usage (Precise) and sampled stacks can identify
running, ready and waiting intervals. ETW may contain process and path
information. It was not recorded during this investigation. References
https://learn.microsoft.com/en-us/windows/win32/api/realtimeapiset/nf-realtimeapiset-querythreadcycletime
https://learn.microsoft.com/en-us/windows-hardware/test/wpt/cpu-analysis

### Phase 4.1 allocation optimization follow-up

The 17:29 trace retained 5182 active updates. Median processing was 2.109 ms,
p95 4.625 ms, p99 6.211 ms, p99.9 8.793 ms and maximum 23.764 ms. No
retained update exceeded 25 ms. The log recorded a stale-sample bypass at
17:32:29, followed by reactivation at 17:35:52. The later activation ended
without another logged bypass. The exact source of the stale age is unknown.
This session does not establish the Phase 4.1 gate.

Snapshot conversion of float64 matrices now uses NumPy tolist followed by
tuple conversion. Other dtypes retain the original conversion. This changes
representation only. Microbenchmarks measured 4x4 conversion at 15.37 us
original and 2.34 us candidate, and 2x2 at 7.62 us and 1.04 us.
500 paired updates matched exactly including adaptation snapshots. Two
10,000-update, four-BLAS-thread filter runs measured p99.9 of 22.847 and
18.253 ms original, and 12.047 and 13.771 ms candidate. Counts over 25 ms
were 10 and 3 original, and 3 and 3 candidate. The runs were not controlled
for external system load, so tail improvements require further confirmation.

A post-change traced runtime benchmark bypassed at 37.028 ms after 4135
updates. The process-adaptation/snapshot stage took 31.503 ms with no
observed GC overlap. This does not establish the source of that delay.
Safety limits, filter equations and runtime synchronization remain unchanged.
156 filter tests and 28 focused desktop tests passed, with 3 desktop skips.
Native retesting is pending. Phase 4.2 remains gated on Phase 4.1.

### Phase 4.1 functional baseline and native test gate

Phase 4.1 is functionally implemented with unresolved runtime reliability
limitations. It is not fully passed. Essential click, double-click and drag
validation remains pending before supervised Phase 4.2 native ML validation.

The saved 17:49 trace froze at sequence 1890. Processing took 31.952 ms
against the 25 ms limit. Kalman update took 31.705 ms, including 28.762 ms
in process adaptation and snapshot work. Queue wait was 0.115 ms. The
reported CPU time was 0 ms at the available clock granularity. No process
GC overlap was observed. No queue overflow, stale sample or output failure
was reported. The precise cause of the wall-time spike remains unverified.

Across 1012 physical move records before the failure, the observed rate
was 85.4 Hz. Median interval was 8.002 ms and p95 was 15.962 ms. These
are hook arrival times, including pauses, and do not measure hardware poll
rate. The last 500 sequence numbers yielded 89.2 Hz and an 8.004 ms median.
The final 100 yielded 69.4 Hz and an 8.025 ms median. No sustained rate
increase is evident in these windows. The trace cannot establish causation
from movement intensity. Display boundary passthrough occurred in the
session and did not trigger the recorded bypass.

The last 500 sequence numbers had median processing 2.078 ms, p95 4.955 ms
and p99 8.104 ms. No changes to safety limits, filter equations or ML
contracts were made for this validation gate.

### Phase 4.1 reliability correction follow-up

Native logs recorded processing-delay bypasses at 17:55:04 (91.321 ms),
17:56:27 (28.064 ms), 17:56:48 (33.118 ms) and 17:57:03 (34.843 ms).
The first overlapped 86.806 ms of process GC. The other three reported
no GC overlap. No queue overflow, stale sample or output failure was
reported in their bypass snapshots. The earlier 17:49 event was 31.952 ms
and the 17:32 incident was a stale-sample bypass. The 17:55 trace was
saved. The later session had no saved trace at inspection.

The filter built an intermediate adaptation snapshot inside its step and
replaced it immediately after Q adaptation. The step now returns the three
scalars used by the final snapshot. Covariance validation, equations and
final snapshot fields remain in place. Detailed stage and CPU timing now
run only with opt-in tracing. The 25 ms wall guard and bypass logging remain
always active. No global GC or BLAS settings changed.

1,500 paired updates including gaps and changing positions matched exactly
for output and final snapshots against the prior implementation. Two
10,000-update filter runs measured p99.9 of 12.207 and 13.056 ms before,
and 8.997 and 10.118 ms after. Counts above 25 ms were 3 and 2 before,
and 1 and 1 after. These runs were not controlled for system load.
A separate untraced Qt/runtime comparison completed 10,000 updates both
before and after with zero bypasses. Its p99.9 was 3.390 ms before and
8.269 ms after. This does not establish improved native reliability.

156 filter tests and 28 focused desktop tests completed with 3 desktop
skips. An additional regression test checks the untraced update path.
Native reliability and drag/ML validation remain pending. Phase 4.1 stays
functionally implemented with reliability limitations.

### Phase 4.2 functional integration follow-up

Prior native logs showed real Random Forest predictions and selected Q/R
values for clicking and dragging. The ML page previously described a missing
fresh context as ML unavailable and mixed raw predictions with accepted
policy context. It now shows model readiness, raw prediction, confirmation,
active context, inactivity and fallback reason separately.

The existing bridge samples diagnostics in its background thread. Its bounded
summary records prediction age, inference latency, publication-to-bridge
delay, poll interval, feature eligibility and rejections, replacements, expiry,
confirmation resets and selected Q/R. A session summary is logged on bridge
shutdown. Movement and active/fallback durations are estimates from bridge
samples and recent physical activity, with intervals capped at 200 ms. They
can miss short transitions and cannot establish continuous assistance.
Rejection counters and the latest reason describe observed pipeline state;
they do not establish the cause of every native prediction gap.

The 500 ms freshness limit and three-distinct-prediction confirmation remain
unchanged. No filter equations, model, feature schema or safety thresholds
changed. Native supervised verification of the revised status and duration
summary remains pending. No EXE has been rebuilt.

Verification for this follow-up
- Context diagnostics, live context integration, inference reliability, live
  features and Phase 06 adaptive-context tests passed. Two native-dependent
  tests were skipped across the focused desktop suites.
- The desktop application suite ran 29 tests with one outdated status-text
  assertion failing. The assertion was updated and its isolated rerun passed.
- Native verification of this revision and active/fallback duration remains
  pending. The prior native session establishes intermittent functional
  integration, with continuous availability still unverified.

### Phase 4.2 context availability follow-up

The reported session estimated 2.463 s active of 13.956 s movement
(17.65%), with 14 confirmation resets and 16 expiry samples. Its P95
inference, publication-to-bridge and first-delivery ages were 226.667,
168.584 and 350.744 ms respectively. The existing 100 ms wait occurs after
capture probing and bridge work, so it is not a fixed 100 ms period.
Scheduling can also extend the wait. These measurements do not separate
those contributions.

The saved log also contained a distinct session ending at 18:43:19. Its
estimated active movement was 13.495 of 21.748 s. The logs did not separate
startup from steady movement. Its preceding bypass at sequence 4380 took
25.961 ms of filter wall time, with 13.337 ms queue wait. No CPU or stage
timing was recorded for that event. ML contention is unproven.

Code inspection identified a capture-health update discarded whenever a
physical event arrived during a probe. Repeated overlaps can expire health
even with an alive input hook. Health is now updated for a completed probe;
overlapping events still invalidate idle position/button confirmation.
Actual failed probes and expired health still cause fallback. New counters
separate overlapping probes from failures and report probe wall time.

Published predictions now signal the bridge. A timed wait remains for
capture, inactivity and geometry checks. The latest prediction is reread
after clearing the signal. Model cadence, 500 ms expiry and three distinct
confirmations remain unchanged. The desktop clears its cached policy
decision on filter reset, preventing a previous session from appearing
active during model loading.

Session summaries now split startup, model-ready movement and steady
movement. Steady starts with the first fresh ML prediction and includes
confirmation and later gaps. Durations remain sampled estimates with
intervals capped at 200 ms. Confirmation reset reasons, queue wait and
capture probe timing are also reported. Native before/after comparison and
cursor controllability remain pending. Packaging readiness is unverified.

### Phase 4.2 prototype functional closeout and packaging audit

The 19:00-19:02 ML session logged 41.931 s active of 60.300 s
estimated movement, 41.931 s of 52.470 s model-ready movement and
41.931 s of 51.637 s steady movement (69.54%, 79.91%, 81.20%).
Publication-to-bridge P95 was 15.486 ms and first delivery age P95
235.789 ms. Health snapshots during this session showed zero processing
delays, overflows, dropped moves, stale samples and output failures.
The summary recorded zero queue replacements and probe failures, one
expired window and 40 invalid raw positions in runtime health. Context
expiry and fallback remain observable. Deactivation completed at 19:02:22.
The user reported smooth control, clicking and dragging.

A separate later 19:07 session logged a 26.924 ms processing delay and
safe bypass at sequence 1314. Subsequent cumulative invalid raw position
counts reached 122. Its deactivation completed at 19:08:09. These events
must not be attributed to the earlier successful session. Their cause
and extended reliability remain unresolved.

The log contains an ML-disabled status at 19:00:40 with no policy, but
no paired activation and health snapshot identifying a standalone
ML-disabled test. The user reports smooth ML-disabled Balanced operation.
Independent native ML-off health attribution remains unverified. Automated
tests verify expired/unavailable contexts fall back and reset clears the
cached decision and policy. ML off takes effect immediately; enabling
while stabilization is running requires restarting stabilization.

Phase 4.2 is functionally verified for prototype use on the tested
machine with the limitations above. Continuous availability, high-intensity
tremor, tremor-aware clicking versus dragging, quantitative stabilization
effectiveness, extended runtime reliability, cross-device and real-patient
validation remain unverified. Manual tremor simulation is not clinical
validation.

Packaging audit
- build_desktop.ps1 invokes the one-file Windows PyInstaller spec using
  the root .venv. The spec includes the SVG, ICO and Phase 06 submodules.
  No build was run during this audit.
- Python 3.12.10, NumPy 2.5.3, SciPy 1.18.1, pandas 3.0.5,
  scikit-learn 1.9.1, joblib 1.6.0, PySide6 Essentials 6.12.1 and
  PyInstaller 6.22.3 are installed. pip check passed.
- The local RF is 221854034 bytes, SHA-256
  072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8.
  It is Git-ignored and absent from the spec. The local model path assumes
  the source tree. The Hub deployment configuration is unset.
- Live feature modules use dynamic imports of 05_ML_MODELS.common and
  03_SYNTHETIC_TREMOR_GENERATION.src. The spec does not explicitly bundle
  these modules or the required models/ml_schema.json and
  models/feature_columns.json. Desktop startup imports this code through
  the model widget, so missing modules or data may prevent startup even
  with ML off. Frozen execution is unverified.
- Settings and logs use the per-user APPDATA/TREMORSHIELD directory.
  Stabilization and ML default off. Windows hooks use ctypes and require
  native Windows testing, including DPI, secure desktop and privilege
  boundaries. Installer source targets x64 and optional per-user startup.

Before an approved build, explicitly include dynamic modules and schema
data, required sklearn/joblib imports and distribution metadata. Choose
a verified per-user model installation path or an approved immutable
distribution with SHA-256 verification. Keep loading opt-in. Then build
on Windows from the pinned environment and test on a clean Windows VM
without the repository or Python. Exercise startup, tray, shortcuts,
model absent/present, hash failure, ML transitions, fallback and emergency
bypass. Check Qt plugins, numeric DLLs, logs and one-file extraction.
No EXE rebuild or push was performed.

### Standalone Windows prototype build

The reviewed pre-packaging changes were committed locally as 44b0efc.
The packaging build uses PyInstaller one-directory mode. The approved
model stays in _internal/models without per-launch extraction. Distribute
the entire TREMORSHIELD directory. One-file mode would simplify copying
but would extract the model and runtime on launch.

Build from the repository root with .\scripts\build_desktop.ps1.
The Windows build took 302.118 s. Output is
07_DESKTOP_APPLICATION/dist/standalone/TREMORSHIELD/TREMORSHIELD.exe.
The executable is 21110744 bytes, SHA-256
6dc9b07c22df41c7173277c1328eeef77a22132f3348460ea6921cd2fcc876b5.
The directory contains 1671 files totaling 496111553 bytes.
The bundled model is 221854034 bytes and matches the approved SHA-256
072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8.
The spec verifies it before building and the backend verifies it before
loading. Schema files, dynamic feature modules, Qt assets and dependency
metadata are bundled.

pip check passed. The 157 filter tests passed. Focused desktop integration,
diagnostic, packaging, preflight and settings tests passed with one
native-dependent skip. The frozen model check passed with a real model
prediction on a synthetic zero vector and verified the 46-feature schema.
The offscreen GUI smoke check exited successfully with runtime off and
created a log in an isolated APPDATA profile. Both checks ran from TEMP
with a system-only PATH and Python/Qt path overrides removed. This
verifies local startup and model loading. Settings persistence through the
packaged UI and native cursor operation remain for supervised testing.

PyInstaller reported a missing hidden import scipy.special._cdflib.
The warning file also lists conditional platform and optional imports.
The tested model and GUI paths passed. Review
build/standalone/TREMORSHIELD/warn-TREMORSHIELD.txt if other paths fail.
Build output is in build/standalone-build.log.

Clean-machine compatibility remains unverified. Copy the full directory
to an independent Windows machine without Python or the repository.
Check GUI and icons, settings save/reload, tray, shortcuts and shutdown.
Supervise Balanced stabilization with ML off first, then enable ML and
restart stabilization. Check clicks, dragging, fallback and emergency
bypass. Review APPDATA/TREMORSHIELD/logs/tremorshield.log. Check missing
or corrupted model fallback using a disposable copy of the distribution.
No public release or push was performed.

### Developer handoff and cleanup

The repository has seven numbered phases, shared requirements and scripts,
portable tests, research evidence in docs and module folders, and current
integration records in AUDIT. README.md is the entry point. The existing
desktop developer guide now contains setup, testing, model installation,
build and troubleshooting instructions. docs/ARCHITECTURE.md maps the
research and runtime flows. Historical reports remain evidence snapshots.

Seven boilerplate READMEs were merged into their parent module guides.
Their paths were 01_DATA_COLLECTION/frontend/README.md,
03_SYNTHETIC_TREMOR_GENERATION/{scripts,src}/README.md,
04_DATA_VALIDATION/{scripts,src}/README.md and
06_ADAPTIVE_KALMAN_FILTER/{configuration,integration}/README.md.
Their file maps and relevant cautions remain in the parent guides. Two
relative links in the Phase 05 provenance audit were corrected.

116 untracked Python bytecode files were removed from source directories.
Virtual environments, build outputs, the standalone distribution, native
traces, datasets, models and research evidence were preserved. Root
diagnostic traces and the tracked review patch require investigation before
disposal. They may contain unique historical evidence. Do not publish them.
Six historical joblib artifacts are already tracked. They are preserved;
review their distribution rights and size before any future repository
migration. Ignore rules do not remove existing Git objects.

The four 05_ML_MODELS/models/{knn,logistic_regression,random_forest,svm}/results/README.md
and 05_ML_MODELS/comparison/results/README.md are candidates for future
merging into their parent guides. They contain historical result distinctions
and inventories. Obtain approval before removing them after preserving
those details. The research audits, methodology, provenance and archived
evidence registers remain distinct records and are retained.

The locked environment passed pip check on the existing Windows setup.
A fresh isolated install from official PyPI stalled while downloading
NumPy after several minutes. The attempt was stopped and its temporary
environment removed. The log is in the ignored build directory. A successful
fresh installation remains unverified. Retry the setup on a reliable network
or approved wheel cache. Do not substitute package versions.

### Handoff limitations

| Area | Evidence and module | Next investigation |
| --- | --- | --- |
| Prediction expiry | Native bridge summaries show gaps | Compare delivery age and expiry under longer sessions |
| Confirmation resets | Policy records label changes and missing contexts | Evaluate transitions without relaxing confirmation |
| Processing bypass | Native logs include a 26.924 ms guard event | Verify long runs and scheduling attribution |
| Raw positions | Boundary guard recorded invalid coordinates | Test display edges and monitor changes |
| Click versus drag | Native clicks and drags worked, labels sometimes ambiguous | Evaluate held-button and tremor scenarios |
| High-intensity tremor | Manual tests cover ordinary and mild simulated movement | Supervise progressively stronger movement |
| Effectiveness | Held-out accuracy 94.98%, balanced accuracy 93.10%, macro F1 94.26% concern classification | Quantify stabilization against a baseline |
| Patient validation | No clinical validation established | Plan consented, reviewed usability studies |
| Devices and displays | Laptop testing and portable geometry tests only | Test Windows versions, devices, scaling and monitor layouts |
| Accessibility UI | Prototype tray and controls work in reported tests | Evaluate with users and assistive technologies |
| Packaging | Frozen model and GUI smoke passed; scipy.special._cdflib warning | Test clean Windows machines and investigate warning |
| Standalone operation | Native packaged cursor checks remain pending | Supervise shortcuts, bypass, clicking and dragging |

The successful native session estimated 81.20% steady-state ML availability
and 15.49 ms publication-to-bridge P95. These are sampled session estimates.
The user reported smooth ML-disabled operation; separate health attribution
was unavailable. Manual tremor simulation is not clinical validation.

### Distribution roadmap

The current prototype bundles the verified model in a Windows one-directory
build. The intended user distribution separates the optional model from the
core application. A future installer would launch the core app with basic
stabilization available, then offer an optional model installation page.
The user would import a separately supplied artifact or choose an approved
download. Verify the digest and compatibility before enabling ML. The
future flow needs onboarding, progress, cancellation, updates, uninstall,
and clean-machine installation tests. A signed release bundle on an
approved artifact host or an authenticated internal file service could
supply the model. No hosting URL or provider is approved here.
The existing installer source is retained for future review. This cleanup
does not implement installation or downloading.

Recommended commits separate documentation consolidation and link fixes,
ignore-rule changes, and the handoff evidence update. Review the deletion
list and Git diff before staging. The standalone distribution and model
remain outside Git. No push or release was performed.


### Handoff verification

The portable runner completed with 37 root tests (one failure), 157 filter
tests passing and 157 desktop tests passing with four skipped. The root
failure is test_existing_model_configurations_and_train_only_pipeline_order.
Its KNN assertion expects imputer/classifier while the existing research
factory specifies imputer/scaler/classifier. The same test also expects an
unscaled logistic pipeline, while the factory includes scaling. This
pre-existing contract mismatch requires a research-owner decision before
changing either the test or training configuration. No training code or
models were changed. The portable runner therefore exits nonzero.

The existing environment passed pip check. The source model packaging
check verified the approved digest and 46-feature schema and returned
clicking with confidence 0.61 on the synthetic test vector. Combined loading
and prediction took 5.728 seconds in this run. This is a smoke check, not
a new held-out evaluation or native cursor validation. The existing desktop
suite exercises startup, settings, runtime integration and fallback using
test doubles where applicable. Native injection was not enabled.

Fresh package installation could not be verified because the isolated
official-index download stalled. The existing environment was preserved.
An independent clean-machine build and deployment test remain pending.
No rebuild, commit, push or publication was performed during this cleanup.

### Documentation consolidation

The pre-merge review categorized 82 Markdown files. Five approved historical
results guides were consolidated into their parent READMEs. Their inventories
and five-class warnings remain alongside the results.

### Pre-merge verification

The committed HEAD archive reproduces the KNN contract failure with the
same interpreter. The test expects no scaler; the factory deliberately
includes StandardScaler. Commit c0d6e3e describes classifier scaling.
The logistic-regression assertion is also inconsistent with the factory.
This points to a stale test contract. Ask the research owner to confirm the
intended preprocessing before updating assertions. No model or training
code was changed.

The portable suites returned 36 passed and one failed in the root suite,
157 passed in the filter suite, and 153 passed and four skipped in the
desktop suite. The four desktop skips require TREMORSHIELD_TEST_LOCAL_RF=1
and an authorized local artifact. They cover controlled real-model
contexts, model-to-policy delivery, async expiry/restart and warning handling.
See the subsequent focused checks for results when enabled.

The isolated installation retry first failed with WinError 10013 in the
restricted environment. With network permission, resolution reached the
NumPy 2.5.3 cp312 Windows wheel download (12.6 MB) and stalled again.
The retry was interrupted after several minutes. The underlying network
cause remains unverified. No dependency pins were changed. Retry the
setup guide's official PyPI command on a working network and run pip check.
The temporary environment was removed. Logs remain in ignored build output.

Remote references were fetched for this review. Local main was 78d8940,
10 commits behind origin/main e6c2f2e. Local and remote integration both
pointed to f1f9624. The integration branch contained origin/main and had
75 additional commits, including 12 authored by a teammate. A fast-forward
was possible at the observed remote tips. Recheck after committing the
reviewed documentation and before merging. No merge or push was performed.

No incoming blobs of 50 MiB or larger were found in the commit range.
The existing 63.93 MiB training CSV is already present in origin/main.
The approved 221854034-byte Random Forest is ignored and untracked.
Historical tracked models and private research inputs require a rights
review before any distribution. Deletions from main include older
website, desktop placeholder and audit files and window CSVs. Review their
unique evidence before accepting the integration tree.

### Planned distribution workflow

The user receives TREMORSHIELD_Setup.exe and installs the core application
through a Windows wizard. Basic Adaptive Kalman stabilization is available
without ML. The user separately installs the approved approximately
211.58 MiB model, including by offline import. The application verifies
integrity and compatibility before offering optional ML activation.
The installer wizard, first-launch onboarding, separate ML installation
and official download website remain future work. Online hosting and
automatic downloads are optional future enhancements. No installer or
hosting service was implemented in this review.

### Approved historical README consolidation

The comparison, KNN, logistic regression, Random Forest and SVM results
README inventories were moved into their respective parent READMEs.
The redundant originals were removed after verifying content preservation.
Result artifacts were retained.

### Focused real-model verification

With TREMORSHIELD_TEST_LOCAL_RF=1, the four relevant desktop test modules
passed 6, 10, 4 and 6 tests respectively. Controlled synthetic event windows
produced the corresponding navigation, clicking, dragging and idle labels.
The focused tests also checked real-model policy delivery, asynchronous
expiry/restart and warning handling. This does not verify native input or
clinical effectiveness. The environment variable was removed afterwards.


### Privacy review before publication

The tracked 63.93 MiB processed training CSV has 103778 rows and includes
window_id, participant_id, session_id and trial_id. It is referenced by
historical training workflows and provenance records. These identifiers
can permit linkage even without direct names. Confirm consent, retention
and redistribution rights with the data owner before publishing. The
integration history also introduces a 23.83 MiB raw data archive relative
to origin/main. Review its contents and sharing authorization separately.
Neither file was changed or newly added by the documentation cleanup.
Retain both pending an explicit data-owner decision.


### Approved model preservation

After the fast-forward merge, the approved local model was verified at its
documented path and remains ignored and untracked. A separately stored
backup matched its 221854034-byte size and SHA-256. The existing standalone
distribution contains an identical bundled copy for the prototype.
No model was modified or published. The developer guide records the
recommended release-asset and private-storage distribution options.


### Merged main verification

The integration branch was fast-forwarded into main after updating main
from origin/main. The implementation matches the integration branch.
On main, the research suite ran 37 tests with one pre-existing KNN
contract failure. The filter suite initially had one error in
test_stale_input_and_slow_processing_trigger_fail_open, then passed all
157 tests on a full rerun. The failing assertion read output after the
slow counter advanced. A timing race is plausible and remains unresolved.
The desktop suite passed 153 tests with four opt-in skips. All four
real-model test modules passed when enabled. Pip check, source model
loading and 46-feature prediction, and offscreen GUI startup and shutdown
passed. No native cursor injection or executable rebuild was performed.
The clean installation remains unverified. Review data redistribution
rights before pushing the incoming research history.
