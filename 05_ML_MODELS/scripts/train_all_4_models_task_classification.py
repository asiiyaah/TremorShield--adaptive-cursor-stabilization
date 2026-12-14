"""
TASK CLASSIFICATION - TRAIN ALL 4 MODELS
Dataset: ML Features (train_ml_features.csv, test_ml_features.csv)
Target: label (task performed by user)
Models: Logistic Regression, KNN, SVM, Random Forest
"""

import argparse
import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import joblib
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import sklearn
import numpy
import sys

ML_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ML_ROOT))
from common.schema import load_ml_schema

from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
    matthews_corrcoef,
    cohen_kappa_score
)
import html
import re
from sklearn.svm import LinearSVC
from sklearn.preprocessing import StandardScaler

# ============================================================
# 1. LOAD DATASETS
# ============================================================

ML_SCHEMA = load_ml_schema()
parser = argparse.ArgumentParser(description="Train and evaluate four task classifiers.")
parser.add_argument("--train", type=Path, required=True, help="Window feature CSV for training.")
parser.add_argument("--test", type=Path, required=True, help="Window feature CSV for evaluation.")
parser.add_argument("--outdir", type=Path, default=None,
                    help="Output directory; defaults to a unique timestamped folder under 05_ML_MODELS/runs.")
args = parser.parse_args()

def resolve_repo_path(path):
    path = path.expanduser()
    return path.resolve() if path.is_absolute() else (ML_ROOT.parent / path).resolve()

def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def manifest_path(path):
    try:
        return str(path.resolve().relative_to(ML_ROOT.parent))
    except ValueError:
        return path.name

train_path = resolve_repo_path(args.train)
test_path = resolve_repo_path(args.test)
if args.outdir is None:
    output_dir = ML_ROOT / "runs" / datetime.now(timezone.utc).strftime("run_%Y%m%dT%H%M%S%fZ")
else:
    output_dir = resolve_repo_path(args.outdir)
if not train_path.is_file():
    raise FileNotFoundError(f"Training feature CSV not found: {train_path}")
if not test_path.is_file():
    raise FileNotFoundError(f"Test feature CSV not found: {test_path}")
if output_dir.exists() and any(output_dir.iterdir()):
    raise FileExistsError(f"Refusing to overwrite non-empty result directory: {output_dir}")
output_dir.mkdir(parents=True, exist_ok=True)

print("="*80)
print("LOADING DATASETS")
print("="*80)

train_df = pd.read_csv(train_path)
test_df = pd.read_csv(test_path)

# Clean column names
def clean_column_name(col):
    col = html.unescape(str(col))
    col = col.replace("**", "").strip()
    col = re.sub(r"^\*+", "", col)
    return col.strip()

train_df.columns = [clean_column_name(c) for c in train_df.columns]
test_df.columns = [clean_column_name(c) for c in test_df.columns]
if train_df.columns.duplicated().any() or test_df.columns.duplicated().any():
    raise ValueError("Column-name normalization created duplicate columns.")

print(f"\nTraining dataset shape: {train_df.shape}")
print(f"Testing dataset shape : {test_df.shape}")

print("\nTraining columns:")
print(train_df.columns.tolist())

# ============================================================
# 2. IDENTIFY TARGET AND PREPARE DATA
# ============================================================

TARGET = "label"
FINAL_LABELS = list(ML_SCHEMA.class_labels)
EXPECTED_LABELS = set(FINAL_LABELS)
LABEL_BY_CASEFOLD = {label.casefold(): label for label in FINAL_LABELS}


def normalize_final_labels(values):
    normalized = values.astype("string").str.strip().str.casefold()
    mapped = normalized.map(LABEL_BY_CASEFOLD)
    unknown = sorted(set(normalized.dropna()) - set(LABEL_BY_CASEFOLD))
    if unknown:
        raise ValueError(f"Unknown final class label(s): {unknown}")
    return mapped.astype(str)

if TARGET not in train_df.columns or TARGET not in test_df.columns:
    raise ValueError("Target column 'label' not found in datasets")

