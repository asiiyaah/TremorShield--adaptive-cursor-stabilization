"""Upload an approved model bundle to a private Hugging Face Model repository."""

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))
from model_artifacts import upload_model_bundle


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-id", required=True, help="Owner-approved Hub repo, owner/name")
    parser.add_argument("--bundle-dir", required=True, type=Path)
    args = parser.parse_args()
    revision = upload_model_bundle(args.repo_id, args.bundle_dir)
    print(f"Uploaded verified bundle. Pin this immutable revision: {revision}")


if __name__ == "__main__":
    main()
