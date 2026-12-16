# TremorShield 🖱️🛡️

### An Adaptive Context-Aware Cursor Stabilization Framework

TremorShield is an assistive technology project designed to improve computer accessibility for individuals experiencing hand tremors and motor impairments.

**Current status:** the repository contains code through the machine-learning classification phase. The Adaptive Kalman Filter is in progress; desktop real-time processing is not completed. The website is a static preview. No cursor stabilization runtime is currently available.

**Primary project handoff:** [TREMORSHIELD_MASTER_PROJECT_DOCUMENTATION.md](TREMORSHIELD_MASTER_PROJECT_DOCUMENTATION.md) consolidates the current architecture, evidence, limitations, ML integration status and next-step guidance. Phase READMEs and audit reports remain supporting records.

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
* A public website for accessing and downloading the application.

The ultimate objective is to develop an accessible desktop solution that can adapt cursor behaviour to different interaction requirements.

---

## System Architecture

The project is organized into eight major development phases.

| Phase | Module                      | Description                                                                                     |
| ----- | --------------------------- | ----------------------------------------------------------------------------------------------- |
| 01    | Data Collection             | Collects mouse movement and interaction data.                                                   |
| 02    | Data Cleaning               | Processes collected data and prepares it for subsequent stages.                                 |
| 03    | Synthetic Tremor Generation | Generates synthetic tremor patterns for experimentation and model development.                  |
| 04    | Data Validation             | Evaluates generated data using signal, spatial and statistical validation techniques.           |
| 05    | ML Models                   | Develops and evaluates machine learning models for interaction classification.                  |
| 06    | Adaptive Kalman Filter      | Planned context-aware filtering; implementation is in progress and not complete.                 |
| 07    | Desktop Application         | Planned integration; real-time processing is not complete.                                      |
| 08    | Website                     | Static preview; not connected to a running desktop application.                                  |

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
          User Interface
                 ^
                 |
          Download Website