# Remove rows with missing labels
train_df = train_df.dropna(subset=[TARGET]).copy()
test_df = test_df.dropna(subset=[TARGET]).copy()

# Normalize historical lowercase labels to the approved display names in memory.
# Source CSVs remain unchanged; all new training/evaluation outputs use these names.
train_df[TARGET] = normalize_final_labels(train_df[TARGET])
test_df[TARGET] = normalize_final_labels(test_df[TARGET])

if train_df.empty or test_df.empty:
    raise ValueError("Training and test feature files must both contain rows.")
required_ids = {"participant_id", "session_id"}
if not required_ids.issubset(train_df.columns) or not required_ids.issubset(test_df.columns):
    raise ValueError("Both files must include participant_id and session_id for leakage checks.")
if train_df[["participant_id", "session_id"]].isna().any().any() or test_df[["participant_id", "session_id"]].isna().any().any():
    raise ValueError("participant_id and session_id may not be missing when checking split leakage.")
train_participants = set(train_df["participant_id"].dropna().astype(str))
test_participants = set(test_df["participant_id"].dropna().astype(str))
if train_participants & test_participants:
    raise ValueError("Participant leakage: participant IDs overlap between train and test.")
for split_name, split_df in (("train", train_df), ("test", test_df)):
    found = set(split_df[TARGET])
    if found != EXPECTED_LABELS:
        raise ValueError(f"{split_name} labels must equal approved four-class set {FINAL_LABELS}; found {sorted(found)}.")

# ============================================================
# 3. TASK DISTRIBUTION ANALYSIS
# ============================================================

print("\n" + "="*80)
print("TASK DISTRIBUTION")
print("="*80)

train_distribution = train_df[TARGET].value_counts().sort_index()
test_distribution = test_df[TARGET].value_counts().sort_index()

distribution_table = pd.DataFrame({
    "Train Count": train_distribution,
    "Train %": (train_distribution / len(train_df) * 100),
    "Test Count": test_distribution,
    "Test %": (test_distribution / len(test_df) * 100)
}).fillna(0)

print("\nTask distribution:")
print(distribution_table.round(2).to_string())

# Plot distributions
fig, axes = plt.subplots(1, 2, figsize=(15, 5))

train_distribution.plot(kind='bar', ax=axes[0], color='steelblue')
axes[0].set_title("Training Dataset: Task Distribution")
axes[0].set_xlabel("Task")
axes[0].set_ylabel("Count")
axes[0].tick_params(axis='x', rotation=45)

test_distribution.plot(kind='bar', ax=axes[1], color='coral')
axes[1].set_title("Testing Dataset: Task Distribution")
axes[1].set_xlabel("Task")
axes[1].set_ylabel("Count")
axes[1].tick_params(axis='x', rotation=45)

plt.tight_layout()
plt.savefig(output_dir / "task_distribution.png", dpi=100, bbox_inches='tight')
plt.close()

print("\nTask distribution plot saved: task_distribution.png")

# ============================================================
# 4. FEATURE PREPARATION
# ============================================================

feature_columns = list(ML_SCHEMA.feature_columns)
feature_set = set(feature_columns)
for split_name, split_df in (("train", train_df), ("test", test_df)):
    missing = [name for name in feature_columns if name not in split_df.columns]
    if missing:
        raise ValueError(f"{split_name} data is missing central-schema features: {missing}")
    non_numeric = [name for name in feature_columns if not pd.api.types.is_numeric_dtype(split_df[name])]
    if non_numeric:
        raise ValueError(f"{split_name} schema features must be numeric: {non_numeric}")
    actual_order = [name for name in split_df.columns if name in feature_set]
    if actual_order != feature_columns:
        raise ValueError(f"{split_name} features do not follow the central schema order.")
for forbidden in {"label", "tremor_status", "participant_id", "session_id", "trial_id",
                  "split", "original_task", "window_id", "window_start_sec", "window_end_sec"}:
    if forbidden in feature_columns:
        raise AssertionError(f"Target/provenance leakage in model inputs: {forbidden}")

