"""Guard stale asset mixes and the generated Pages/R2 boundary, without rebuilding models."""
import contextlib
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build_twin_static
import prepare_twin_cloudflare


class StaticPackageTests(unittest.TestCase):
    def test_inconsistent_plan_does_not_replace_existing_package(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            public = root / "twin/public"
            required = ["data/cities.json", "data/seattle/seattle-browser.json", "data/seattle/seattle-today-stream.json",
                        "data/seattle/seattle-hazards.json", "data/seattle/seattle-hazards.bin", "satellite/data.json",
                        "landuse/data.json", "landuse-v2/data.json", "hazard-ml/timeseries.json",
                        "data/waterfront-2080/waterfront-2080.glb", "landmarks/waterfront-2080/manifest.json"]
            for relative in required:
                path = public / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"planId": "stale" if "hazards.json" in relative else "current"}))
            output = root / "runs/twin-static"
            output.mkdir(parents=True)
            (output / "keep.txt").write_text("previous valid package")
            with patch.object(build_twin_static, "ROOT", root), patch("sys.argv", ["build"]):
                message = io.StringIO()
                with contextlib.redirect_stderr(message), self.assertRaises(SystemExit) as error:
                    build_twin_static.main()
            self.assertEqual(error.exception.code, 2)
            self.assertIn("refer to different plans", message.getvalue())
            self.assertEqual((output / "keep.txt").read_text(), "previous valid package")
            self.assertEqual(list(output.parent.glob("*.previous-*")), [])

    def test_missing_hazard_asset_fails_before_building(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for relative in ["data/cities.json", "data/seattle/seattle-browser.json", "data/seattle/seattle-today-stream.json"]:
                path = root / "twin/public" / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("{}")
            with patch.object(build_twin_static, "ROOT", root), patch("sys.argv", ["build"]):
                with patch.object(build_twin_static.subprocess, "run") as run:
                    message = io.StringIO()
                    with contextlib.redirect_stderr(message), self.assertRaises(SystemExit):
                        build_twin_static.main()
                    run.assert_not_called()
                    self.assertIn("seattle-hazards.json", message.getvalue())

    def test_split_preserves_source_and_invalidates_changed_origin_asset_urls(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "lite"
            (source / "assets").mkdir(parents=True)
            (source / "data").mkdir()
            (source / "data/cities.json").write_text("{}")
            (source / "inventory.json").write_text("{}")
            html = '<script src="./assets/main.js"></script><script src="./assets/future.js"></script>'
            (source / "index.html").write_text(html)
            (source / "future.html").write_text('<a href="./data/model.glb">Download</a>')
            for name in ["main", "future"]:
                (source / f"assets/{name}.js").write_text("const base='./data/';")
            names = []
            for index, origin in enumerate(["https://first.test/data/", "https://second.test/data/"]):
                output = root / f"prepared{index}"
                argv = ["prepare", "--source", str(source), "--output", str(output), "--data-origin", origin]
                with patch("sys.argv", argv), contextlib.redirect_stdout(io.StringIO()):
                    prepare_twin_cloudflare.main()
                self.assertFalse((output / "pages/data").exists())
                self.assertTrue((output / "r2/data/cities.json").exists())
                for link in re.findall(r'src="\./([^"]+)"', (output / "pages/index.html").read_text()):
                    self.assertTrue((output / "pages" / link).exists(), link)
                assets = list((output / "pages/assets").glob("*.js"))
                self.assertTrue(all(origin in asset.read_text() for asset in assets))
                names.append({asset.name for asset in assets})
                self.assertEqual((source / "index.html").read_text(), html)
                self.assertTrue((source / "data/cities.json").exists())
            self.assertTrue(names[0].isdisjoint(names[1]), "a changed origin must not reuse immutable asset URLs")


if __name__ == "__main__":
    unittest.main()
