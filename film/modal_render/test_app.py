"""Local guards for a paid-compute boundary; no remote GPU work in tests."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from film.modal_render import app


class RenderGuards(unittest.TestCase):
    def test_shared_model_alias_requires_explicit_producer_revision(self):
        with patch.object(app.volume, "listdir") as remote:
            with self.assertRaisesRegex(ValueError, "current producer receipt"):
                app.main(upload_models=True)
            remote.assert_not_called()

    def test_compute_ceiling_precedes_any_remote_or_local_write(self):
        with patch.object(app.volume, "listdir") as remote:
            with self.assertRaisesRegex(ValueError, "exceeds"):
                app.main(script="no-file.py", frames="1-84", containers=4, timeout=1200, max_cost=.01)
            remote.assert_not_called()

    def test_odd_resolution_is_refused_before_submission(self):
        with patch.object(app.volume, "listdir") as remote:
            with self.assertRaisesRegex(ValueError, "Even dimensions"):
                app.main(script="no-file.py", width=1919)
            remote.assert_not_called()

    def test_inclusive_sparse_frames(self):
        self.assertEqual(app.frame_list("12-14,0,7"), [0, 7, 12, 13, 14])

    def test_reject_ambiguous_or_unbounded_frames(self):
        for value in ("3-1", "1,1", "1-3,2-4", "-1", "", "0-2400"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                app.frame_list(value)

    def test_existing_content_skips_upload(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "city.glb"
            source.write_bytes(b"immutable city")
            import hashlib
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            from types import SimpleNamespace
            with patch.object(app.volume, "listdir", return_value=[SimpleNamespace(path=f"assets/{digest}/city.glb")]), \
                 patch.object(app.volume, "batch_upload") as upload:
                result = app.upload_once(source, "city")
                self.assertEqual(result["path"], f"/vol/assets/{digest}/city.glb")
                self.assertEqual(result["bytes"], 14)
                upload.assert_not_called()

    def test_fetch_refuses_overwriting_local_work(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "frame.png"
            target.write_bytes(b"peer data")
            with self.assertRaises(FileExistsError):
                app.fetch("remote", target)
            self.assertEqual(target.read_bytes(), b"peer data")


if __name__ == "__main__":
    unittest.main()