X_train = train_df[feature_columns].replace([np.inf, -np.inf], np.nan)
X_test = test_df[feature_columns].replace([np.inf, -np.inf], np.nan)
empty_training_features = [column for column in feature_columns if X_train[column].notna().sum() == 0]
if empty_training_features:
    raise ValueError(f"Features contain no usable training values: {empty_training_features}")

y_train = train_df[TARGET]
y_test = test_df[TARGET]

# Check for unseen test classes
unseen_test_classes = sorted(set(y_test.unique()) - set(y_train.unique()))
if unseen_test_classes:
    print(f"\nWARNING: Test classes not in training: {unseen_test_classes}")

print("\n" + "="*80)
print("FEATURE PREPARATION")
print("="*80)
print(f"Training windows : {len(X_train)}")
print(f"Testing windows  : {len(X_test)}")
print(f"Input features   : {len(feature_columns)}")
print(f"Train classes    : {sorted(y_train.unique())}")
print(f"Test classes     : {sorted(y_test.unique())}")

# Save distribution table
distribution_table.to_csv(output_dir / "task_distribution_train_test.csv")

# ============================================================
# 5. DEFINE ALL 4 MODELS
# ============================================================

models_config = {
    "Logistic Regression": Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", LogisticRegression(
            max_iter=1000,
            random_state=42,
            n_jobs=-1,
            class_weight='balanced'
        ))
    ]),
    "KNN": Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", KNeighborsClassifier(
            n_neighbors=5,
            n_jobs=-1
        ))
    ]),

"SVM": Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler()),
    ("classifier", LinearSVC(
        C=0.5,
        class_weight="balanced",
        random_state=42,
        max_iter=5000
    ))
]),

    "Random Forest": Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("classifier", RandomForestClassifier(
            n_estimators=300,
            max_depth=None,
            min_samples_split=2,
            min_samples_leaf=1,
            class_weight='balanced_subsample',
            random_state=42,
            n_jobs=-1
        ))
    ])
}

# ============================================================
# 6. TRAIN ALL MODELS AND EVALUATE
# ============================================================

results_summary = []
model_artifacts = {}
model_evaluations = {}

