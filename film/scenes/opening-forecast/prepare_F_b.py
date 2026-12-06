"""Freeze modern F at four native seconds; preserve D data and timing."""

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from variant_F_b import display, load_evidence_F


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=False)
    evidence = load_evidence_F()
    timeline = []
    for frame in range(1,97):
        t = (frame-1)/24
        warning = display(evidence,t,args.out/f"phosphor-{frame:05d}.png")
        timeline.append({"frame":frame,"time":t,"warning":warning})
    for name in ("crt_scene.py","evidence.py","variant_c.py","variant_d.py","farm_adapter_d.py","variant_F.py","farm_adapter_F.py","variant_F_b.py","farm_adapter_F_b.py","c-quantiles.json"):
        shutil.copy2(Path(__file__).with_name(name),args.out/name)
    (args.out/"scene.json").write_text(json.dumps({"scene_module":"variant_F_b","fps":24,"seconds":4,
                                                   "frames":96,"timeline":timeline,"evidence":evidence},indent=2)+"\n")
    manifest={p.name:{"bytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
              for p in sorted(args.out.iterdir()) if p.is_file()}
    (args.out/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(args.out,flush=True)


if __name__ == "__main__":
    main()
