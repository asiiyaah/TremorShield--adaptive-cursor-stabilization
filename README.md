# TREMORSHIELD

TremorShield is a Windows cursor-stabilization research prototype. It combines
an Adaptive Kalman filter with optional experimental Random Forest interaction
context. Stabilization and ML assistance start OFF. The project has no
established clinical efficacy or production-readiness claim.

## Get started

Start with the [developer handover](docs/DEVELOPER_HANDOVER.md). Follow the [developer setup guide](07_DESKTOP_APPLICATION/DEVELOPER_SETUP.md)
for a fresh Windows checkout, the separately supplied model, tests and builds.
The [architecture](docs/ARCHITECTURE.md) explains the research and runtime
flows. The [project audit](AUDIT/PROJECT_AUDIT.md) records evidence and
limitations, and the [ML integration plan](AUDIT/ML_INTEGRATION_PLAN.md)
tracks remaining work.

## Repository

| Directory | Purpose |
| --- | --- |
| 01_DATA_COLLECTION | Browser collector and FastAPI service |
| 02_DATA_CLEANING | Cleaning scripts and local input conventions |
| 03_SYNTHETIC_TREMOR_GENERATION | Synthetic generation and validation |
| 04_DATA_VALIDATION | Signal and spatial validation |
| 05_ML_MODELS | Feature schema, windowing, training and evaluation |
| 06_ADAPTIVE_KALMAN_FILTER | Filters, context policy and Windows I/O |
| 07_DESKTOP_APPLICATION | Tray UI, asynchronous inference and packaging |
| docs | Research evidence, decisions and architecture |
| AUDIT | Current integration status and verification history |
| scripts, requirements, tests | Shared setup, build and portable checks |

The browser collector is separate from the desktop runtime. Research data and
large model files may be absent from a clone. Obtain authorized inputs from
the data or model owner before reproducing a run. Preserve provenance and
consent records. Historical results do not establish clinical effectiveness.

The RobustPDx reference is described in
[Tumpa et al., Scientific Data](https://doi.org/10.1038/s41597-026-08118-x).
See the [research evidence register](docs/RESEARCH_EVIDENCE_REGISTER.md) for
the scope and limits of the evidence.

## Development

Use the assigned feature branch and inspect Git status before making changes.
Run .\scripts\setup.ps1 from the repository root, then
.\scripts\run_desktop.ps1. Model installation is optional for basic
stabilization. The standalone build requires the approved local model.

Generated builds, logs, private data and local model artifacts must not be
added to Git. Retain historical research evidence and review its distribution
rights before sharing. See [the documentation index](docs/README.md) for
historical records and module-specific instructions.
