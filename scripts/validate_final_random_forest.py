"""Validate the explicitly authorized local RF. Prints aggregate results only."""
import csv
import ctypes
import hashlib
import json
import platform
from pathlib import Path
from time import perf_counter
from importlib.metadata import version
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1, CANONICAL_CLASS_LABELS

MODEL = ROOT / "05_ML_MODELS/models/random_forest/random_forest.joblib"
DATA = ROOT / "05_ML_MODELS/data/windows/actual_final_windows"
RUN = ROOT / "05_ML_MODELS/runs/actual_final_windows_4model_actualFinalML"
FILES = (
    (MODEL, 221854034, "072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8"),
    (DATA / "train_ml_features.csv", 73402320, "fd8f705748c55ec6e717bcfba5880eef68ed68efe3bd625c2e5dd198624c5b27"),
    (DATA / "test_ml_features.csv", 37521142, "0914b69afdaa5aaf49c9faeec5e06ab6365d483c0831f96e4397ec93c6be7527"),
)
VERSIONS = {"scikit-learn": "1.9.1", "numpy": "2.5.3", "pandas": "3.0.5",
            "joblib": "1.6.0", "scipy": "1.18.1"}


def verify_files():
    for path, size, expected in FILES:
        if path.stat().st_size != size:
            raise ValueError(f"Size mismatch: {path.name}")
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
                raise ValueError(f"Hash mismatch: {path.name}")
    if platform.python_version() != "3.12.10":
        raise ValueError("Python version mismatch")
    for package, expected in VERSIONS.items():
        if version(package) != expected:
            raise ValueError(f"Dependency mismatch: {package}")
    manifest = json.loads((RUN / "run_manifest.json").read_text(encoding="utf-8"))
    if (manifest["run_id"] != RUN.name
        or manifest["model_artifacts"]["random_forest.joblib"]["size_bytes"] != FILES[0][1]
        or manifest["model_artifacts"]["random_forest.joblib"]["sha256"] != FILES[0][2]
        or manifest["training_sha256"] != FILES[1][2]
        or manifest["test_sha256"] != FILES[2][2]
        or tuple(manifest["feature_order"]) != FEATURE_COLUMNS_V1):
        raise ValueError("Run manifest mismatch")
    return manifest


def working_set_bytes():
    """Windows working set for the current process."""
    if sys.platform != "win32":
        return None
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                "PagefileUsage", "PeakPagefileUsage")]
    counters = Counters()
    counters.cb = ctypes.sizeof(counters)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
    if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
        raise ctypes.WinError(ctypes.get_last_error())
    return counters.WorkingSetSize


