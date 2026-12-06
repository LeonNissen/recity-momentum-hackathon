"""Verify 96 native frames and encode the sole four-second D deliverable."""

import argparse
import hashlib
import json
import struct
from pathlib import Path

from evidence import PRIMARY
from finish_modal import probe, run
from variant_g import load_evidence_d


def validate(path, seconds, frames):
    result = probe(path)
    assert len(result["streams"]) == 1
    video = result["streams"][0]
    assert (video["width"], video["height"], video["r_frame_rate"], int(video["nb_frames"])) == (1920,1080,"24/1",frames)
    assert float(result["format"]["duration"]) == seconds
    run(["ffmpeg", "-v", "error", "-threads", 2, "-i", path, "-f", "null", "-"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=PRIMARY / "runs/film/v4-scenes/opening-forecast")
    args = parser.parse_args()
    farm = json.loads((args.source / "receipt.json").read_text())
    request = json.loads((args.source / "request.json").read_text())
    spec = json.loads((args.bundle / "scene.json").read_text())
    assert (farm["width"], farm["height"], farm["fps"], farm["frames"]) == (1920, 1080, 24, 96)
    assert farm["samples"] >= 64
    assert spec["seconds"] == 4 and spec["frames"] == 96
    assert load_evidence_d()["sources"] == spec["evidence"]["sources"]
    checked = []
    for batch in farm["batches"]:
        assert batch["backend"] in ("OPTIX", "CUDA")
        assert any(gpu in batch["hardware"] for gpu in ("H100", "H200"))
        for row in batch["frames"]:
            data = (args.source / "frames" / f"{row['frame']:06d}.png").read_bytes()
            assert data[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", data[16:24]) == (1920, 1080)
            assert hashlib.sha256(data).hexdigest() == row["sha256"]
            checked.append(row["frame"])
    assert sorted(checked) == list(range(1, 97))
    args.out.mkdir(parents=True, exist_ok=True)
    target = args.out / "opening-forecast-g-4s.mp4"
    if target.exists():
        raise FileExistsError(target)
    candidate = args.out / "opening-forecast-g-4s-candidate.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-threads", 2, "-framerate", 24, "-start_number", 1,
         "-i", args.source / "frames/%06d.png", "-vf", "fps=24", "-t", 4,
         "-c:v", "libx264", "-threads", 2, "-crf", 16, "-pix_fmt", "yuv420p", "-movflags", "+faststart", candidate])
    metadata = validate(candidate, 4, 96)
    candidate.replace(target)
    run(["ffmpeg", "-y", "-v", "error", "-threads", 2, "-i", target, "-vf",
         "fps=2,scale=480:270,tile=4x2", "-frames:v", 1, "-q:v", 2,
         args.out / "opening-forecast-g-4s-contact.jpg"])
    receipt = {"evidence": spec["evidence"], "native_fps": 24, "native_width": 1920,
               "native_height": 1080, "samples": farm["samples"], "source_frames_sha256_verified": len(checked),
               "app_id": request["app_id"], "farm": farm, "output": {"path": str(target),
               "bytes": target.stat().st_size, "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
               "probe": metadata, "decode_errors": 0}}
    (args.out / "opening-forecast-g-receipt.json").write_text(json.dumps(receipt, indent=2)+"\n")
    print(target, flush=True)


if __name__ == "__main__":
    main()
