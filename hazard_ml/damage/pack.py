"""Pack exactly the frozen manifest observations, excluding unfinished/orphan crops."""

import argparse
import json
from pathlib import Path
import tarfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("Refusing to replace an input archive")
    manifest = json.loads((args.data / "manifest.json").read_text())
    names = ["manifest.json"] + sorted({value for row in manifest["samples"] for value in row["images"].values()})
    with tarfile.open(args.output, "w:gz", compresslevel=3) as target:
        for name in names:
            path = (args.data / name).resolve()
            if not path.is_relative_to(args.data.resolve()):
                raise ValueError("Observation path escapes dataset")
            target.add(path, arcname=name, recursive=False)
    print(f"Packed {len(names) - 1} images, {args.output.stat().st_size} bytes")


if __name__ == "__main__":
    main()
