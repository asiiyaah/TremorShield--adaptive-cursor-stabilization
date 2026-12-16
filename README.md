# TremorShield 🖱️🛡️

### An Adaptive Context-Aware Cursor Stabilization Framework

TremorShield is an assistive technology project designed to improve computer accessibility for individuals experiencing hand tremors and motor impairments.

**Current status:** source and portable tests exist for Phase 06 filtering/analysis and Phase 07 tray application, with a Windows I/O prototype and packaging definitions. Native hooks/cursor output, a built installer, live ML integration and real-user efficacy remain unverified or incomplete. Stabilization starts OFF. The public website preview is excluded from scope. See [the combined repository audit](AUDIT/PROJECT_AUDIT.md) and [ML integration plan](AUDIT/ML_INTEGRATION_PLAN.md).

**Primary project handoff:** use the [repository audit](AUDIT/PROJECT_AUDIT.md) for implementation, risk, and verification status, and the [ML integration plan](AUDIT/ML_INTEGRATION_PLAN.md) for teammate inputs, model delivery, coordinate compatibility, and acceptance gates. Research evidence remains in the research foundation and evidence register.

The system aims to provide smoother, more controlled and stable cursor movement by combining machine learning-based interaction recognition with an adaptive Kalman filtering approach.

Unlike conventional cursor stabilization techniques that apply the same filtering behaviour continuously, TremorShield aims to adapt cursor stabilization according to the user's movement patterns and interaction context.

---

## Project Overview

People experiencing hand tremors may find everyday computer interactions challenging, particularly when performing tasks that require precise cursor movements, such as clicking small targets, selecting text, dragging objects and navigating interfaces.

TremorShield addresses this challenge through a modular framework consisting of:

* Mouse interaction data collection.
* Data cleaning and preprocessing.
* Synthetic tremor generation.
* Data validation and analysis.
* Machine learning-based interaction classification.
* Adaptive Kalman filter integration.
* A downloadable desktop application.

The ultimate objective is to develop an accessible desktop solution that can adapt cursor behaviour to different interaction requirements.

---

## System Architecture

The in-scope project is organized into seven implementation phases. The former Phase 08 static website preview is excluded from the final deliverable.

| Phase | Module                      | Description                                                                                     |
| ----- | --------------------------- | ----------------------------------------------------------------------------------------------- |
| 01    | Data Collection             | Collects mouse movement and interaction data.                                                   |
| 02    | Data Cleaning               | Processes collected data and prepares it for subsequent stages.                                 |
| 03    | Synthetic Tremor Generation | Generates synthetic tremor patterns for experimentation and model development.                  |
| 04    | Data Validation             | Evaluates generated data using signal, spatial and statistical validation techniques.           |
| 05    | ML Models                   | Develops and evaluates machine learning models for interaction classification.                  |
| 06    | Adaptive Kalman Filter      | Filtering, context policy, calibration, replay and optional Windows I/O source; native behavior unverified. |
| 07    | Desktop Application         | Tray UI, settings, calibration/profile screens and packaging definitions; live ML and native Windows use unverified. |

### Overall Workflow

```text
       Mouse Interaction Data
                 |
                 v
          Data Collection
                 |
                 v
           Data Cleaning
                 |
                 v
     Synthetic Tremor Generation
                 |
                 v
          Data Validation
                 |
                 v
       Machine Learning Models
                 |
                 v
     Adaptive Kalman Integration
                 |
                 v
           Desktop Application
                  |
                  v
       Desktop User Interface
```

---

## Repository Structure

The in-scope repository has seven numbered phase folders. Phases 01–07 contain source. The static Phase 08 website preview is excluded and removed; Phase 01's browser collector remains part of the research data-collection pipeline. Phases 06–07 include portable tests, while native Windows behavior and ML-backed desktop operation remain unverified.

01_DATA_COLLECTION/
02_DATA_CLEANING/
03_SYNTHETIC_TREMOR_GENERATION/
04_DATA_VALIDATION/
05_ML_MODELS/        ML feature code, data, experiments and results
06_ADAPTIVE_KALMAN_FILTER/
07_DESKTOP_APPLICATION/
docs/

