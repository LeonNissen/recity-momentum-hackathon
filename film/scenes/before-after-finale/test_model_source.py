"""Reject stale or falsely relabelled exports before costly rendering."""
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from model_source import equivalent, verify


class ExportProvenanceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / "input.json").write_bytes(b"source input")
        doc = {"asset": {"version": "2.0"}, "extras": {"modelId": "fixture", "sha256": {
            "input.json": hashlib.sha256(b"source input").hexdigest()}}}
        raw = json.dumps(doc).encode()
        raw += b" " * (-len(raw) % 4)
        self.glb = struct.pack("<III", 0x46546C67, 2, 20+len(raw)) + struct.pack("<II", len(raw), 0x4E4F534A) + raw
        (self.root / "seattle-2080.glb").write_bytes(self.glb)
        self.record = {"sha256": hashlib.sha256(self.glb).hexdigest(), "bytes": len(self.glb), "modelId": "fixture"}
        self.manifest = {"producer_model_commit": "a"*40, "files": {"seattle-2080.glb": self.record}}
        self.save()

    def save(self):
        (self.root / "model-source.json").write_text(json.dumps(self.manifest))

    @patch("model_source.subprocess.check_output", return_value="")
    def test_retains_actual_producer_when_later_changes_are_outside_model_scope(self, _git):
        result = verify(self.root, self.root, "b"*40)
        self.assertEqual(result["producer_model_commit"], "a"*40)
        self.assertEqual(result["verified_against_origin_main"], "b"*40)

    @patch("model_source.subprocess.check_output", return_value="tools/model3d/future_architecture.py\n")
    def test_model_code_change_requires_new_export(self, _git):
        with self.assertRaisesRegex(ValueError, "new shared export"):
            equivalent(self.root, "a"*40, "b"*40)

    @patch("model_source.subprocess.check_output", return_value="")
    def test_corrupted_model_bytes_are_rejected(self, _git):
        (self.root / "seattle-2080.glb").write_bytes(self.glb + b"corruption")
        with self.assertRaisesRegex(ValueError, "Model bytes"):
            verify(self.root, self.root, "b"*40)

    @patch("model_source.subprocess.check_output", return_value="")
    def test_stale_embedded_input_is_rejected(self, _git):
        (self.root / "input.json").write_bytes(b"changed plan input")
        with self.assertRaisesRegex(ValueError, "Stale embedded"):
            verify(self.root, self.root, "b"*40)

    @patch("model_source.subprocess.check_output", return_value="")
    def test_mismatched_model_id_is_rejected(self, _git):
        self.record["modelId"] = "other-export"
        self.save()
        with self.assertRaisesRegex(ValueError, "metadata"):
            verify(self.root, self.root, "b"*40)

    def test_short_revision_is_not_accepted_as_provenance(self):
        with self.assertRaisesRegex(ValueError, "40-character"):
            equivalent(self.root, "1788abd9", "b"*40)


if __name__ == "__main__":
    unittest.main()