def main():
    manifest = verify_files()
    import joblib
    import numpy as np
    import pandas as pd
    from sklearn.pipeline import Pipeline
    from sklearn.impute import SimpleImputer
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import (accuracy_score, balanced_accuracy_score, precision_recall_fscore_support,
                                 confusion_matrix)
    before = working_set_bytes()
    start = perf_counter()
    model = joblib.load(MODEL)
    load_seconds = perf_counter() - start
    after = working_set_bytes()
    if (not isinstance(model, Pipeline) or len(model.steps) != 2
        or not isinstance(model.steps[0][1], SimpleImputer)
        or model.steps[0][1].strategy != "median"
        or not isinstance(model.steps[1][1], RandomForestClassifier)
        or tuple(model.feature_names_in_) != FEATURE_COLUMNS_V1
        or model.n_features_in_ != 46):
        raise ValueError("Unexpected fitted pipeline")
    forest = model.steps[1][1]
    if (forest.n_estimators != 300 or forest.random_state != 42
        or forest.class_weight != "balanced_subsample"
        or {str(c).lower() for c in model.classes_} != set(CANONICAL_CLASS_LABELS)):
        raise ValueError("Unexpected forest parameters or classes")
    train = pd.read_csv(FILES[1][0])
    test = pd.read_csv(FILES[2][0])
    for frame in (train, test):
        if tuple(c for c in frame.columns if c in FEATURE_COLUMNS_V1) != FEATURE_COLUMNS_V1:
            raise ValueError("Dataset feature order differs")
        if not all(pd.api.types.is_numeric_dtype(frame[c]) for c in FEATURE_COLUMNS_V1):
            raise ValueError("Dataset features must be numeric")
        if frame[["participant_id", "session_id", "label"]].isna().any().any():
            raise ValueError("Missing identifiers or labels")
    if len(train) != manifest["training_rows"] or len(test) != 54542:
        raise ValueError("Unexpected dataset row count")
    if set(train.participant_id) & set(test.participant_id):
        raise ValueError("Participant overlap")
    if set(train.label.astype(str).str.lower()) != set(CANONICAL_CLASS_LABELS):
        raise ValueError("Unexpected training labels")
    X = test.loc[:, list(FEATURE_COLUMNS_V1)].replace([np.inf, -np.inf], np.nan)
    y = test.label.astype(str).str.strip().str.lower()
    if set(y) != set(CANONICAL_CLASS_LABELS):
        raise ValueError("Unexpected test labels")
    row = X.iloc[:1]
    start = perf_counter()
    model.predict_proba(row)
    first = perf_counter() - start
    times = []
    for i in range(30):
        start = perf_counter()
        model.predict_proba(X.iloc[i:i+1])
        times.append(perf_counter() - start)
    start = perf_counter()
    predictions = model.predict(X)
    evaluation_seconds = perf_counter() - start
    predicted = pd.Series(predictions).astype(str).str.lower()
    probabilities = model.predict_proba(X.iloc[:100])
    if (probabilities.shape != (100, 4) or not np.isfinite(probabilities).all()
        or (probabilities < 0).any() or (probabilities > 1).any()
        or not np.allclose(probabilities.sum(axis=1), 1)):
        raise ValueError("Invalid probabilities")
    labels = [x.lower() for x in manifest["class_labels"]]
    precision, recall, f1, support = precision_recall_fscore_support(y, predicted, labels=labels, zero_division=0)
    metrics = {"accuracy": accuracy_score(y, predicted),
               "balanced_accuracy": balanced_accuracy_score(y, predicted),
               "macro_precision": float(precision.mean()), "macro_recall": float(recall.mean()),
               "macro_f1": float(f1.mean())}
    recorded = manifest["evaluation"]["Random Forest"]
    with (RUN / "random_forest_task_predictions.csv").open(encoding="utf-8-sig", newline="") as stream:
        saved = list(csv.DictReader(stream))
    agreement = sum(str(a).lower() == b.lower() for a, b in zip(predictions, (r["Predicted_Task"] for r in saved)))
    if len(saved) != len(predicted):
        raise ValueError("Saved prediction count differs")
    if any(row["Actual_Task"].lower() != label for row, label in zip(saved, y)):
        raise ValueError("Saved prediction rows do not align with held-out labels")
    result = {"load_seconds": load_seconds, "working_set_before": before, "working_set_after": after,
              "first_probability_seconds": first, "warm_probability_seconds": {
                  "mean": float(np.mean(times)), "median": float(np.median(times)),
                  "p95": float(np.percentile(times, 95)), "max": max(times),
                  "windows_per_second": 1 / float(np.mean(times))},
              "evaluation_seconds": evaluation_seconds, "metrics": metrics,
              "recorded_deltas": {k: float(v - recorded[k]) for k, v in metrics.items()},
              "classes": model.classes_.tolist(), "steps": [type(s).__name__ for _, s in model.steps],
              "parameters": {"n_estimators": forest.n_estimators, "random_state": forest.random_state,
                             "class_weight": forest.class_weight},
              "per_class": {label: {"precision": float(precision[i]), "recall": float(recall[i]),
                                    "f1": float(f1[i]), "support": int(support[i])} for i, label in enumerate(labels)},
              "confusion_matrix": confusion_matrix(y, predicted, labels=labels).tolist(),
              "saved_prediction_agreement": agreement, "test_rows": len(test),
              "train_participants": int(train.participant_id.nunique()),
              "test_participants": int(test.participant_id.nunique())}
    print(json.dumps(result, indent=2))
    if agreement != len(test) or any(abs(v - recorded[k]) > 1e-6 for k, v in metrics.items()):
        raise SystemExit("Fresh evaluation differs from recorded results")


if __name__ == "__main__":
    main()
