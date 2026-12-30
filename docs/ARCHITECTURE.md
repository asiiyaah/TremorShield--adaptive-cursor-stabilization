# Architecture and boundaries

## Research flow

~~~text
01 Browser collector / FastAPI WebSocket
  -> 02 cleaning and participant preparation
  -> 03 synthetic tremor generation
  -> 04 signal and spatial validation
  -> 05 windowing, 46-feature extraction, training and evaluation
  -> separately supplied approved Random Forest artifact
~~~

These are research workflows with explicit input files and run directories.
The desktop does not run training or synthetic generation. Data availability,
consent, lineage and comparison limits are recorded in
[the evidence register](RESEARCH_EVIDENCE_REGISTER.md) and
[the dataset manifest](LOCAL_DATASET_MANIFEST.md). Validation of synthetic
signals does not establish patient benefit.

The collector lives in 01_DATA_COLLECTION/backend and frontend. The cleaner
is in 02_DATA_CLEANING/scripts. Phase 03 uses scripts/run_pipeline.py and
src/pipeline.py; Phase 04 uses scripts/run_validation.py. Phase 05 uses
common/windowing.py, common/feature_extraction.py and scripts/train_models.py
and evaluate_models.py. These paths are relative to their numbered folders.
See the module READMEs before running research commands. Outputs may be
large and some scripts write files. Use new run directories.

## Desktop runtime

~~~text
Windows hook -> physical event validation -> bounded MouseIoRuntime queue
                  |                                |
                  |                      DesktopFilterPipeline
                  |                                |
                  |                  ContextAwareAdaptiveFilter
                  |                    -> ParameterPolicy -> base Q/R
                  |                    -> AdaptiveKalmanFilter
                  |                                |
                  |                        guarded cursor output
                  |                                |
                  |                           Windows input
                  |
                  +-> LiveContextBridge -> causal feature worker
                          -> asynchronous Random Forest inference
                          -> prediction adapter -> fresh context
                          -> ParameterPolicy (or independent fallback)
~~~

The Windows input adapter excludes injected events from the physical input
stream. The runtime validates raw
coordinates against monitor geometry, handles discontinuities and applies
boundary-aware output. Windows I/O and global shortcuts are implemented in
06_ADAPTIVE_KALMAN_FILTER/src/tremorshield_filter/windows_io/win32.py.
MouseIoRuntime in windows_io/runtime.py owns the bounded queue, worker,
processing guard, output recovery and emergency bypass.

07_DESKTOP_APPLICATION/src/tremorshield_desktop/runtime_factory.py connects
the filter and optional bridge. The Phase 06 pipeline combines motion
analysis, policy and adaptive_kalman.py. The policy selects bounded,
rate-limited base Q/R; the filter performs its own residual adaptation.
With no fresh accepted context the policy uses the base parameters.
EMA and standard Kalman implementations remain available for comparison.

The desktop services/live_context.py bridge uses the same feature code as
the training pipeline, with physical-event normalization and causal windows.
services/live_features.py imports Phase 05 extraction/windowing and Phase 03
kinematics. services/inference_service.py runs inference on a separate
worker with a bounded latest-window queue. sklearn_backend.py verifies and
loads the approved pipeline; prediction_adapter.py validates labels,
versions, sequence and timestamps. Predictions expire after 500 ms.
ParameterPolicy requires three distinct predictions for a context switch.
Inactivity can supply an idle context without model confidence.

The Qt application in application.py owns the tray, dashboard, settings,
workers and shutdown. Settings and logs use the user's APPDATA directory.
ML and stabilization are OFF at startup. Enabling ML while stabilization
is already running requires a stabilization restart. Emergency bypass and
the 25 ms processing guard remain active.

## Packaging boundary

packaging/TREMORSHIELD.spec builds a Windows one-directory distribution.
It bundles the approved model, schema JSON, dynamic feature modules,
Qt resources and runtime dependencies. The model is verified before build
and load. The prototype requires the complete output directory. See the
[setup and build guide](../07_DESKTOP_APPLICATION/DEVELOPER_SETUP.md).
The intended separately installable model component is future work.

The hook and processing worker must remain responsive while inference runs.
The bridge publishes context asynchronously. Its status distinguishes model
readiness, freshness, confirmation, inactivity and fallback. A displayed raw
prediction may precede policy acceptance. Monitor geometry and DPI handling
live in windows_io/display_geometry.py and win32.py. Invalid measurements
are handled by the runtime safety path. Never bypass these checks for testing.

For setup and safe native testing see the
[developer setup guide](../07_DESKTOP_APPLICATION/DEVELOPER_SETUP.md).
The [handover](DEVELOPER_HANDOVER.md) records evidence and remaining work.