for model_name, model in models_config.items():

    print("\n" + "="*80)
    print(f"TRAINING: {model_name}")
    print("="*80)

    # Train model
    training_started = perf_counter()
    model.fit(X_train, y_train)
    training_time_seconds = perf_counter() - training_started
    print(f"[OK] Training completed")

    # Predict
    y_pred = model.predict(X_test)
    print(f"[OK] Predictions completed")
    safe_name = model_name.lower().replace(" ", "_").replace("(", "").replace(")", "")

    # Calculate metrics
    accuracy = accuracy_score(y_test, y_pred)
    balanced_acc = balanced_accuracy_score(y_test, y_pred)
    precision_macro = precision_score(y_test, y_pred, average="macro", zero_division=0)
    recall_macro = recall_score(y_test, y_pred, average="macro", zero_division=0)
    f1_macro = f1_score(y_test, y_pred, average="macro", zero_division=0)
    precision_weighted = precision_score(y_test, y_pred, average="weighted", zero_division=0)
    recall_weighted = recall_score(y_test, y_pred, average="weighted", zero_division=0)
    f1_weighted = f1_score(y_test, y_pred, average="weighted", zero_division=0)
    mcc = matthews_corrcoef(y_test, y_pred)
    kappa = cohen_kappa_score(y_test, y_pred)

    metrics_df = pd.DataFrame({
        "Performance Indicator": [
            "Accuracy", "Balanced Accuracy", "Macro Precision", "Macro Recall",
            "Macro F1-Score", "Weighted Precision", "Weighted Recall",
            "Weighted F1-Score", "Matthews Correlation Coefficient", "Cohen's Kappa"
        ],
        "Score": [
            accuracy, balanced_acc, precision_macro, recall_macro, f1_macro,
            precision_weighted, recall_weighted, f1_weighted, mcc, kappa
        ]
    })

    print("\n" + "-"*80)
    print(f"PERFORMANCE METRICS FOR {model_name}")
    print("-"*80)
    print(metrics_df.to_string(index=False, formatters={"Score": "{:.4f}".format}))
    print(f"\nAccuracy: {accuracy*100:.2f}%")
    print(f"Macro F1-Score: {f1_macro*100:.2f}%")
    print(f"Weighted F1-Score: {f1_weighted*100:.2f}%")

    # Classification report
    print("\n" + "-"*80)
    print("CLASSIFICATION REPORT")
    print("-"*80)
    print(classification_report(y_test, y_pred, labels=FINAL_LABELS, zero_division=0))
    class_report = classification_report(
        y_test,
        y_pred,
        labels=FINAL_LABELS,
        output_dict=True,
        zero_division=0,
    )
    pd.DataFrame(class_report).transpose().to_csv(
        output_dir / f"{safe_name}_classification_report.csv"
    )

    # Confusion matrix
    labels = FINAL_LABELS
    cm = confusion_matrix(y_test, y_pred, labels=labels)
    cm_normalized = confusion_matrix(y_test, y_pred, labels=labels, normalize='true')
    pd.DataFrame(cm, index=labels, columns=labels).to_csv(
        output_dir / f"{safe_name}_confusion_matrix.csv"
    )
    pd.DataFrame(cm_normalized, index=labels, columns=labels).to_csv(
        output_dir / f"{safe_name}_confusion_matrix_normalized.csv"
    )

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    # Regular confusion matrix
    image = axes[0].imshow(cm, cmap="Blues")
    axes[0].set_xticks(range(len(labels)), labels=labels, rotation=45, ha="right")
    axes[0].set_yticks(range(len(labels)), labels=labels)
    for row_idx in range(len(labels)):
        for col_idx in range(len(labels)):
            axes[0].text(col_idx, row_idx, str(cm[row_idx, col_idx]), ha="center", va="center")
    fig.colorbar(image, ax=axes[0], label="Count")
    axes[0].set_title(f"{model_name}: Confusion Matrix")
    axes[0].set_xlabel("Predicted Task")
    axes[0].set_ylabel("Actual Task")

    # Normalized confusion matrix
    normalized_image = axes[1].imshow(cm_normalized, cmap="Blues", vmin=0, vmax=1)
    axes[1].set_xticks(range(len(labels)), labels=labels, rotation=45, ha="right")
    axes[1].set_yticks(range(len(labels)), labels=labels)
    for row_idx in range(len(labels)):
        for col_idx in range(len(labels)):
            axes[1].text(col_idx, row_idx, f"{cm_normalized[row_idx, col_idx]:.2f}", ha="center", va="center")
    fig.colorbar(normalized_image, ax=axes[1], label="Recall")
    axes[1].set_title(f"{model_name}: Normalized Confusion Matrix (Recall)")
    axes[1].set_xlabel("Predicted Task")
    axes[1].set_ylabel("Actual Task")

    plt.tight_layout()
    plt.savefig(output_dir / f"{safe_name}_confusion_matrix.png", dpi=100, bbox_inches='tight')
    plt.close()
    print(f"\nConfusion matrix saved: {safe_name}_confusion_matrix.png")

    # Feature importance (for tree-based and linear models)
    if model_name in ["Random Forest", "Logistic Regression"]:
        classifier = model.named_steps["classifier"]
        if hasattr(classifier, 'feature_importances_'):
            importance_df = pd.DataFrame({
                "Feature": feature_columns,
                "Importance": classifier.feature_importances_
            }).sort_values("Importance", ascending=False)
        elif hasattr(classifier, 'coef_'):
            # For logistic regression, use absolute coefficients
            importance_df = pd.DataFrame({
                "Feature": feature_columns,
                "Importance": np.abs(classifier.coef_[0]) if classifier.coef_.shape[0] == 1 else np.mean(np.abs(classifier.coef_), axis=0)
            }).sort_values("Importance", ascending=False)
        else:
            importance_df = None

        if importance_df is not None:
            print("\n" + "-"*80)
            print("TOP 15 IMPORTANT FEATURES")
            print("-"*80)
            print(importance_df.head(15).to_string(index=False))

            # Plot feature importance
            plt.figure(figsize=(10, 8))
            importance_plot = importance_df.head(15).iloc[::-1]
            plt.barh(importance_plot["Feature"], importance_plot["Importance"], color="steelblue")
            plt.title(f"{model_name}: Top 15 Feature Importances")
            plt.tight_layout()
            plt.savefig(output_dir / f"{safe_name}_feature_importance.png", dpi=100, bbox_inches='tight')
            plt.close()
            print(f"\nFeature importance plot saved: {safe_name}_feature_importance.png")

            # Save importance CSV
            importance_df.to_csv(output_dir / f"{safe_name}_feature_importance.csv", index=False)

    # Save predictions
    predictions_df = pd.DataFrame({
        "Actual_Task": y_test.reset_index(drop=True),
        "Predicted_Task": pd.Series(y_pred)
    })
    predictions_df["Correct"] = (predictions_df["Actual_Task"] == predictions_df["Predicted_Task"])
    predictions_df.to_csv(output_dir / f"{safe_name}_task_predictions.csv", index=False)

    # Save metrics
    metrics_df.to_csv(output_dir / f"{safe_name}_task_metrics.csv", index=False)
    artifact_path = output_dir / f"{safe_name}.joblib"
    joblib.dump(model, artifact_path)
    model_version = output_dir.name
    model_artifacts[artifact_path.name] = {
        "model_name": model_name,
        "model_version": model_version,
        "sha256": sha256_file(artifact_path),
        "size_bytes": artifact_path.stat().st_size,
        "training_time_seconds": training_time_seconds,
        "approval_status": "UNVERIFIED",
        "provenance_status": "UNVERIFIED",
    }
    model_evaluations[model_name] = {
        "accuracy": float(accuracy),
        "balanced_accuracy": float(balanced_acc),
        "macro_precision": float(precision_macro),
        "macro_recall": float(recall_macro),
        "macro_f1": float(f1_macro),
        "weighted_f1": float(f1_weighted),
        "test_rows": int(len(y_test)),
        "class_labels": FINAL_LABELS,
        "class_report": class_report,
        "confusion_matrix": cm.tolist(),
    }

    # Add to summary
    results_summary.append({
        "Model": model_name,
        "Accuracy": accuracy,
        "Balanced Accuracy": balanced_acc,
        "Macro F1": f1_macro,
        "Weighted F1": f1_weighted,
        "MCC": mcc,
        "Kappa": kappa
    })