```

---

## Repository Structure

The repository has eight numbered phase folders. The current checkout contains implementation code through the ML phase; phases 06–08 are placeholders or previews. A legacy, untracked `05_ML_MODALS/data/` directory also exists locally; it is a misspelled duplicate data location, not a separate project phase.

01_DATA_COLLECTION/
02_DATA_CLEANING/
03_SYNTHETIC_TREMOR_GENERATION/
04_DATA_VALIDATION/
05_ML_MODELS/        ML feature code, data, experiments and results
06_ADAPTIVE_KALMAN_FILTER/
07_DESKTOP_APPLICATION/
08_WEBSITE/
docs/
src/                 README only; no shared Python implementation

See the [second repository audit](docs/SECOND_REPOSITORY_AUDIT.md) for current data availability, reproducibility issues, model artifact status, and validation findings. The earlier audit and remediation evidence are retained for history.
Use the [pre-next-phase fix checklist](docs/PRE_NEXT_PHASE_FIX_LIST.md) to track the work required before Adaptive Kalman Filter and desktop implementation.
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

The current experimental dataset is `05_ML_MODELS/data/windows/window_generation_corrected_20261215T161742Z/` (manifest SHA-256 `8ec4c2c62d7602e8f240d83b94025deb3ebbb39bd4c0b7cb988f8a9564aba14e`). It contains 103,991 training windows and 52,754 test windows, with clean and tremor test files kept separate and a combined test file. The current local experimental evaluation is `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/`. Both are experimental references; dataset integrity is verified, while upstream provenance, model provenance, and approval remain **UNVERIFIED**. The old 103,778/28,404 mixed-condition pair, five-class tables, screenshots, and their metrics are historical only and must not be used as the current baseline.

The active notebook is `05_ML_MODELS/experiments/canonical_four_model_training.ipynb`; the shared validator/trainer/evaluator scripts resolve to the corrected generation by default. The approved classes are `Navigation`, `Clicking`, `Dragging`, and `Idle`, and the contract is `05_ML_MODELS/models/ml_schema.json`. The inference gate remains unchanged and rejects unverified artifacts. Raw-to-clean lineage and trusted approval still block production ML integration.
### 06. Adaptive Kalman Filter Integration

**Status: In progress; not completed.** This phase currently contains placeholder folders and documentation, but no adaptive filter implementation source. The intended work is to reduce tremor-related cursor fluctuations while preserving intentional movement, then integrate context from the ML phase.
### 07. Desktop Application

**Status: In progress; real-time processing is not completed.** The phase currently contains placeholder folders and documentation, without a desktop runtime implementation. Planned work includes cursor capture, ML integration, adaptive filtering, user controls, and packaging.
### 08. Website

The current website is a static HTML interface preview. It presents project information and a mockup, but does not connect its controls to a running desktop application. The stabilization engine and real-time processing are still in progress.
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
| Frontend                | HTML, CSS, JavaScript |
| Data Visualization      | Matplotlib            |
| Version Control         | Git and GitHub        |

Additional technologies may be introduced during adaptive filtering, desktop application development and website development.

---

## Project Status

| Phase | Current status |
| --- | --- |
| 01 Data Collection | Backend and browser collector source are present. |
| 02 Data Cleaning | Cleaner source is present; raw participant CSVs are not available for verification. |
| 03 Synthetic Tremor Generation | Cleaned input is present locally but ignored by Git (555,321 rows; 66 participants; SHA-256 recorded in the local manifest). Raw source files and consent/provenance are unavailable, so canonical status is unverified. |
| 04 Data Validation | Validator source and RobustPDx reference files are present; data licensing and reproducibility remain to be confirmed. |
| 05 ML Models | Corrected four-class feature generation and local experimental runs are documented. Generated dataset integrity is verified, while upstream raw-to-clean provenance and model approval remain unresolved; production inference is blocked. |
| 06 Adaptive Kalman Filter | Motion analysis, standard/adaptive filters, context policy, calibration/profile logic, replay, and Windows I/O source are present. Native hook and cursor-output behavior remain unverified. |
| 07 Desktop Application | Tray application, settings/calibration/profile/diagnostics screens, ML integration interfaces, and packaging definitions are present. Live model use and packaged Windows deployment remain unverified. |
| 08 Website | Static interface preview; not connected to the runtime application. |

Folder-level details and review findings are recorded in the README files throughout the repository. See [the audit](docs/REPOSITORY_AUDIT.md), [the detailed remediation report](docs/ML_PHASE_REMEDIATION_REPORT.md), [the data manifest](docs/LOCAL_DATASET_MANIFEST.md), and [the schema contract](docs/DATA_AND_ML_SCHEMA_CONTRACT.md).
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

### Validate the current ML dataset (PowerShell)

Run from the repository root. This verifies the corrected generation without changing it. `-B` prevents Python bytecode writes.

```powershell
.\.venv\Scripts\python.exe -B 05_ML_MODELS/scripts/validate_dataset.py
```

The completed local experimental results are recorded under `05_ML_MODELS/data/training_runs/local_corrected_20261215T175528Z/`; validation does not train or overwrite anything. For a deliberately new experiment, use `05_ML_MODELS/scripts/train_models.py`, which uses the corrected generation by default and creates a new run directory. Do not use the older `train_all_4_models_task_classification.py` workflow or the 28,404-row historical test data as the current baseline. The earlier synthetic-generation/windowing commands are historical documentation, not the active ML reference workflow.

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
* Website-based application distribution.
* Usability testing and performance evaluation.

---

## Project Repository

**GitHub:** https://github.com/ryukkz/TremorShield

---

## Vision

TremorShield aims to make everyday computer interaction more accessible by developing an intelligent cursor stabilization system that adapts to the user's movement and interaction requirements.

The long-term vision is to provide a practical, customizable and user-friendly assistive technology solution that helps individuals with motor impairments interact with computers more comfortably and confidently.