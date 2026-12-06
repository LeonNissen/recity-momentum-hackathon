"""Regression: a clock-invalid candidate must not overwrite a ready local cut."""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from render_v2 import verified_delivery


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "local ffmpeg/ffprobe required")
class DeliveryTest(unittest.TestCase):
    def test_bad_clock_keeps_previous_delivery(self):
        with tempfile.TemporaryDirectory(prefix="film-delivery-") as directory:
            directory = Path(directory)
            candidate, ready = directory / "candidate.mp4", directory / "ready.mp4"
            subprocess.run([
                "ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=black:s=16x16:r=60:d=59",
                "-c:v", "libx264", "-threads", "2", "-preset", "ultrafast", candidate,
            ], check=True)
            previous = b"previous ready delivery must survive"
            ready.write_bytes(previous)
            with self.assertRaises(AssertionError):
                verified_delivery(candidate, ready)
            self.assertEqual(ready.read_bytes(), previous)


if __name__ == "__main__":
    unittest.main()