# ============================================================
# 7. MODEL COMPARISON SUMMARY
# ============================================================

print("\n" + "="*80)
print("MODEL COMPARISON SUMMARY")
print("="*80)

summary_df = pd.DataFrame(results_summary)
print("\n")
print(summary_df.to_string(index=False, formatters={
    col: "{:.4f}".format for col in summary_df.columns if col != "Model"
}))

# Save summary
summary_df.to_csv(output_dir / "all_models_task_classification_summary.csv", index=False)

try:
    source_revision = subprocess.check_output(
        ["git", "-c", f"safe.directory={ML_ROOT.parent.as_posix()}", "rev-parse", "HEAD"],
        cwd=ML_ROOT.parent, text=True, stderr=subprocess.DEVNULL
    ).strip()
    working_tree_dirty = bool(subprocess.check_output(
        ["git", "-c", f"safe.directory={ML_ROOT.parent.as_posix()}", "status", "--porcelain"],
        cwd=ML_ROOT.parent, text=True, stderr=subprocess.DEVNULL
    ).strip())
except (OSError, subprocess.CalledProcessError):
    source_revision = None
    working_tree_dirty = None

manifest = {
    "manifest_version": "2.0.0",
    "model_name": "four_model_training_run",
    "run_id": output_dir.name,
    "model_version": output_dir.name,
    "training_run_id": output_dir.name,
    "dataset_identifier": f"{manifest_path(train_path)}:{sha256_file(train_path)}",
    "training_dataset_sha256": sha256_file(train_path),
    "training_configuration": {
        "model_parameters": {
            "Logistic Regression": {"max_iter": 1000, "random_state": 42, "n_jobs": -1, "class_weight": "balanced"},
            "KNN": {"n_neighbors": 5, "n_jobs": -1},
            "SVM": {"estimator": "LinearSVC", "C": 0.5, "class_weight": "balanced", "random_state": 42, "max_iter": 5000, "scaler": "StandardScaler"},
            "Random Forest": {"n_estimators": 300, "max_depth": None, "min_samples_split": 2, "min_samples_leaf": 1, "class_weight": "balanced_subsample", "random_state": 42, "n_jobs": -1},
        },
        "preprocessing": "median imputation; SVM also uses StandardScaler",
        "random_state": 42,
    },
    "evaluation": model_evaluations,
    "package_versions": {
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "pandas": pd.__version__,
        "scikit-learn": sklearn.__version__,
        "joblib": joblib.__version__,
    },
    "approval_status": "UNVERIFIED",
    "provenance_status": "UNVERIFIED",
    "feature_schema_version": ML_SCHEMA.feature_schema_version,
    "label_schema_version": ML_SCHEMA.label_schema_version,
    "feature_schema_sha256": ML_SCHEMA.feature_columns_sha256,
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "python_version": platform.python_version(),
    "numpy_version": numpy.__version__,
    "pandas_version": pd.__version__,
    "scikit_learn_version": sklearn.__version__,
    "source_revision": source_revision,
    "working_tree_dirty": working_tree_dirty,
    "training_file": manifest_path(train_path),
    "training_sha256": sha256_file(train_path),
    "test_file": manifest_path(test_path),
    "test_sha256": sha256_file(test_path),
    "training_rows": int(len(train_df)),
    "test_rows": int(len(test_df)),
    "train_participant_count": len(train_participants),
    "test_participant_count": len(test_participants),
    "participant_overlap": 0,
    "train_participant_set_sha256": hashlib.sha256(
        "\n".join(sorted(train_participants)).encode("utf-8")
    ).hexdigest(),
    "test_participant_set_sha256": hashlib.sha256(
        "\n".join(sorted(test_participants)).encode("utf-8")
    ).hexdigest(),
    "class_labels": FINAL_LABELS,
    "task_mapping": ML_SCHEMA.task_mapping,
    "mapping_approval": "APPROVED",
    "windowing": ML_SCHEMA.windowing,
    "feature_columns": feature_columns,
    "feature_order": feature_columns,
    "preprocessing": "median imputation; SVM also uses StandardScaler",
    "models": list(models_config),
    "model_parameters": {
        "Logistic Regression": {"max_iter": 1000, "random_state": 42, "n_jobs": -1, "class_weight": "balanced"},
        "KNN": {"n_neighbors": 5, "n_jobs": -1},
        "SVM": {"estimator": "LinearSVC", "C": 0.5, "class_weight": "balanced", "random_state": 42, "max_iter": 5000, "scaler": "StandardScaler"},
        "Random Forest": {"n_estimators": 300, "max_depth": None, "min_samples_split": 2, "min_samples_leaf": 1, "class_weight": "balanced_subsample", "random_state": 42, "n_jobs": -1},
    },
    "random_state": 42,
    "model_artifacts": model_artifacts,
}
with (output_dir / "run_manifest.json").open("w", encoding="utf-8") as manifest_file:
    json.dump(manifest, manifest_file, indent=2)

print("\n" + "="*80)
print("FILES SAVED")
print("="*80)
print("[OK] task_distribution_train_test.csv")
print("[OK] task_distribution.png")
print("[OK] all_models_task_classification_summary.csv")
print("\nFor each model:")
print("  • {model}_confusion_matrix.png")
print("  • {model}_feature_importance.png (if applicable)")
print("  • {model}_feature_importance.csv (if applicable)")
print("  • {model}_task_predictions.csv")
print("  • {model}_task_metrics.csv")

print("\n" + "="*80)
print("TASK CLASSIFICATION TRAINING COMPLETED")
print("="*80)
