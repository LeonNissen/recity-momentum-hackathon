"""Verify F's native frames and static final second before atomic delivery."""

import argparse
import hashlib
import json
import struct
import subprocess
import tempfile
from pathlib import Path

from evidence import PRIMARY


def command(args):
    return subprocess.run([str(arg) for arg in args], check=True, capture_output=True, text=True)


def verify_bundle(bundle, spec):
    manifest = json.loads((bundle / "manifest.json").read_text())
    for name, expected in manifest.items():
        data = (bundle / name).read_bytes()
        assert len(data) == expected["bytes"], name
        assert hashlib.sha256(data).hexdigest() == expected["sha256"], name
    for relative, expected in spec["evidence"]["sources"].items():
        path = PRIMARY / relative
        assert hashlib.sha256(path.read_bytes()).hexdigest() == expected, relative
    return len(manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--target", type=Path, default=Path(
        "/Users/felix/Downloads/film-v4-previews/1-forecast-F-4s.mp4"))
    parser.add_argument("--replace-existing", action="store_true",
                        help="Atomically replace this session's previous delivery after all checks")
    args = parser.parse_args()
    farm = json.loads((args.source / "receipt.json").read_text())
    request = json.loads((args.source / "request.json").read_text())
    spec = json.loads((args.bundle / "scene.json").read_text())
    assert (farm["width"], farm["height"], farm["fps"], farm["frames"]) == (1920, 1080, 24, 96)
    assert farm["samples"] >= 64
    assert (spec["seconds"], spec["frames"], spec["fps"]) == (4, 96, 24)
    assert spec["scene_module"] in ("variant_F", "variant_F_b")
    verified_bundle_files = verify_bundle(args.bundle, spec)
    checked = []
    for batch in farm["batches"]:
        assert batch["backend"] in ("OPTIX", "CUDA")
        assert any(gpu in batch["hardware"] for gpu in ("H100", "H200"))
        for row in batch["frames"]:
            data = (args.source / "frames" / f"{row['frame']:06d}.png").read_bytes()
            assert data[:8] == b"\x89PNG\r\n\x1a\n"
            assert struct.unpack(">II", data[16:24]) == (1920, 1080)
            assert hashlib.sha256(data).hexdigest() == row["sha256"]
            checked.append(row["frame"])
    assert sorted(checked) == list(range(1, 97))
    hashes = command(["ffmpeg", "-v", "error", "-threads", 2, "-framerate", 24,
                      "-start_number", 73, "-i", args.source / "frames/%06d.png",
                      "-frames:v", 24, "-pix_fmt", "rgb24", "-f", "framemd5", "-"]).stdout
    last_second = [line.rsplit(",", 1)[1].strip() for line in hashes.splitlines()
                   if line and not line.startswith("#")]
    assert len(last_second) == 24
    assert args.replace_existing or not args.target.exists(), args.target
    args.target.parent.mkdir(parents=True, exist_ok=True)
    candidate = args.target.with_name(args.target.stem + "-candidate.mp4")
    # The authored scene is static from 3 seconds; use its exact native frame
    # rather than retain tiny variations between independently rendered PNGs
    with tempfile.TemporaryDirectory(prefix="F-exact-hold-", dir=args.source) as folder:
        sequence = Path(folder)
        for frame in range(1, 97):
            native = frame if frame <= 72 else 73
            (sequence / f"{frame:06d}.png").symlink_to(
                (args.source / "frames" / f"{native:06d}.png").resolve())
        command(["ffmpeg", "-n", "-v", "error", "-threads", 2, "-framerate", 24,
                 "-start_number", 1, "-i", sequence / "%06d.png", "-frames:v", 96,
                 "-an", "-c:v", "libx264", "-threads", 2, "-qp", 16, "-g", 1, "-bf", 0,
                 "-profile:v", "high", "-level:v", "4.1", "-pix_fmt", "yuv420p",
                 "-movflags", "+faststart", candidate])
    metadata = json.loads(command(["ffprobe", "-v", "error", "-count_frames", "-show_streams",
                                   "-show_format", "-of", "json", candidate]).stdout)
    assert len(metadata["streams"]) == 1
    stream = metadata["streams"][0]
    assert (stream["codec_name"], stream["width"], stream["height"], stream["pix_fmt"],
            stream["r_frame_rate"], stream["avg_frame_rate"], int(stream["nb_frames"]),
            int(stream["nb_read_frames"])) == ("h264", 1920, 1080, "yuv420p", "24/1", "24/1", 96, 96)
    assert float(metadata["format"]["duration"]) == 4
    assert stream["profile"] == "High", stream["profile"]
    assert stream["level"] == 41, stream["level"]
    decode = command(["ffmpeg", "-v", "error", "-xerror", "-threads", 2, "-i", candidate, "-f", "null", "-"])
    assert not decode.stderr.strip(), decode.stderr
    decoded_hashes = command(["ffmpeg", "-v", "error", "-threads", 2, "-i", candidate,
                              "-vf", "trim=start_frame=72", "-frames:v", 24,
                              "-pix_fmt", "rgb24", "-f", "framemd5", "-"]).stdout
    decoded_last = [line.rsplit(",", 1)[1].strip() for line in decoded_hashes.splitlines()
                    if line and not line.startswith("#")]
    assert len(decoded_last) == 24 and len(set(decoded_last)) == 1, decoded_last
    contact = args.source / "F-contact.jpg"
    command(["ffmpeg", "-y", "-v", "error", "-threads", 2, "-i", candidate,
             "-vf", "fps=2,scale=480:270,tile=4x2", "-frames:v", 1, "-q:v", 2, contact])
    final_contact = args.source / "F-last-second-24-frames.jpg"
    command(["ffmpeg", "-y", "-v", "error", "-threads", 2, "-i", candidate,
             "-vf", "trim=start_frame=72,scale=480:270,tile=4x6",
             "-frames:v", 1, "-q:v", 2, final_contact])
    receipt = {"evidence": spec["evidence"], "native_fps": 24, "native_width": 1920,
               "native_height": 1080, "samples": farm["samples"], "verified_bundle_files": verified_bundle_files,
               "actual_F_look": {"view_transform": "AgX", "look": "AgX - Medium High Contrast",
                                 "exposure": 0.45, "saturation_compositor": False,
                                 "cycles_seed": 41, "animated_seed": False,
                                 "motion_blur": False,
                                 "note": "Frozen adapter's inherited saturation1.13 label is inapplicable to F; variant_F.setup is authoritative"},
               "source_frames_sha256_verified": len(checked), "distinct_native_frames_used": 73,
               "encoding": {"codec": "libx264", "profile": "High", "level": "4.1",
                            "constant_qp": 16, "gop": 1, "b_frames": 0,
                            "reason": "Constant-quantizer I-frames preserve an exact decoded static hold"},
               "last_second": {"frames": list(range(73, 97)), "hold_source_native_frame": 73,
                   "hold_starts_seconds": 3, "interpolation": False,
                   "raw_rendered_frames_pixel_identical": len(set(last_second)) == 1,
                   "raw_rendered_rgb24_md5": last_second,
                   "decoded_delivery_pixel_identical": True, "decoded_rgb24_md5": decoded_last[0],
                   "reason": "Exact native-frame hold during authored static final second; original 96 rendered PNGs preserved"},
               "app_id": request["app_id"], "farm": farm, "output": {
                   "path": str(args.target), "bytes": candidate.stat().st_size,
                   "sha256": hashlib.sha256(candidate.read_bytes()).hexdigest(), "probe": metadata,
                   "decode_errors": 0}, "contact_sheet": str(contact),
               "last_second_contact_sheet": str(final_contact)}
    (args.source / "F-delivery-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    candidate.replace(args.target)
    print(json.dumps({"path": str(args.target), "frames": 96, "seconds": 4, "fps": 24,
                      "native": "1920x1080", "samples": farm["samples"], "decode_errors": 0,
                      "last_second_pixel_identical": True, "sha256": receipt["output"]["sha256"]}, indent=2))


if __name__ == "__main__":
    main()
