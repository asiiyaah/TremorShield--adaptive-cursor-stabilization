"""Integrity-gated experimental training and evaluation for TremorShield."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import LinearSVC


ML_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ML_ROOT.parent
DEFAULT_GENERATION = ML_ROOT / "data" / "windows" / "window_generation_corrected_20261215T161742Z"
DEFAULT_RUNS_ROOT = ML_ROOT / "data" / "training_runs"
METADATA_COLUMNS = (
    "window_id", "split", "participant_id", "session_id", "trial_id",
    "original_task", "label", "tremor_status", "window_start_sec", "window_end_sec",
)
APPROVED_TASK_MAPPING = {
    "fast": "Navigation", "normal": "Navigation", "slow": "Navigation",
    "click": "Clicking", "double_click": "Clicking", "precision": "Clicking",
    "target_selection": "Clicking", "drag": "Dragging", "idle": "Idle",
}
REFERENCE_RESULTS = {
    "Random Forest": {"accuracy": 0.9463, "balanced_accuracy": 0.9284, "macro_f1": 0.9396, "dragging_recall": 0.8049},
    "KNN": {"accuracy": 0.8553, "balanced_accuracy": 0.7975, "macro_f1": 0.8083, "dragging_recall": 0.4056},
    "Logistic Regression": {"accuracy": 0.9291, "balanced_accuracy": 0.9113, "macro_f1": 0.9202, "dragging_recall": 0.7713},
    "SVM": {"accuracy": 0.9313, "balanced_accuracy": 0.9087, "macro_f1": 0.9217, "dragging_recall": 0.7468},
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_json_hash(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def _hash_and_check(path: Path, expected: str, description: str) -> str:
    if not path.is_file():
        raise FileNotFoundError(f"Missing {description}: {path}")
    actual = sha256_file(path)
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {description}: expected {expected}, got {actual}")
    return actual


def _git_context() -> tuple[str | None, bool | None]:
    safe = f"safe.directory={REPO_ROOT.as_posix()}"
    try:
        revision = subprocess.check_output(
            ["git", "-c", safe, "rev-parse", "HEAD"], cwd=REPO_ROOT,
            text=True, stderr=subprocess.DEVNULL,
        ).strip()
        if len(revision) != 40:
            revision = None
        status = subprocess.check_output(
            ["git", "-c", safe, "status", "--porcelain=v1", "--untracked-files=all"],
            cwd=REPO_ROOT, text=True, stderr=subprocess.DEVNULL,
        )
        return revision, bool(status.strip())
    except (OSError, subprocess.CalledProcessError):
        return None, None


def _expected_schema() -> tuple[list[str], dict[str, Any], str, str]:
    columns_path = ML_ROOT / "models" / "feature_columns.json"
    ml_schema_path = ML_ROOT / "models" / "ml_schema.json"
    feature_columns = json.loads(columns_path.read_text(encoding="utf-8"))
    if not isinstance(feature_columns, list) or len(feature_columns) != 46:
        raise ValueError("feature_columns.json must contain the ordered 46-feature list.")
    ml_schema = load_json(ml_schema_path)
    if ml_schema.get("class_labels") != ["Navigation", "Clicking", "Dragging", "Idle"]:
        raise ValueError("ml_schema.json class order differs from the approved four-class order.")
    if ml_schema.get("task_mapping") != APPROVED_TASK_MAPPING:
        raise ValueError("ml_schema.json task mapping differs from the approved mapping.")
    if ml_schema.get("feature_columns_sha256") != sha256_file(columns_path):
        raise ValueError("ml_schema.json does not pin the current feature_columns.json bytes.")
    return feature_columns, ml_schema, sha256_file(columns_path), sha256_file(ml_schema_path)


def validate_generation(generation_dir: Path = DEFAULT_GENERATION) -> dict[str, Any]:
    """Recheck generation hashes, schema, splits, conditions and feature values."""
    generation_dir = Path(generation_dir).resolve()
    manifest_path = generation_dir / "generation_manifest.json"
    manifest = load_json(manifest_path)
    checked_hashes: dict[str, str] = {}
    for split_name, record in manifest.get("inputs", {}).items():
        source = Path(record["input_path"])
        checked_hashes[f"input:{split_name}"] = _hash_and_check(
            source, record["input_sha256"], f"generation input {split_name}"
        )
    for name, record in manifest.get("outputs", {}).items():
        checked_hashes[f"output:{name}"] = _hash_and_check(
            generation_dir / name, record["sha256"], f"generation output {name}"
        )

    feature_columns, ml_schema, feature_hash, ml_schema_hash = _expected_schema()
    feature_record = manifest.get("feature_schema", {})
    if feature_record.get("feature_columns_sha256") != feature_hash:
        raise ValueError("Generation manifest feature-schema hash does not match the authoritative schema.")
    if feature_record.get("ml_schema_sha256") != ml_schema_hash:
        raise ValueError("Generation manifest label-schema hash does not match ml_schema.json.")
    if feature_record.get("ordered_features") != feature_columns:
        raise ValueError("Generation manifest feature ordering differs from feature_columns.json.")
    if manifest.get("class_mapping") != APPROVED_TASK_MAPPING:
        raise ValueError("Generation manifest task mapping differs from the approved mapping.")
    if manifest.get("class_labels") != ml_schema["class_labels"]:
        raise ValueError("Generation manifest class list/order differs from ml_schema.json.")
    event_validation = manifest.get("validation", {}).get("expanded_event_window_metadata", {})
    if event_validation.get("result") != "PASSED":
        raise ValueError("Manifest does not record a passing expanded-event/window validation.")

    names = {
        "train": "train_ml_features.csv",
        "clean": "test_clean_ml_features.csv",
        "tremor": "test_tremor_ml_features.csv",
        "combined": "test_ml_features.csv",
    }
    frames: dict[str, pd.DataFrame] = {}
    feature_missing_by_class: dict[str, dict[str, int]] = {}
    for key, filename in names.items():
        frame = pd.read_csv(generation_dir / filename)
        if list(frame.columns[len(METADATA_COLUMNS):]) != feature_columns:
            raise ValueError(f"Feature order mismatch in {filename}.")
        if list(frame.columns[:len(METADATA_COLUMNS)]) != list(METADATA_COLUMNS):
            raise ValueError(f"Metadata prefix/order mismatch in {filename}.")
        if frame["label"].isna().any() or set(frame["label"].unique()) != set(ml_schema["class_labels"]):
            raise ValueError(f"{filename} does not contain exactly the four approved labels.")
        if frame["window_id"].isna().any() or frame["window_id"].duplicated().any():
            raise ValueError(f"{filename} has missing or duplicated window IDs.")
        if frame[["participant_id", "session_id", "trial_id", "original_task"]].isna().any().any():
            raise ValueError(f"{filename} has missing lineage metadata.")
        mapped = frame["original_task"].astype(str).map(APPROVED_TASK_MAPPING)
        if mapped.isna().any() or not mapped.eq(frame["label"]).all():
            raise ValueError(f"Original task to approved label mapping fails in {filename}.")
        condition_values = set(frame["tremor_status"].dropna().astype(int).unique())
        if key == "clean" and condition_values != {0}:
            raise ValueError("Clean test file must contain only tremor_status=0.")
        if key == "tremor" and condition_values != {1}:
            raise ValueError("Tremor test file must contain only tremor_status=1.")
        if key in ("train", "combined") and condition_values != {0, 1}:
            raise ValueError(f"{filename} must contain clean and tremor conditions.")
        values = frame.loc[:, feature_columns].to_numpy(dtype=np.float64, copy=False)
        if np.isinf(values).any():
            raise ValueError(f"Infinite feature values found in {filename}.")
        missing_columns = [c for c in feature_columns if frame[c].isna().any()]
        if any(c != "path_straightness" for c in missing_columns):
            raise ValueError(f"Unexpected missing feature(s) in {filename}: {missing_columns}")
        feature_missing_by_class[filename] = {
            label: int(frame.loc[frame["label"] == label, feature_columns].isna().any(axis=1).sum())
            for label in ml_schema["class_labels"]
        }
        frames[key] = frame

    train, clean, tremor, combined = (frames[k] for k in ("train", "clean", "tremor", "combined"))
    train_participants = set(train["participant_id"].astype(str))
    test_participants = set(combined["participant_id"].astype(str))
    if train_participants & test_participants:
        raise ValueError("Participant overlap exists between training and testing data.")
    clean_ids = set(clean["window_id"].astype(str))
    tremor_ids = set(tremor["window_id"].astype(str))
    combined_ids = set(combined["window_id"].astype(str))
    if clean_ids & tremor_ids:
        raise ValueError("Clean and tremor test window IDs overlap.")
    if clean_ids | tremor_ids != combined_ids:
        raise ValueError("Combined test window IDs are not exactly the clean/tremor union.")
    if not combined["tremor_status"].value_counts().to_dict().get(0) == len(clean):
        raise ValueError("Combined clean condition count differs from clean test file.")
    if combined["tremor_status"].value_counts().to_dict().get(1) != len(tremor):
        raise ValueError("Combined tremor condition count differs from tremor test file.")
    for label in ml_schema["class_labels"]:
        if int((clean["label"] == label).sum()) != int((tremor["label"] == label).sum()):
            raise ValueError(f"Clean/tremor test class counts differ for {label}.")

    input_hashes = {key: record["input_sha256"] for key, record in manifest["inputs"].items()}
    output_hashes = {key: record["sha256"] for key, record in manifest["outputs"].items()}
    return {
        "dataset_integrity_status": "VERIFIED",
        "upstream_provenance_status": "UNVERIFIED",
        "generation_name": generation_dir.name,
        "generation_dir": str(generation_dir),
        "generation_manifest_sha256": sha256_file(manifest_path),
        "input_hashes": input_hashes,
        "output_hashes": output_hashes,
        "checked_hash_count": len(checked_hashes),
        "feature_schema_sha256": feature_hash,
        "ml_schema_sha256": ml_schema_hash,
        "feature_order": feature_columns,
        "class_labels": ml_schema["class_labels"],
        "class_mapping": APPROVED_TASK_MAPPING,
        "counts": {
            "train_windows": len(train), "train_participants": len(train_participants),
            "test_windows": len(combined), "test_participants": len(test_participants),
            "clean_test_windows": len(clean), "tremor_test_windows": len(tremor),
            "participant_overlap": 0, "clean_tremor_window_id_overlap": 0,
        },
        "class_counts": {
            key: frame["label"].value_counts().reindex(ml_schema["class_labels"], fill_value=0).astype(int).to_dict()
            for key, frame in frames.items()
        },
        "condition_counts": {
            key: frame["tremor_status"].value_counts().sort_index().astype(int).to_dict()
            for key, frame in frames.items()
        },
        "missing_rows_by_class": feature_missing_by_class,
        "missing_cells": {
            key: int(frame.loc[:, feature_columns].isna().sum().sum())
            for key, frame in frames.items()
        },
        "infinite_values": 0,
        "expanded_event_window_validation": event_validation,
        "manifest_worktree_dirty": manifest.get("code", {}).get("working_tree_dirty", True),
        "frames": frames,
        "manifest": manifest,
        "ml_schema": ml_schema,
    }


def model_factories() -> dict[str, Any]:
    """Return the existing project configurations without hyperparameter changes."""
    return {
        "Random Forest": lambda: Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", RandomForestClassifier(
                n_estimators=300, max_depth=None, min_samples_split=2, min_samples_leaf=1,
                class_weight="balanced_subsample", random_state=42, n_jobs=-1,
            )),
        ]),
        "KNN": lambda: Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", KNeighborsClassifier(n_neighbors=5, n_jobs=-1)),
        ]),
        "Logistic Regression": lambda: Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("classifier", LogisticRegression(
                max_iter=1000, random_state=42, n_jobs=-1, class_weight="balanced",
            )),
        ]),
        "SVM": lambda: Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("classifier", LinearSVC(
                C=0.5, class_weight="balanced", random_state=42, max_iter=5000,
            )),
        ]),
    }


def score_predictions(y_true: pd.Series, y_pred: np.ndarray, classes: list[str]) -> dict[str, Any]:
    report = classification_report(
        y_true, y_pred, labels=classes, output_dict=True, zero_division=0,
    )
    return {
        "rows": int(len(y_true)),
        "class_labels": classes,
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y_true, y_pred)),
        "macro_precision": float(precision_score(y_true, y_pred, labels=classes, average="macro", zero_division=0)),
        "macro_recall": float(recall_score(y_true, y_pred, labels=classes, average="macro", zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=classes, average="macro", zero_division=0)),
        "weighted_precision": float(precision_score(y_true, y_pred, labels=classes, average="weighted", zero_division=0)),
        "weighted_recall": float(recall_score(y_true, y_pred, labels=classes, average="weighted", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, labels=classes, average="weighted", zero_division=0)),
        "per_class": report,
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=classes).tolist(),
    }


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def _model_slug(name: str) -> str:
    return name.lower().replace(" ", "_")


def _plot_evaluations(results: dict[str, dict[str, Any]], classes: list[str], run_dir: Path) -> list[str]:
    plot_dir = run_dir / "plots"
    confusion_dir = plot_dir / "confusion_matrices"
    confusion_dir.mkdir(parents=True, exist_ok=True)
    conditions = ["clean", "tremor", "combined"]
    model_names = list(results)
    created: list[str] = []
    for model_name, condition_results in results.items():
        for condition, metrics in condition_results.items():
            matrix = np.asarray(metrics["confusion_matrix"])
            fig, ax = plt.subplots(figsize=(6.5, 5.5))
            image = ax.imshow(matrix, cmap="Blues")
            ax.set(
                xticks=np.arange(len(classes)), yticks=np.arange(len(classes)),
                xticklabels=classes, yticklabels=classes,
                xlabel="Predicted class", ylabel="Actual class",
                title=f"{model_name} — {condition.title()} test",
            )
            plt.setp(ax.get_xticklabels(), rotation=25, ha="right", rotation_mode="anchor")
            threshold = matrix.max() / 2 if matrix.size else 0
            for row in range(matrix.shape[0]):
                for col in range(matrix.shape[1]):
                    ax.text(col, row, f"{matrix[row, col]:,}", ha="center", va="center",
                            color="white" if matrix[row, col] > threshold else "black", fontsize=8)
            fig.colorbar(image, ax=ax, fraction=0.046, pad=0.04)
            fig.tight_layout()
            path = confusion_dir / f"{_model_slug(model_name)}_{condition}.png"
            fig.savefig(path, dpi=150)
            plt.close(fig)
            created.append(str(path.relative_to(run_dir)))

    metrics_to_plot = ["accuracy", "balanced_accuracy", "macro_f1"]
    x = np.arange(len(model_names))
    width = 0.24
    fig, ax = plt.subplots(figsize=(11, 6))
    for index, metric in enumerate(metrics_to_plot):
        values = [results[name]["combined"][metric] for name in model_names]
        ax.bar(x + (index - 1) * width, values, width, label=metric.replace("_", " ").title())
    ax.set_xticks(x, model_names, rotation=15, ha="right")
    ax.set_ylim(0, 1)
    ax.set_ylabel("Score")
    ax.set_title("Combined test performance")
    ax.legend()
    fig.tight_layout()
    path = plot_dir / "combined_model_comparison.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    created.append(str(path.relative_to(run_dir)))

    class_metrics = ["Navigation", "Clicking", "Dragging", "Idle"]
    fig, ax = plt.subplots(figsize=(11, 6))
    width = 0.19
    model_x = np.arange(len(class_metrics))
    for index, model_name in enumerate(model_names):
        values = [results[model_name]["combined"]["per_class"][label]["recall"] for label in class_metrics]
        ax.bar(model_x + (index - (len(model_names) - 1) / 2) * width, values, width, label=model_name)
    ax.set_xticks(model_x, class_metrics)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Recall")
    ax.set_title("Per-class recall on combined test")
    ax.legend(ncols=2)
    fig.tight_layout()
    path = plot_dir / "combined_per_class_recall.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    created.append(str(path.relative_to(run_dir)))

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5), sharey=True)
    for ax, metric in zip(axes, ("macro_f1", "dragging_recall")):
        for model_name in model_names:
            values = [results[model_name][condition][metric] if metric != "dragging_recall"
                      else results[model_name][condition]["per_class"]["Dragging"]["recall"]
                      for condition in ("clean", "tremor", "combined")]
            ax.plot(["Clean", "Tremor", "Combined"], values, marker="o", label=model_name)
        ax.set_ylim(0, 1)
        ax.set_title("Macro F1" if metric == "macro_f1" else "Dragging recall")
        ax.set_ylabel("Score")
        ax.grid(True, alpha=0.25)
    axes[1].legend(ncols=2, fontsize=8)
    fig.suptitle("Clean, tremor and combined condition comparison")
    fig.tight_layout()
    path = plot_dir / "condition_comparison.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    created.append(str(path.relative_to(run_dir)))
    return created


def run_training(
    *, generation_dir: Path = DEFAULT_GENERATION, run_id: str,
    output_root: Path = DEFAULT_RUNS_ROOT, notebook_path: Path | None = None,
) -> dict[str, Any]:
    if not run_id or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.-" for ch in run_id):
        raise ValueError("run_id must contain only letters, digits, dot, underscore or hyphen.")
    run_dir = Path(output_root).resolve() / run_id
    if run_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing experiment run: {run_dir}")

    started_utc = datetime.now(timezone.utc).isoformat()
    started = time.perf_counter()
    validation = validate_generation(generation_dir)
    classes = validation["class_labels"]
    features = validation["feature_order"]
    frames = validation["frames"]
    train, clean, tremor, combined = (frames[k] for k in ("train", "clean", "tremor", "combined"))
    X_train = train.loc[:, features]
    y_train = train["label"]
    X_combined = combined.loc[:, features]
    if list(X_train.columns) != features or list(X_combined.columns) != features:
        raise ValueError("Exact approved feature order was not preserved in model inputs.")
    if "tremor_status" in X_train.columns or "original_task" in X_train.columns:
        raise ValueError("Metadata or tremor condition leaked into model features.")

    run_dir.mkdir(parents=True, exist_ok=False)
    _write_json(run_dir / "dataset_validation.json", {k: v for k, v in validation.items() if k not in ("frames", "manifest", "ml_schema")})
    _write_json(run_dir / "external_colab_reference_results.json", {
        "status": "EXTERNAL_COLAB_REFERENCE_RESULTS",
        "source": "owner-provided values in task; exact Colab source revision/configuration not independently verified",
        "dataset_integrity_status": "VERIFIED",
        "upstream_provenance_status": "UNVERIFIED",
        "results": REFERENCE_RESULTS,
    })

    revision, dirty = _git_context()
    if notebook_path is not None and Path(notebook_path).is_file():
        notebook_hash = notebook_source_hash(Path(notebook_path))
        notebook_relpath = Path(notebook_path).resolve().relative_to(REPO_ROOT).as_posix()
    else:
        notebook_hash = None
        notebook_relpath = None
    source_files = {
        "training_module": {"path": str(Path(__file__).resolve().relative_to(REPO_ROOT)), "sha256": sha256_file(Path(__file__))},
    }
    script_path = ML_ROOT / "scripts" / "train_models.py"
    if script_path.is_file():
        source_files["training_script"] = {"path": str(script_path.relative_to(REPO_ROOT)), "sha256": sha256_file(script_path)}
    if notebook_relpath:
        source_files["notebook"] = {"path": notebook_relpath, "source_sha256": notebook_hash}

    result: dict[str, dict[str, Any]] = {}
    model_files = {
        "Random Forest": ("random_forest", "random_forest.joblib"),
        "KNN": ("knn", "knn.joblib"),
        "Logistic Regression": ("logistic_regression", "linear_regression_(logistic).joblib"),
        "SVM": ("svm", "svm.joblib"),
    }
    metric_rows: list[dict[str, Any]] = []
    per_class_rows: list[dict[str, Any]] = []
    for name, factory in model_factories().items():
        model_started = time.perf_counter()
        print(f"TRAINING {name}", flush=True)
        estimator = factory()
        estimator.fit(X_train, y_train)
        classifier_classes = set(estimator.named_steps["classifier"].classes_)
        if classifier_classes != set(classes):
            raise ValueError(f"Trained model {name} has unexpected classes: {classifier_classes}")
        predictions = estimator.predict(X_combined)
        condition_masks = {
            "clean": combined["tremor_status"].to_numpy() == 0,
            "tremor": combined["tremor_status"].to_numpy() == 1,
            "combined": np.ones(len(combined), dtype=bool),
        }
        result[name] = {}
        for condition, mask in condition_masks.items():
            y_true = combined.loc[mask, "label"]
            y_pred = predictions[mask]
            metrics = score_predictions(y_true, y_pred, classes)
            result[name][condition] = metrics
            class_report = metrics["per_class"]
            for class_name in classes:
                row = class_report[class_name]
                per_class_rows.append({
                    "model": name, "condition": condition, "class": class_name,
                    "precision": row["precision"], "recall": row["recall"],
                    "f1": row["f1-score"], "support": int(row["support"]),
                })
            metric_rows.append({
                "model": name, "condition": condition, "rows": metrics["rows"],
                **{k: metrics[k] for k in (
                    "accuracy", "balanced_accuracy", "macro_precision", "macro_recall", "macro_f1",
                    "weighted_precision", "weighted_recall", "weighted_f1",
                )},
            })
            print(
                f"  {condition}: accuracy={metrics['accuracy']:.6f}; "
                f"balanced_accuracy={metrics['balanced_accuracy']:.6f}; "
                f"macro_f1={metrics['macro_f1']:.6f}; "
                f"dragging_recall={class_report['Dragging']['recall']:.6f}", flush=True,
            )
        del predictions

        model_dir = run_dir / "models" / model_files[name][0]
        model_dir.mkdir(parents=True, exist_ok=False)
        artifact_path = model_dir / model_files[name][1]
        joblib.dump(estimator, artifact_path, compress=3)
        imputer = estimator.named_steps["imputer"]
        prep = {"feature_order": features, "imputer_medians": imputer.statistics_.astype(float).tolist()}
        if "scaler" in estimator.named_steps:
            prep["scaler_mean"] = estimator.named_steps["scaler"].mean_.astype(float).tolist()
            prep["scaler_scale"] = estimator.named_steps["scaler"].scale_.astype(float).tolist()
        prep_path = model_dir / "preprocessing_parameters.json"
        _write_json(prep_path, prep)
        artifact_hash = sha256_file(artifact_path)
        prep_hash = sha256_file(prep_path)
        model_name_params = estimator.named_steps["classifier"].get_params(deep=False)
        run_manifest = {
            "manifest_version": "2.0.0",
            "model_name": name,
            "model_version": run_id,
            "run_id": run_id,
            "training_run_id": run_id,
            "dataset_identifier": f"{validation['generation_name']}/train_ml_features.csv",
            "dataset_integrity_status": "VERIFIED",
            "upstream_provenance_status": "UNVERIFIED",
            "dataset_generation_manifest_sha256": validation["generation_manifest_sha256"],
            "training_dataset_sha256": validation["output_hashes"]["train_ml_features.csv"],
            "training_sha256": validation["output_hashes"]["train_ml_features.csv"],
            "test_sha256": validation["output_hashes"]["test_ml_features.csv"],
            "test_condition_files": {
                "clean": {"path": "test_clean_ml_features.csv", "sha256": validation["output_hashes"]["test_clean_ml_features.csv"]},
                "tremor": {"path": "test_tremor_ml_features.csv", "sha256": validation["output_hashes"]["test_tremor_ml_features.csv"]},
            },
            "training_file": "train_ml_features.csv",
            "test_file": "test_ml_features.csv",
            "training_configuration": {
                "estimator": name,
                "parameters": model_name_params,
                "preprocessing": "SimpleImputer(strategy=median), fit only on training data" + ("; StandardScaler, fit only on training data" if "scaler" in estimator.named_steps else ""),
                "feature_count": len(features), "feature_order": features,
                "metadata_excluded": list(METADATA_COLUMNS), "target_column": "label",
                "random_state": 42,
                "tremor_status_usage": "condition grouping/evaluation only; excluded from model inputs and target",
                "original_task_preserved": True,
            },
            "evaluation": result[name],
            "package_versions": {
                "python": platform.python_version(), "numpy": np.__version__,
                "pandas": pd.__version__, "scikit-learn": sklearn.__version__,
                "joblib": joblib.__version__,
            },
            "approval_status": "UNVERIFIED",
            "provenance_status": "UNVERIFIED",
            "feature_schema_version": validation["ml_schema"]["feature_schema_version"],
            "label_schema_version": validation["ml_schema"]["label_schema_version"],
            "feature_schema_sha256": validation["feature_schema_sha256"],
            "feature_order": features,
            "class_labels": classes,
            "class_mapping": APPROVED_TASK_MAPPING,
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "source_revision": revision,
            "working_tree_dirty": dirty,
            "source_files": source_files,
            "training_notebook_path": notebook_relpath,
            "training_notebook_source_sha256": notebook_hash,
            "training_rows": int(len(train)), "test_rows": int(len(combined)),
            "train_participant_count": len(set(train["participant_id"].astype(str))),
            "test_participant_count": len(set(combined["participant_id"].astype(str))),
            "participant_overlap": 0,
            "train_participant_set_sha256": hashlib.sha256("\n".join(sorted(train_participants := set(train["participant_id"].astype(str)))).encode()).hexdigest(),
            "test_participant_set_sha256": hashlib.sha256("\n".join(sorted(set(combined["participant_id"].astype(str)))).encode()).hexdigest(),
            "class_mapping_approval": "OWNER_APPROVED_TASK_MAPPING; provenance remains UNVERIFIED",
            "windowing": validation["ml_schema"]["windowing"],
            "model_artifacts": {artifact_path.name: {"model_name": name, "model_version": run_id, "sha256": artifact_hash, "size_bytes": artifact_path.stat().st_size}},
            "preprocessing_artifacts": {prep_path.name: {"sha256": prep_hash, "size_bytes": prep_path.stat().st_size}},
            "model_training_seconds": time.perf_counter() - model_started,
        }
        _write_json(model_dir / "run_manifest.json", run_manifest)
        print(f"  saved {artifact_path.name} ({artifact_path.stat().st_size:,} bytes)", flush=True)

    metrics_path = run_dir / "metrics.json"
    _write_json(metrics_path, {
        "experiment_type": "LOCAL_CORRECTED_DATASET_EXPERIMENTAL_RUN",
        "dataset_integrity_status": "VERIFIED",
        "upstream_provenance_status": "UNVERIFIED",
        "approval_status": "UNVERIFIED", "provenance_status": "UNVERIFIED",
        "run_id": run_id, "generation": validation["generation_name"],
        "results": result,
        "external_colab_reference_results": REFERENCE_RESULTS,
    })
    pd.DataFrame(metric_rows).to_csv(run_dir / "metrics_summary.csv", index=False)
    pd.DataFrame(per_class_rows).to_csv(run_dir / "per_class_metrics.csv", index=False)
    plots = _plot_evaluations(result, classes, run_dir)

    overall = {
        "experiment_type": "LOCAL_CORRECTED_DATASET_EXPERIMENTAL_RUN",
        "run_id": run_id, "run_dir": str(run_dir),
        "dataset_integrity_status": "VERIFIED", "upstream_provenance_status": "UNVERIFIED",
        "approval_status": "UNVERIFIED", "provenance_status": "UNVERIFIED",
        "generation_manifest_sha256": validation["generation_manifest_sha256"],
        "feature_schema_sha256": validation["feature_schema_sha256"],
        "source_revision": revision, "working_tree_dirty": dirty,
        "started_utc": started_utc, "completed_utc": datetime.now(timezone.utc).isoformat(),
        "total_training_and_evaluation_seconds": time.perf_counter() - started,
        "class_labels": classes, "feature_order": features,
        "model_names": list(result), "plot_files": plots,
        "results": result,
    }
    _write_json(run_dir / "experiment_manifest.json", overall)
    inventory = {
        str(path.relative_to(run_dir)): {"sha256": sha256_file(path), "size_bytes": path.stat().st_size}
        for path in sorted(run_dir.rglob("*")) if path.is_file() and path.name != "artifact_hashes.json"
    }
    _write_json(run_dir / "artifact_hashes.json", inventory)
    overall["artifact_inventory_sha256"] = sha256_file(run_dir / "artifact_hashes.json")
    return overall


def notebook_source_hash(path: Path) -> str:
    notebook = json.loads(Path(path).read_text(encoding="utf-8"))
    for cell in notebook.get("cells", []):
        if cell.get("cell_type") == "code":
            cell["outputs"] = []
            cell["execution_count"] = None
    return canonical_json_hash(notebook)


def evaluate_saved_run(run_dir: Path, output_dir: Path) -> dict[str, Any]:
    """Reevaluate only locally generated artifacts after manifest/hash checks."""
    run_dir = Path(run_dir).resolve()
    output_dir = Path(output_dir).resolve()
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite evaluation output: {output_dir}")
    feature_columns, ml_schema, feature_hash, _ = _expected_schema()
    generation_dir = DEFAULT_GENERATION
    validation = validate_generation(generation_dir)
    classes = validation["class_labels"]
    combined = validation["frames"]["combined"]
    X = combined.loc[:, feature_columns]
    results: dict[str, dict[str, Any]] = {}
    for model_dir in sorted((run_dir / "models").iterdir()):
        if not model_dir.is_dir():
            continue
        manifest = load_json(model_dir / "run_manifest.json")
        if manifest.get("approval_status") != "UNVERIFIED" or manifest.get("provenance_status") != "UNVERIFIED":
            raise ValueError("Experimental evaluator only accepts UNVERIFIED experimental run artifacts.")
        if manifest.get("dataset_integrity_status") != "VERIFIED" or manifest.get("feature_schema_sha256") != feature_hash:
            raise ValueError("Run manifest dataset/schema identity does not match the validated experiment input.")
        artifact_name, artifact_record = next(iter(manifest["model_artifacts"].items()))
        artifact = model_dir / artifact_name
        _hash_and_check(artifact, artifact_record["sha256"], "saved estimator")
        if artifact.stat().st_size != artifact_record["size_bytes"]:
            raise ValueError("Saved estimator size does not match its run manifest.")
        estimator = joblib.load(artifact)
        if list(estimator.feature_names_in_) != feature_columns or estimator.n_features_in_ != 46:
            raise ValueError("Loaded model input interface differs from the authoritative feature schema.")
        pred = estimator.predict(X)
        results[manifest["model_name"]] = {}
        for condition, mask in {
            "clean": combined["tremor_status"].to_numpy() == 0,
            "tremor": combined["tremor_status"].to_numpy() == 1,
            "combined": np.ones(len(combined), dtype=bool),
        }.items():
            results[manifest["model_name"]][condition] = score_predictions(combined.loc[mask, "label"], pred[mask], classes)

    output_dir.mkdir(parents=True, exist_ok=False)
    _write_json(output_dir / "evaluation.json", {
        "run_id": run_dir.name, "evaluation_created_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_integrity_status": "VERIFIED", "upstream_provenance_status": "UNVERIFIED",
        "approval_status": "UNVERIFIED", "provenance_status": "UNVERIFIED", "results": results,
    })
    print("Saved independent evaluation:", output_dir)
    return {"output_dir": str(output_dir), "results": results}
