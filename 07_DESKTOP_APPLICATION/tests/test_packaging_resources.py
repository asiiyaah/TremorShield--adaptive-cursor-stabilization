from __future__ import annotations

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from tremorshield_desktop.resources import resource_path  # noqa: E402
from tremorshield_desktop.services.local_model import local_rf_path  # noqa: E402


class PackagingResourceTests(unittest.TestCase):
    def test_source_resource_paths_resolve_from_repository_root(self):
        svg = resource_path("assets/tremorshield.svg")
        expected = Path(__file__).resolve().parents[2] / "07_DESKTOP_APPLICATION" / "assets" / "tremorshield.svg"
        self.assertEqual(svg, expected)
        self.assertTrue(svg.is_file())

    def test_absolute_resource_path_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "relative"):
            resource_path(Path("C:/private/resource.svg"))

    def test_frozen_model_and_assets_use_bundle_directory(self):
        bundle = Path("C:/test-bundle")
        with patch.object(sys, "frozen", True, create=True), patch.object(
                sys, "_MEIPASS", str(bundle), create=True):
            self.assertEqual(local_rf_path(), bundle / "models" / "random_forest.joblib")
            self.assertEqual(resource_path("assets/tremorshield.svg"), bundle / "assets/tremorshield.svg")


if __name__ == "__main__":
    unittest.main()
