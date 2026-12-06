"""Media integration regressions: source changes and delivery clock/dimensions."""

import json
import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from assemble_feedback import audit, model_inputs, render_edit, timeline
from render import ROOT, probe, sha


class SourceChecks(unittest.TestCase):
    def test_unchanged_export_rejects_changed_embedded_plan_source(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            source, model = directory / "plan.json", directory / "city.glb"
            source.write_text("old plan")
            chunk = json.dumps({"extras": {"sha256": {"plan.json": sha(source)}}}).encode()
            chunk += b" " * (-len(chunk) % 4)
            model.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 20 + len(chunk), len(chunk), 0x4E4F534A) + chunk)
            self.assertEqual(model_inputs(model, directory)["verified_embedded_inputs"], 1)
            source.write_text("revised plan")
            with self.assertRaisesRegex(ValueError, "embedded source changed: plan.json"):
                model_inputs(model, directory)

    def test_changed_media_is_rejected_even_with_an_unchanged_receipt(self):
        edit = json.loads((ROOT / "film/feedback-edit.json").read_text())
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            media, receipt = directory / "scene.mp4", directory / "receipt.json"
            media.write_bytes(b"delivered scene")
            original = sha(media)
            receipt.write_text(json.dumps({"sha256": original}))
            selection = {"shots": {"forecast": {
                "path": str(media), "sha256": original,
                "receipt": str(receipt), "receipt_sha256": sha(receipt),
                "in_frame": 0, "evidence": "Historical replay", "quality": "preview",
            }}}
            media.write_bytes(b"scene replaced after selection")
            with patch("assemble_feedback.probe", return_value={
                "streams": [{"codec_type": "video", "duration": "20"}], "format": {},
            }):
                report = audit(edit, selection, film=directory, brand=directory)
            self.assertFalse(report["ready"])
            self.assertIn("forecast: selected MP4 hash is absent or changed", report["errors"])

    def test_bad_preflight_cannot_start_any_encode(self):
        with patch("assemble_feedback.run") as encode:
            with self.assertRaisesRegex(ValueError, "preflight failed"):
                render_edit({}, {"ready": False}, Path("unwritten.mp4"))
            encode.assert_not_called()


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg/ffprobe required")
class EncodeChecks(unittest.TestCase):
    def test_mixed_dimensions_and_cadence_preserve_the_60_second_clock(self):
        with tempfile.TemporaryDirectory(prefix="film-feedback-regression-") as directory:
            directory = Path(directory)
            wide, tall, still = directory / "wide.mp4", directory / "tall.mp4", directory / "still.png"
            for destination, size, fps in [(wide, "64x36", 24), (tall, "36x64", 30)]:
                subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                                f"color=0x244C52:s={size}:r={fps}:d=8", "-c:v", "libx264",
                                "-threads", "2", "-preset", "ultrafast", destination], check=True)
            subprocess.run(["ffmpeg", "-v", "error", "-i", wide, "-frames:v", "1", still], check=True)
            edit = {"fps": 60, "shots": [
                {"id": "intro", "frames": 180, "brand": "intro.mp4"},
                {"id": "content", "frames": 3120, "still": "still.png"},
                {"id": "outro", "frames": 300, "brand": "outro.mp4"},
            ]}
            report = {"ready": True, "timeline": timeline(edit), "sources": {
                "intro": {"path": str(wide), "in_frame": 60},
                "content": {"path": str(still)}, "outro": {"path": str(tall)},
            }}
            output = directory / "delivery.mp4"
            contact = directory / "delivery-contact.jpg"
            contact.write_bytes(b"old contact must be replaced on a recut")
            render_edit(edit, report, output)
            info = probe(output)
            self.assertEqual(int(info["streams"][0]["nb_frames"]), 3600)
            self.assertAlmostEqual(float(info["format"]["duration"]), 60, places=2)
            self.assertEqual((info["streams"][0]["width"], info["streams"][0]["height"]), (1920, 1080))
            self.assertTrue(contact.read_bytes().startswith(b"\xff\xd8"), "Re-cut must replace its stale contact sheet")


if __name__ == "__main__":
    unittest.main()
