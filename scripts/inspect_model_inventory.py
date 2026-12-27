"""Inspect local model bytes and recorded metrics without deserializing artifacts."""
import argparse
import hashlib
from importlib import metadata
import platform
import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ML = ROOT / "05_ML_MODELS"


def inventory():
    for artifact in sorted(ML.rglob("*.joblib")):
        with artifact.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        print(artifact.relative_to(ROOT).as_posix(), artifact.stat().st_size, digest)
    for manifest in sorted((ML / "runs").glob("*/run_manifest.json")):
        data = json.loads(manifest.read_text(encoding="utf-8-sig"))
        print("RUN", data.get("run_id"), data.get("approval_status"), data.get("provenance_status"))
        for name, metrics in data.get("evaluation", {}).items():
            print(name, "accuracy", metrics.get("accuracy"), "macro_f1", metrics.get("macro_f1"))


EXPECTED_RF_SHA256 = "072a70b25278044b60437ac13327b2f2c42679ba50f6ffe0b19ccdcd3d89fed8"
EXPECTED_RF_BYTES = 221854034
FINAL_RUN = "actual_final_windows_4model_actualFinalML"


def final_rf_preflight(root=ROOT, version_reader=metadata.version, python_version=None):
    """Inspect the nominated artifact without importing or deserializing it."""
    ml = root / "05_ML_MODELS"
    artifact = ml / "models/random_forest/random_forest.joblib"
    manifest = json.loads((ml / "runs" / FINAL_RUN / "run_manifest.json").read_text(encoding="utf-8"))
    with artifact.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    record = manifest["model_artifacts"]["random_forest.joblib"]
    sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
    try:
        from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1, CANONICAL_CLASS_LABELS
        from tremorshield_desktop.services.local_model import LocalRFConfig
    finally:
        sys.path.pop(0)
    schema = json.loads((ml / "models/feature_columns.json").read_text(encoding="utf-8"))
    versions = {"python": python_version or platform.python_version()}
    for package in ("scikit-learn", "numpy", "scipy", "joblib", "pandas", "threadpoolctl"):
        try:
            versions[package] = version_reader(package)
        except metadata.PackageNotFoundError:
            versions[package] = None
    recorded = manifest["package_versions"]
    mismatches = {name: {"recorded": recorded.get(name), "installed": value}
                  for name, value in versions.items()
                  if recorded.get(name) != value}
    approved = LocalRFConfig()
    environment_matches = (versions["python"] == approved.supported_python
                           and all(versions.get(name) == expected
                                   for name, expected in approved.dependency_versions))
    return {
        "artifact": str(artifact),
        "bytes": artifact.stat().st_size,
        "sha256": digest,
        "identity_matches": (artifact.stat().st_size == EXPECTED_RF_BYTES == record["size_bytes"]
                             and digest == EXPECTED_RF_SHA256 == record["sha256"]
                             and manifest["run_id"] == FINAL_RUN),
        "schema_order_matches": schema == manifest["feature_order"] == list(FEATURE_COLUMNS_V1),
        "label_set_matches": {x.lower() for x in manifest["class_labels"]} == set(CANONICAL_CLASS_LABELS),
        "installed_versions": versions,
        "version_differences_or_unrecorded": mismatches,
        "experimental_environment_matches": environment_matches,
        "manifest_approval": record.get("approval_status"),
        "manifest_provenance": record.get("provenance_status"),
        "source_revision": manifest.get("source_revision"),
        "source_tree_dirty": manifest.get("working_tree_dirty"),
        "model_loaded": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--final-rf-preflight", action="store_true",
                        help="Check the nominated RF identity and report compatibility evidence without loading it.")
    args = parser.parse_args()
    if args.final_rf_preflight:
        result = final_rf_preflight()
        print(json.dumps(result, indent=2))
        return 0 if (result["identity_matches"] and result["schema_order_matches"]
                     and result["label_set_matches"]
                     and result["experimental_environment_matches"]) else 1
    inventory()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
