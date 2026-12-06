"""Judge log preservation, city lineage and freshness (#i216)."""

import json
import os
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest

import receipt_index


class ReceiptIndexTest(unittest.TestCase):
    def test_freshness_survives_different_process_hash_seeds(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / ".git").mkdir()
            (root / "data/calls").mkdir(parents=True)
            records = [
                {"id": "a", "tool": "find_place", "kind": "toolkit", "time_utc": "1",
                 "arguments": {"name": "Seattle"}, "response": {"ref": "ref-a"}},
                {"id": "b", "tool": "find_place", "kind": "toolkit", "time_utc": "2",
                 "arguments": {"name": "Seattle"}, "response": {"ref": "ref-b"}},
                {"id": "c", "tool": "check_city", "kind": "toolkit", "time_utc": "3",
                 "arguments": {"refs": ["ref-a", "ref-b"]}},
            ]
            for record in records:
                (root / "data/calls" / f"{record['id']}.json").write_text(json.dumps(record))
            for seed, mode in (("1", "--write"), ("9", "--check"), ("42", "--check")):
                result = subprocess.run([sys.executable, str(Path(receipt_index.__file__)), mode],
                                        cwd=root, env={**os.environ, "PYTHONHASHSEED": seed}, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_reference_lineage_and_unassigned_are_explicit(self):
        records = [
            {"id": "place", "tool": "find_place", "arguments": {"name": "Seattle"},
             "response": {"payload": {"candidates": [{"ref": "city-ref"}]}}},
            {"id": "check", "tool": "check_city", "arguments": {"boundary_ref": "city-ref"}},
            {"id": "own", "tool": "own", "sources": [{"path": "data/toolkit/check/grid.tif"}]},
            {"id": "unknown", "tool": "export_grid", "arguments": {"bbox": [-122, 47, -121, 48]}},
            {"id": "metric", "tool": "own", "numbers": [{"key": "mae_6h"}]},
            {"id": "save-first", "tool": "save_shapes", "response": {"payload": {"ref": "first-ref"}}},
            {"id": "save-last", "tool": "save_shapes", "arguments": {"append_to": "first-ref"},
             "numbers": [{"key": "seattle.shapes.count"}]},
        ]
        labels = receipt_index.city_labels(records)
        for rid in ("place", "check", "own"):
            self.assertEqual(labels[rid]["city"], ["seattle"])
        self.assertEqual(labels["unknown"]["city"], ["unassigned"])
        self.assertEqual(labels["metric"]["city"], ["unassigned"])
        self.assertEqual(labels["save-first"]["city"], ["seattle"])
        self.assertTrue(labels["check"]["city_evidence"]["seattle"].startswith("linked"))

    def test_lossless_records_and_output_changes_when_source_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "data/calls").mkdir(parents=True)
            record = {"id": "r", "tool": "check_city", "kind": "toolkit", "time_utc": "20261206T100000Z",
                      "status": "finished", "call_id": "native-id", "arguments": {"boundary_ref": "ref"},
                      "response": {"payload": {"population": 123456}}, "numbers": []}
            path = root / "data/calls/r.json"
            path.write_text(json.dumps(record))
            original_bytes = path.read_bytes()
            generated = receipt_index.generate(root)
            row = json.loads(generated[receipt_index.OUT / "log.jsonl"])
            self.assertEqual({k: v for k, v in row.items() if k != "index"}, record)
            self.assertEqual(path.read_bytes(), original_bytes)
            self.assertEqual(row["index"]["sha256"], receipt_index.calllog.sha256_of(path))
            record["response"]["payload"]["population"] += 1
            path.write_text(json.dumps(record))
            for name, content in receipt_index.generate(root).items():
                if name.name in ("log.jsonl", "manifest.json"):
                    self.assertNotEqual(content, generated[name])


if __name__ == "__main__":
    unittest.main()
