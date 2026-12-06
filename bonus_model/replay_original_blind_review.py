"""Replay the original 69-case blind experiment with its frozen scorer and pinned input."""
import argparse
import json
from pathlib import Path
import review_seattle as frozen

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--score", type=Path)
    args = parser.parse_args()
    frozen.HERE = Path(__file__).resolve().parent / "results/seattle/frozen-69"
    if args.write:
        frozen.PACKET.write_text(json.dumps(frozen.packet(), indent=1) + "\n")
    else:
        print(json.dumps(frozen.score(json.loads(args.score.read_text())), indent=2))
