"""Tests of the server check (#i63): the cell pick is fixed, and the written table matches the log."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import server_check  # noqa: E402


def style_file(folder: Path, count: int) -> Path:
    features = [{"type": "Feature", "properties": {"kind": "park" if i % 5 == 0 else "new homes", "residents": float(i % 7)},
                 "geometry": {"type": "Polygon", "coordinates": [[[i, 0], [i + 1, 0], [i + 1, 1], [i, 1], [i, 0]]]}}
                for i in range(count)]
    path = folder / "style.geojson"
    path.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    return path


class Pick(unittest.TestCase):
    def test_largest_first_then_a_seeded_draw_without_repeats(self):
        with tempfile.TemporaryDirectory() as folder:
            path = style_file(Path(folder), 100)
            sites = server_check.pick(path)
            self.assertEqual(sites, server_check.pick(path))
        self.assertEqual([s["id"] for s in sites], [f"L{n:02d}" for n in range(1, 11)] + [f"R{n:02d}" for n in range(1, 11)])
        self.assertTrue(all(s["properties"]["residents"] == 6.0 for s in sites[:10]))
        self.assertEqual(len({s["properties"]["cell_index"] for s in sites}), 20)

    def test_few_cells_gives_fewer_sites(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(len(server_check.pick(style_file(Path(folder), 15))), 12)


class WrittenFiles(unittest.TestCase):
    def test_every_written_check_has_a_logged_answer_per_cell(self):
        data = server_check.ROOT / "data"
        # Each sample belongs to the plan that supplied its polygons.
        checks = sorted(data.glob("server-check/*.json")) + sorted(data.glob("history/*/data/server-check/*.json"))
        self.assertTrue(checks, "Expected at least one recorded server sample")
        for f in checks:
            doc = json.loads(f.read_text())
            source = doc.get("style_source")
            sites = server_check.pick(server_check.ROOT / source if source else f.parents[1] / "styles" / f"{doc['city']}-{doc['style']}.geojson")
            if doc.get("scope") == "historical before #i134":
                self.assertTrue(doc["new_plan_check_pending"])
                self.assertIn("data/variants/", source)
            found = server_check.answers(sites)
            self.assertEqual(sorted(found), sorted(s["id"] for s in sites), f"{f.name}: the plan changed, send the sites again")
            self.assertEqual({c["id"]: c["call_id"] for c in doc["cells"]}, {k: v["call_id"] for k, v in found.items()})


if __name__ == "__main__":
    unittest.main()
