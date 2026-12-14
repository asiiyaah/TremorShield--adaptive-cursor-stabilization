import hashlib
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch


COMMON_DIR = Path(__file__).resolve().parents[1] / "05_ML_MODELS" / "common"
sys.path.insert(0, str(COMMON_DIR))
import model_artifacts


class ModelArtifactBundleTests(unittest.TestCase):
    def make_bundle(self, root):
        folder = Path(root) / "knn" / "v1.0.0"
        folder.mkdir(parents=True)
        artifact = folder / "knn.joblib"
        artifact.write_bytes(b"fixture bytes; deliberately not a pickle")
        schema = model_artifacts.load_ml_schema()
        features = list(schema.feature_columns)
        (folder / "feature_columns.json").write_text(json.dumps(features), encoding="utf-8")
        labels = ["Navigation", "Clicking", "Dragging", "Idle"]
        manifest = {
            "feature_order": features,
            "class_labels": labels,
            "mapping_approval": "APPROVED",
            "feature_schema_version": schema.feature_schema_version,
            "label_schema_version": schema.label_schema_version,
            "feature_schema_sha256": schema.feature_columns_sha256,
            "training_sha256": "a" * 64,
            "test_sha256": "b" * 64,
        }
        (folder / "run_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        metadata = {
            "model_name": "knn",
            "model_version": "v1.0.0",
            "artifact_filename": "knn.joblib",
            "artifact_size_bytes": artifact.stat().st_size,
            "artifact_sha256": model_artifacts.sha256_file(artifact),
            "class_labels": labels,
            "approval_status": "APPROVED",
            "provenance_status": "VERIFIED",
            "canonical_data_verified": True,
            "class_mapping_approval": "APPROVED",
            "feature_schema_version": schema.feature_schema_version,
            "training_configuration": {"fixture": True},
            "random_seed": 42,
            "evaluation": {"fixture_only": True},
            "package_versions": {"python": "3.12"},
            "training_date_utc": "2026-12-13T00:00:00Z",
            "training_dataset_identity": "synthetic fixture; test only",
            "training_dataset_sha256": "a" * 64,
        }
        (folder / "model_metadata.json").write_text(json.dumps(metadata), encoding="utf-8")
        payload = ["knn.joblib", "feature_columns.json", "run_manifest.json", "model_metadata.json"]
        checksums = [
            f"{hashlib.sha256((folder / name).read_bytes()).hexdigest()}  {name}"
            for name in payload
        ]
        (folder / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="utf-8")
        return folder

    def test_valid_bundle_checks_hashes_schema_labels_and_approval(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)
            metadata = model_artifacts.validate_model_bundle(bundle)
            self.assertEqual(metadata["model_name"], "knn")

    def test_unapproved_or_bad_hash_bundle_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)
            metadata_path = bundle / "model_metadata.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata["approval_status"] = "UNVERIFIED"
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "APPROVED"):
                model_artifacts.validate_model_bundle(bundle)

    def test_artifact_checksum_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)
            with (bundle / "knn.joblib").open("ab") as handle:
                handle.write(b"tampered")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                model_artifacts.validate_model_bundle(bundle)

    def test_bundle_rejects_unlisted_files_that_could_leak_data(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)
            (bundle / "participant_data.csv").write_text("private,data", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "only the model artifact"):
                model_artifacts.validate_model_bundle(bundle)

    def test_feature_and_class_contract_mismatch_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)
            (bundle / "feature_columns.json").write_text('["different"]', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "feature order"):
                model_artifacts.validate_model_bundle(bundle)
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)
            metadata_path = bundle / "model_metadata.json"
            metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
            metadata["class_labels"] = ["navigation", "clicking", "dragging", "target_selection"]
            metadata_path.write_text(json.dumps(metadata), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "exactly the approved four labels"):
                model_artifacts.validate_model_bundle(bundle)

    def test_upload_requires_private_repo_and_unique_version(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)

            class FakeAPI:
                private = True
                existing = []

                def create_repo(self, **kwargs):
                    self.assert_private = kwargs["private"]

                def model_info(self, **kwargs):
                    return types.SimpleNamespace(private=self.private)

                def list_repo_files(self, **kwargs):
                    return self.existing

                def upload_folder(self, **kwargs):
                    return types.SimpleNamespace(oid="1" * 40)

            fake = FakeAPI()
            with patch.dict(sys.modules, {"huggingface_hub": types.SimpleNamespace(HfApi=lambda: fake)}):
                revision = model_artifacts.upload_model_bundle("owner/private-models", bundle)
                self.assertEqual(revision, "1" * 40)
                fake.private = False
                with self.assertRaises(PermissionError):
                    model_artifacts.upload_model_bundle("owner/private-models", bundle)
                fake.private = True
                fake.existing = ["knn/v1.0.0/knn.joblib"]
                with self.assertRaises(FileExistsError):
                    model_artifacts.upload_model_bundle("owner/private-models", bundle)

    def test_download_requires_immutable_revision_and_verifies_cached_bundle(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)
            snapshot_root = bundle.parents[1]
            fake_hub = types.SimpleNamespace(snapshot_download=lambda **kwargs: str(snapshot_root))
            with patch.dict(sys.modules, {"huggingface_hub": fake_hub}):
                with self.assertRaisesRegex(ValueError, "40-character"):
                    model_artifacts.download_model_bundle(
                        "owner/private-models", "knn", "v1.0.0", "main"
                    )
                downloaded = model_artifacts.download_model_bundle(
                    "owner/private-models", "knn", "v1.0.0", "2" * 40,
                    local_files_only=True,
                )
            self.assertEqual(downloaded, bundle.resolve())

    def test_missing_artifact_and_authentication_errors_are_clear(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)
            (bundle / "knn.joblib").unlink()
            with self.assertRaisesRegex(FileNotFoundError, "knn.joblib"):
                model_artifacts.validate_model_bundle(bundle)

        class BrokenAPI:
            def create_repo(self, **kwargs):
                raise OSError("network unavailable")

        with tempfile.TemporaryDirectory() as temp_dir:
            bundle = self.make_bundle(temp_dir)
            fake = types.SimpleNamespace(HfApi=lambda: BrokenAPI())
            with patch.dict(sys.modules, {"huggingface_hub": fake}):
                with self.assertRaisesRegex(RuntimeError, "authentication.*network"):
                    model_artifacts.upload_model_bundle("owner/private-models", bundle)


if __name__ == "__main__":
    unittest.main()
