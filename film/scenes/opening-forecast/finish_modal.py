"""Verify retrieved native frames, then deliver only this scene at 1080p60."""

import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path

from evidence import PRIMARY, load_evidence


def run(args):
    subprocess.run([str(a) for a in args], check=True)


def probe(path):
    return json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format",
                                              "-of", "json", str(path)]))


def validate(path, seconds, frames):
    result = probe(path)
    video = result["streams"][0]
    assert len(result["streams"]) == 1
    assert (video["width"],video["height"],video["r_frame_rate"],int(video["nb_frames"])) == (1920,1080,"60/1",frames)
    assert float(result["format"]["duration"]) == seconds
    run(["ffmpeg", "-v", "error", "-threads", 2, "-i", path, "-f", "null", "-"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=PRIMARY / "runs/film/v4-scenes/opening-forecast")
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--variant-b", action="store_true")
    parser.add_argument("--variant-c", action="store_true")
    args = parser.parse_args()
    farm = json.loads((args.source / "receipt.json").read_text())
    request = json.loads((args.source / "request.json").read_text())
    assert (farm["width"],farm["height"],farm["fps"],farm["frames"]) == (1920,1080,24,192)
    assert farm["samples"] >= 64
    assert not (args.variant_b and args.variant_c)
    if args.variant_c:
        from variant_c import load_evidence_c
        evidence = load_evidence_c()
    elif args.variant_b:
        from evidence import load_evidence_b
        evidence = load_evidence_b()
    else:
        evidence = load_evidence()
    bundle = json.loads((args.bundle / "scene.json").read_text())
    assert evidence["sources"] == bundle["evidence"]["sources"]
    evidence = bundle["evidence"]
    checked = []
    for batch in farm["batches"]:
        assert batch["backend"] in ("OPTIX", "CUDA") and "H100" in batch["hardware"]
        for row in batch["frames"]:
            path = args.source / "frames" / f"{row['frame']:06d}.png"
            data = path.read_bytes()
            assert data[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II",data[16:24]) == (1920,1080)
            assert hashlib.sha256(data).hexdigest() == row["sha256"]
            checked.append(row["frame"])
    assert sorted(checked) == list(range(1,193))
    args.out.mkdir(parents=True, exist_ok=True)
    outputs = []
    name = "opening-forecast-crt-b" if args.variant_b else "opening-forecast-crt-native"
    if args.variant_c:
        name = "opening-forecast-crt-c"
    cuts = [("",8,"fps=60"),("-3s",3,"setpts=PTS*3/8,fps=60")]
    if args.variant_c:
        cuts.append(("-4s",4,"setpts=PTS/2,fps=60"))
    input_args = ["-i", args.source / "clip.mp4"]
    if args.variant_c:
        input_args = ["-framerate",24,"-start_number",1,"-i",args.source / "frames/%06d.png"]
    for suffix, seconds, filter_ in cuts:
        path = args.out / f"{name}{suffix}.mp4"
        candidate = args.out / f"{name}{suffix}-candidate.mp4"
        run(["ffmpeg", "-y", "-v", "error", "-threads", 2, *input_args, "-vf", filter_,
             "-t", seconds, "-c:v", "libx264", "-threads", 2, "-crf", 16, "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", candidate])
        metadata = validate(candidate, seconds, seconds*60)
        candidate.replace(path)
        outputs.append({"path":str(path),"bytes":path.stat().st_size,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
                        "probe":metadata,"decode_errors":0})
    run(["ffmpeg", "-y", "-v", "error", "-threads", 2, "-i", outputs[0]["path"], "-vf",
         "fps=1,scale=480:270,tile=4x2", "-frames:v", 1, "-q:v", 2, args.out / f"{name}-contact.jpg"])
    receipt = {"evidence":evidence,"native_fps":24,"native_width":1920,"native_height":1080,"samples":farm["samples"],
               "source_frames_sha256_verified":len(checked),"app_id":request["app_id"],"farm":farm,"outputs":outputs}
    (args.out / f"{name}-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(outputs[-1 if args.variant_c else 0]["path"],flush=True)


if __name__ == "__main__":
    main()
