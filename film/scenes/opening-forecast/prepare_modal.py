"""Create an immutable, small farm bundle from the real data, without a job."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from crt_scene import display
from evidence import load_evidence


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    evidence = load_evidence()
    fps, seconds = 24, 8
    timeline = []
    for frame in range(1, fps * seconds + 1):
        t = (frame - 1) / fps
        warning = display(evidence, t, args.out / f"phosphor-{frame:05d}.png")
        timeline.append({"frame":frame,"time":t,"warning":warning})
    for name in ("crt_scene.py", "evidence.py", "farm_adapter.py"):
        shutil.copy2(Path(__file__).with_name(name), args.out / name)
    (args.out / "scene.json").write_text(json.dumps({"fps":fps,"seconds":seconds,"frames":fps*seconds,
                                                    "timeline":timeline,"evidence":evidence},indent=2)+"\n")
    manifest = {p.name:{"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
                for p in sorted(args.out.iterdir()) if p.is_file()}
    (args.out / "manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(args.out, flush=True)


if __name__ == "__main__":
    main()
