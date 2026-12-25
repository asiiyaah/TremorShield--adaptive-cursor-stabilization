"""Inspect local model bytes and recorded metrics without deserializing artifacts."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ML = ROOT / "05_ML_MODELS"


def main():
    for artifact in sorted(ML.rglob("*.joblib")):
        with artifact.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        print(artifact.relative_to(ROOT).as_posix(), artifact.stat().st_size, digest)
    for manifest in sorted((ML / "runs").glob("*/run_manifest.json")):
        data = json.loads(manifest.read_text(encoding="utf-8-sig"))
        print("RUN", data.get("run_id"), data.get("approval_status"), data.get("provenance_status"))
        for name, metrics in data.get("evaluation", {}).items():
            print(name, "accuracy", metrics.get("accuracy"), "macro_f1", metrics.get("macro_f1"))


if __name__ == "__main__":
    main()