Supporting research, data-provenance, and implementation records remain under `docs/` and the Phase 04/05 evidence directories. Current data availability and integration status are summarized in AUDIT/PROJECT_AUDIT.md.
For current integration readiness and next work, use the [combined audit](AUDIT/PROJECT_AUDIT.md) and [ML integration plan](AUDIT/ML_INTEGRATION_PLAN.md).
## Development Phases

### 01. Data Collection

This phase focuses on collecting mouse interaction data through a web-based data collection interface.

The collection system records mouse-related information, including:

* Cursor coordinates.
* Movement direction.
* Displacement.
* Velocity.
* Acceleration.
* Button interactions.
* Clicking and dragging events.
* Task and session information.
* Target-related information.

The collected information provides the foundation for subsequent preprocessing and model development.

**Technology:** Python, FastAPI, WebSockets, HTML, CSS and JavaScript.

### 02. Data Cleaning

This phase contains `scripts/final_clean.py`. Its expected `data/raw/` folder has no participant CSVs, so cleaning and row-removal counts cannot be verified against source data.
### 03. Synthetic Tremor Generation

This phase focuses on generating synthetic tremor patterns and incorporating them into cursor movement data.

The synthetic generation pipeline supports experimentation with different tremor characteristics and movement conditions.

Its responsibilities include:

* Loading and preparing input data.
* Participant anonymization.
* Data splitting.
* Synthetic tremor modelling.
* Tremor injection into movement trajectories.
* Feature generation.
* Exporting processed datasets.

### 04. Data Validation

This phase evaluates the generated data to determine whether the synthetic tremor patterns and movement characteristics are consistent with the intended modelling requirements.

Validation includes:

* Signal-level validation.
* Spatial movement validation.
* Statistical comparison.
* Reference-based movement analysis.
* Validation reporting.

RobustPDX reference data is used for movement and spatial validation where available. This does not make Parkinson's disease diagnosis or prediction a function of TremorShield.

The raw RobustPDX CSV and field dictionary are stored in `04_DATA_VALIDATION/data/robustpdx/raw/`; the feature export and its dictionary are in `features/`. The validator uses the raw point sequences to recompute spatial summaries. The separate feature export is retained for reference and is not currently an input to that validation code.

We acknowledge the creators of the **RobustPDx dataset** for making their research and data available to the research community. The dataset is used in TremorShield as a reference for movement and spatial validation.

**Reference:** Tumpa et al. (2026), *RobustPDx: A Structured Web-Based Parkinson’s Assessment Dataset and Benchmark for AI Robustness to Device Type and Handedness*, Scientific Data. https://doi.org/10.1038/s41597-026-08118-x


### 05. Machine Learning Models

This phase contains window feature processing, task-classification training, diagnostics, experiments, and saved results.

The older dataset and results reports name a corrected 2026-12-15 generation and a local run, but those dated paths are absent from this integration checkout. The schema defines Navigation, Clicking, Dragging and Idle with 46 ordered features; currently available inputs and their provenance are described in [the local dataset manifest](docs/LOCAL_DATASET_MANIFEST.md) and [the current audit](AUDIT/PROJECT_AUDIT.md). Do not use absent paths as validation defaults or claim training reproduction from older tracked tables. Production inference remains blocked on verified inputs and an approved artifact. See 05_ML_MODELS/README.md.

### 06. Adaptive Kalman Filter Integration

**Status: portable filtering and calibration source implemented; native Windows behavior unverified.** See the [Phase 06 README](06_ADAPTIVE_KALMAN_FILTER/README.md). Synthetic results are not user-efficacy evidence.
### 07. Desktop Application

**Status: desktop source and packaging definitions present; native operation and built package unverified.** The desktop currently has no production feature-window builder or live model wiring. See the [Phase 07 README](07_DESKTOP_APPLICATION/README.md).
## Technology Stack

The project currently uses or is intended to use the following technologies.

| Category                | Technologies          |
| ----------------------- | --------------------- |
| Programming Language    | Python                |
| Machine Learning        | Scikit-learn          |
| Data Processing         | Pandas, NumPy         |
| Scientific Computing    | SciPy                 |
| Backend                 | FastAPI               |
| Real-Time Communication | WebSockets            |
| Data collection client  | HTML, CSS, JavaScript |
| Data Visualization      | Matplotlib            |
| Version Control         | Git and GitHub        |

The browser client is retained for data collection. The excluded website preview had no shared runtime or Python dependencies.

