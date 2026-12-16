from __future__ import annotations

from pathlib import Path
import sys
import unittest

DESKTOP_SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(DESKTOP_SRC))

from tremorshield_desktop.resources import resource_path  # noqa: E402


class PackagingResourceTests(unittest.TestCase):
    def test_source_resource_paths_resolve_from_repository_root(self):
        svg = resource_path("assets/tremorshield.svg")
        expected = Path(__file__).resolve().parents[2] / "07_DESKTOP_APPLICATION" / "assets" / "tremorshield.svg"
        self.assertEqual(svg, expected)
        self.assertTrue(svg.is_file())

    def test_absolute_resource_path_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "relative"):
            resource_path(Path("C:/private/resource.svg"))


if __name__ == "__main__":
    unittest.main()
