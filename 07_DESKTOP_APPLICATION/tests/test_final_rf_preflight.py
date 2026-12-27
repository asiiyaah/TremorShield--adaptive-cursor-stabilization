"""Preflight tests use dummy bytes and never deserialize a model."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "07_DESKTOP_APPLICATION/src"))
spec = importlib.util.spec_from_file_location("inventory", ROOT / "scripts/inspect_model_inventory.py")
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)


class FinalRFPreflightTests(unittest.TestCase):
    def test_reports_identity_schema_and_unrecorded_dependencies(self):
        from tremorshield_desktop.services.ml_contract import FEATURE_COLUMNS_V1, CANONICAL_CLASS_LABELS
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            ml = root / "05_ML_MODELS"
            artifact = ml / "models/random_forest/random_forest.joblib"
            artifact.parent.mkdir(parents=True)
            artifact.write_bytes(b"dummy bytes")
            digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
            (ml / "models/feature_columns.json").write_text(json.dumps(FEATURE_COLUMNS_V1))
            run = ml / "runs" / inventory.FINAL_RUN
            run.mkdir(parents=True)
            manifest = {
                "run_id": inventory.FINAL_RUN,
                "model_artifacts": {"random_forest.joblib": {
                    "size_bytes": len(b"dummy bytes"), "sha256": digest,
                    "approval_status": "UNVERIFIED", "provenance_status": "UNVERIFIED"}},
                "feature_order": FEATURE_COLUMNS_V1,
                "class_labels": CANONICAL_CLASS_LABELS,
                "package_versions": {"python": "3.12.10", "numpy": "old"},
                "working_tree_dirty": True,
            }
            (run / "run_manifest.json").write_text(json.dumps(manifest))
            with patch.object(inventory, "EXPECTED_RF_SHA256", digest), patch.object(
                inventory, "EXPECTED_RF_BYTES", len(b"dummy bytes")
            ):
                result = inventory.final_rf_preflight(root, lambda _: "new", "3.12.10")
            self.assertTrue(result["identity_matches"])
            self.assertTrue(result["schema_order_matches"])
            self.assertTrue(result["label_set_matches"])
            self.assertIn("numpy", result["version_differences_or_unrecorded"])
            self.assertIsNone(result["version_differences_or_unrecorded"]["scipy"]["recorded"])
            self.assertFalse(result["model_loaded"])
            self.assertEqual(result["manifest_provenance"], "UNVERIFIED")
            artifact.write_bytes(b"changed bytes")
            self.assertFalse(inventory.final_rf_preflight(root, lambda _: "new")["identity_matches"])


if __name__ == "__main__":
    unittest.main()
