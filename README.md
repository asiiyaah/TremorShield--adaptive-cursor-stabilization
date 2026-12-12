# TremorShield 🖱️🛡️

### An Adaptive Context-Aware Cursor Stabilization Framework

TremorShield is an assistive technology project designed to improve computer accessibility for individuals experiencing hand tremors and motor impairments.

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
| 06    | Adaptive Kalman Filter      | Integrates adaptive filtering for context-aware cursor stabilization.                           |
| 07    | Desktop Application         | Provides the integrated cursor stabilization system through an installable desktop application. |
| 08    | Website                     | Provides project information and a platform for downloading the desktop application.            |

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

The repository has eight numbered phase folders. The current checkout contains implementation code through the ML phase; phases 06–08 are placeholders or previews. There is no separate `05_ML_MODALS` folder in this checkout.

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

See [the repository audit](docs/REPOSITORY_AUDIT.md) for data availability, reproducibility issues, saved ML artifact limitations, and validation findings.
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

This phase contains scripts/final_clean.py and a placeholder data folder. The script expects data/raw inputs and writes to output folders named final clean and final combine; the expected raw folder is not present in this repository snapshot. The cleaning code is present, but its current paths and end-to-end run have not been verified.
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

The current processed train and test tables have 103,778 × 47 and 28,404 × 47 dimensions, with matching columns. The observed labels are clicking, dragging, idle, navigation, and target_selection. Nine held/button fields expected by an earlier input contract are missing, so the current files do not match that 56-column, four-label contract. See 05_ML_MODELS/README.md for the folder inventory and path findings.

The primary trainer reads data/final/windows/train_ml_features.csv and test_ml_features.csv, generated by the windowing stage. Older tables in data/processed have a different schema and are not the inputs for this end-to-end flow. The trainer writes metrics and plots to its current working directory.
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
| 02 Data Cleaning | Cleaning script present; configured raw input folder is missing. |
| 03 Synthetic Tremor Generation | Pipeline source and generated data are present; default input path needs checking. |
| 04 Data Validation | Validation source is present; imports and default paths need checking. |
| 05 ML Models | Feature code and saved results are present; current data schema/labels and script paths are inconsistent. |
| 06 Adaptive Kalman Filter | In progress; implementation not completed. |
| 07 Desktop Application | In progress; real-time processing not completed. |
| 08 Website | Static interface preview; not connected to the runtime application. |

Folder-level details and review findings are recorded in the README files throughout the repository.
## Getting Started

### Clone the Repository

```bash
git clone https://github.com/ryukkz/TremorShield.git
```

```bash
cd TremorShield
```

### Set Up the Machine Learning Environment

Navigate to the ML models module:

```bash
cd 05_ML_MODELS
```

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Individual modules may have their own dependencies and execution instructions. Refer to their respective documentation before running the pipelines.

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