---

## Project Status

| Phase | Current status |
| --- | --- |
| 01 Data Collection | Backend and browser collector source are present. |
| 02 Data Cleaning | Cleaner source is present; raw participant CSVs are not available for verification. |
| 03 Synthetic Tremor Generation | Generator source is present; its data directory is absent from this integration checkout. Raw-source lineage and consent remain unresolved. |
| 04 Data Validation | Validator source and RobustPDx reference files are present; data licensing and reproducibility remain to be confirmed. |
| 05 ML Models | Offline schema/windowing/training/inference source exists. Corrected dated data/run paths are absent here; artifact provenance/approval and production inference remain unresolved. |
| 06 Adaptive Kalman Filter | Motion analysis, standard/adaptive filters, context policy, calibration/profile logic, replay, and Windows I/O source are present. Native hook and cursor-output behavior remain unverified. |
| 07 Desktop Application | Tray application, settings/calibration/profile/diagnostics screens, ML integration interfaces, and packaging definitions are present. Live model use and packaged Windows deployment remain unverified. |

Folder-level detail is in phase READMEs. See [the current integration audit](AUDIT/PROJECT_AUDIT.md), [ML integration plan](AUDIT/ML_INTEGRATION_PLAN.md), and the [research evidence register](docs/RESEARCH_EVIDENCE_REGISTER.md). The [dataset manifest](docs/LOCAL_DATASET_MANIFEST.md) records the inspected local snapshot and its evidence limits.
## Getting Started

### Clone the Repository

```bash
git clone https://github.com/ryukkz/TremorShield.git
```

```bash
cd TremorShield
```

### Set Up the Shared Python Environment

From the repository root, create the project-wide Python 3.12 environment:

```powershell
py -3.12 -B -m venv .venv
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -B -m pip install -r requirements-lock.txt
```

Alternatively, run `scripts/setup.ps1` to initialize the root environment and verify package consistency. The root `requirements/` files keep module dependency groups organized; phase-level requirement files remain compatibility entry points. Do not create phase-specific virtual environments.

Portable tests use the same environment:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -B -m unittest discover -s 06_ADAPTIVE_KALMAN_FILTER/tests -v
.\.venv\Scripts\python.exe -B -m unittest discover -s 07_DESKTOP_APPLICATION/tests -v
```

Native Windows hook tests remain opt-in. These portable test commands do not activate cursor output. For setup details, application launch, ML integration status, and troubleshooting, see the [Developer Setup Guide](07_DESKTOP_APPLICATION/DEVELOPER_SETUP.md).

For a minimal inference-only environment, install `05_ML_MODELS/requirements-runtime.txt` into the active environment. Inference accepts only model artifacts with an approved provenance manifest and matching checksum/schema. The currently supplied model files lack qualifying manifests and are not approved for use through the service.

### ML dataset availability

The corrected generation and local training run named in older documentation are absent from this integration checkout. Verify the exact inputs and manifest before running validation or training. Do not claim current dataset reproduction from the older tracked feature tables. See [Phase 05 status](05_ML_MODELS/README.md) and the [audit](AUDIT/PROJECT_AUDIT.md).

## Repository Guidelines

To maintain a clean and manageable project:

* Keep each development phase within its designated directory.
* Separate source code, datasets, model outputs and documentation.
* Maintain individual directories for each machine learning model.
* Store model-specific metrics and evaluation results alongside the corresponding model.
* Avoid committing temporary files, unnecessary logs and generated cache files.
* Keep large datasets and model artifacts organized separately from source code.
* Document changes when integrating different modules.

---

## Future Scope

Future development will focus on completing the end-to-end TremorShield system.

Potential improvements include:

* More advanced tremor estimation.
* Improved adaptive filtering techniques.
* Real-time context-aware cursor stabilization.
* Personalized stabilization settings.
* Cross-platform desktop support.
* Installer and executable generation.
* Usability testing and performance evaluation.

---

## Project Repository

**GitHub:** https://github.com/ryukkz/TremorShield

---

## Vision

TremorShield aims to make everyday computer interaction more accessible by developing an intelligent cursor stabilization system that adapts to the user's movement and interaction requirements.

The long-term vision is to provide a practical, customizable and user-friendly assistive technology solution that helps individuals with motor impairments interact with computers more comfortably and confidently.
