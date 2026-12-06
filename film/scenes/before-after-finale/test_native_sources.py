"""Reject delivery-sized encodes whose underlying city frames are smaller."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from render import verify_native_sources


class NativeSourcesTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "frames").mkdir()

    def frame(self, number, size=(1920, 1080)):
        Image.new("RGB", size).save(self.root / "frames" / f"{number:06d}.png")

    def probe(self, size=(1920, 1080)):
        return patch("render.subprocess.check_output", return_value=json.dumps({
            "streams": [{"width": size[0], "height": size[1]}]}).encode())

    def test_native_sources_accepted(self):
        self.frame(1)
        self.frame(2)
        with self.probe():
            verify_native_sources(self.root, 2)

    def test_upscaled_video_does_not_hide_small_city_frames(self):
        self.frame(1, (960, 540))
        with self.probe(), self.assertRaisesRegex(ValueError, "no upscaling"):
            verify_native_sources(self.root, 1)

    def test_later_small_frame_is_rejected(self):
        self.frame(1)
        self.frame(2, (960, 540))
        with self.probe(), self.assertRaisesRegex(ValueError, "frame 2"):
            verify_native_sources(self.root, 2)

    def test_small_encoded_video_is_rejected(self):
        self.frame(1)
        with self.probe((960, 540)), self.assertRaisesRegex(ValueError, "source video"):
            verify_native_sources(self.root, 1)

    def test_missing_source_frame_is_rejected(self):
        self.frame(1)
        with self.probe(), self.assertRaises(FileNotFoundError):
            verify_native_sources(self.root, 2)


if __name__ == "__main__":
    unittest.main()
