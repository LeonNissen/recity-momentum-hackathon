"""Render only the physical CRT warning insert, then encode 1080p60."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from evidence import PRIMARY, load_evidence


def run(args):
    subprocess.run([str(a) for a in args], check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film/v4-scenes/opening-forecast")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--encode-only", action="store_true")
    args = p.parse_args()
    name = "opening-forecast-crt-native-preview" if args.preview else "opening-forecast-crt-native"
    frames = args.out / ("crt-native-preview" if args.preview else "crt-native-final")
    frames.mkdir(parents=True, exist_ok=True)
    width, samples, fps = (1920, 64, 8) if args.preview else (1920, 64, 12)
    if not args.encode_only:
        run(["uv", "run", "--no-project", "--python", "3.11", "--with", "bpy==4.5.*", "--with", "pillow", "python",
             Path(__file__).with_name("crt_scene.py"), "--out", frames, "--width", width, "--samples", samples,
             "--fps", fps, "--seconds", 8, "--metal"])
    out = args.out / f"{name}.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-threads", 2, "-framerate", fps, "-i", frames / "%05d.png",
         "-vf", "scale=1920:1080:flags=lanczos,fps=60", "-c:v", "libx264", "-threads", 2,
         "-crf", 18, "-preset", "fast", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out])
    compact = args.out / f"{name}-3s.mp4"
    run(["ffmpeg", "-y", "-v", "error", "-threads", 2, "-i", out, "-vf", "setpts=PTS*3/8,fps=60", "-t", 3,
         "-c:v", "libx264", "-threads", 2, "-crf", 18, "-pix_fmt", "yuv420p", "-movflags", "+faststart", compact])
    receipt = {"evidence":load_evidence(), "render":json.loads((frames / "render.json").read_text()),
               "mode":"physical CRT; opening shot", "native_fps":fps,
               "width":width, "samples":samples, "outputs":[]}
    for clip, seconds in ((out, 8), (compact, 3)):
        probe = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(clip)]))
        stream = probe["streams"][0]
        assert (stream["width"], stream["height"], stream["r_frame_rate"], int(stream["nb_frames"])) == (1920,1080,"60/1",seconds*60)
        assert len(probe["streams"]) == 1 and float(probe["format"]["duration"]) == seconds
        run(["ffmpeg", "-v", "error", "-threads", 2, "-i", clip, "-f", "null", "-"])
        receipt["outputs"].append({"path":str(clip), "probe":probe, "bytes":clip.stat().st_size,
                                   "sha256":hashlib.sha256(clip.read_bytes()).hexdigest(),"decode_errors":0})
    run(["ffmpeg", "-y", "-v", "error", "-threads", 2, "-i", out, "-vf", "fps=1,scale=480:270,tile=4x2",
         "-frames:v", 1, "-q:v", 2, args.out / f"{name}-contact.jpg"])
    (args.out / f"{name}-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(out, flush=True)


if __name__ == "__main__":
    main()
