"""Download and verify one model bundle from a pinned private Hub revision."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from model_artifacts import download_model_bundle


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", required=True, help="Hub repo, owner/name")
    parser.add_argument("--model", required=True, choices=("random_forest", "knn", "logistic_regression", "svm"))
    parser.add_argument("--version", required=True)
    parser.add_argument("--revision", required=True, help="Immutable 40-character commit hash")
    parser.add_argument("--cache-dir", type=Path, default=None)
    parser.add_argument("--offline", action="store_true", help="Use only the local Hub cache")
    args = parser.parse_args()
    folder = download_model_bundle(
        repo_id=args.repo_id,
        model_name=args.model,
        version=args.version,
        revision=args.revision,
        cache_dir=args.cache_dir,
        local_files_only=args.offline,
    )
    print(f"Verified model bundle: {folder}")
    print("This command does not deserialize the model. Load only trusted artifacts.")


if __name__ == "__main__":
    main()
