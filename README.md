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

The verified condition-separated window run contains 105,219 train windows (53 participants) and 53,692 test windows (13 participants), 46 ordered features, and the four approved labels. This is separate from an older 103,778/28,404 feature pair and its screenshot-matching evaluation. Separate processed tables with a fifth `target_selection` label are historical. The source archive is already cleaned/combined; raw source provenance, consent, and canonical approval remain unknown.

The ML flow is synthetic generation → windowing → classification. The approved outputs are `Navigation`, `Clicking`, `Dragging`, and `Idle`; the central feature/label/window contract is `05_ML_MODELS/models/ml_schema.json`. The trainer requires explicit train/test paths, checks participant separation and exact feature order, and writes metrics, plots, fitted pipelines, and an integrity manifest to a new run directory. The four existing model files have no trusted training manifests and are refused by the new checksum-gated local inference interface. Historical screenshot metrics use a different 28,404-row test set and are not canonical results for the 53,692-window run. Data provenance and model training lineage still block ML integration readiness.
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
| 05 ML Models | Four-label train/test window-feature CSVs are present locally and participant-disjoint (53/13 participants), but their generation lineage is unverified. The processed CSVs and historical metrics include five labels. All four supplied model files are present locally; their provenance and verified run manifests are incomplete. |
| 06 Adaptive Kalman Filter | In progress; implementation not completed. |
| 07 Desktop Application | In progress; real-time processing not completed. |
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

### Set Up the Machine Learning Environment

From the repository root, create a virtual environment:

```bash
python -B -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
python -B -m pip install -r 05_ML_MODELS/requirements-lock.txt
```

For a local inference-only environment, install the minimal pinned dependencies with:

```powershell
python -B -m pip install -r 05_ML_MODELS/requirements-runtime.txt
```

Inference accepts only model artifacts with an approved provenance manifest and matching checksum/schema. The currently supplied model files have no such manifests and are not yet approved for use through the new service.

### Run the data-to-ML flow (PowerShell)

Run these from the repository root. Each run uses fresh output folders so previously generated results are not overwritten. `-B` prevents Python bytecode writes.

```powershell
$runId = Get-Date -Format 'yyyyMMdd_HHmmss'
$generated = "03_SYNTHETIC_TREMOR_GENERATION/data/runs/$runId"
$windows = "05_ML_MODELS/runs/windowing_$runId"
$results = "05_ML_MODELS/runs/models_$runId"

python -B "03_SYNTHETIC_TREMOR_GENERATION/scripts/run_pipeline.py" `
  --input "03_SYNTHETIC_TREMOR_GENERATION/data/all_participants_cleaned.csv" `
  --timestamp-unit seconds `
  --outdir $generated
if ($LASTEXITCODE -ne 0) { throw 'Synthetic data pipeline failed' }

python -B "05_ML_MODELS/common/windowing.py" `
  --train "$generated/train_combined.csv" `
  --test "$generated/test_combined.csv" `
  --train-timestamp-unit seconds `
  --test-timestamp-unit seconds `
  --outdir $windows
if ($LASTEXITCODE -ne 0) { throw 'Windowing failed' }

python -B "05_ML_MODELS/scripts/train_all_4_models_task_classification.py" `
  --train "$windows/train_ml_features.csv" `
  --test "$windows/test_ml_features.csv" `
  --outdir $results
if ($LASTEXITCODE -ne 0) { throw 'ML training failed' }
```

The pipeline and windowing steps can take several minutes on the full dataset. Output paths must be new or empty.

---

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
