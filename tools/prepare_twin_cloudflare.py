"""Prepare (never upload) Pages and R2 directories from the portable lite twin."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from build_twin_static import ROOT, copy_tree, inventory, preserve


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "runs/twin-static-lite")
    parser.add_argument("--output", type=Path, default=ROOT / "runs/twin-static-cloudflare")
    parser.add_argument("--data-origin", required=True, help="Public bucket URL ending with /data/")
    args = parser.parse_args()
    origin = urlparse(args.data_origin)
    if not (origin.scheme == "https" or origin.hostname in {"127.0.0.1", "localhost"}):
        parser.error("HTTPS public data origin required (HTTP allowed for loopback verification)")
    if origin.username or origin.password or origin.query or origin.fragment or not args.data_origin.endswith("/data/"):
        parser.error("Use a public URL ending in /data/, without credentials, query or fragment")
    source, output = args.source.resolve(), args.output.resolve()
    if not (source / "inventory.json").exists():
        parser.error("Run make twin-static first")
    preserve(output)
    output.mkdir(parents=True)
    pages, r2 = output / "pages", output / "r2"
    copy_tree(source, pages)
    r2.mkdir()
    (pages / "data").rename(r2 / "data")
    changed = []
    for path in [*pages.glob("*.html"), *pages.glob("assets/*.js")]:
        before = path.read_text()
        after = re.sub(r'''(["'`])\./data/''', lambda match: match[1] + args.data_origin, before)
        if before != after:
            path.write_text(after)
            changed.append(path.relative_to(pages).as_posix())
    if len(changed) < 3:
        raise RuntimeError("Expected explorer, model and saved-city data roots; inspect the build before uploading")
    # Changing the public origin must invalidate immutable browser/CDN asset URLs too.
    suffix = hashlib.sha256(args.data_origin.encode()).hexdigest()[:12]
    renamed = {}
    for relative in changed:
        path = pages / relative
        if path.suffix == ".js":
            new = path.with_name(path.stem + "-r2-" + suffix + ".js")
            path.rename(new)
            renamed[path.name] = new.name
    for path in [*pages.glob("*.html"), *pages.glob("assets/*.js")]:
        before = path.read_text()
        after = before
        for old, new in renamed.items():
            after = after.replace(old, new)
        if after != before:
            path.write_text(after)
    # CORS must be set on the bucket by its owner. Keep this template outside both upload roots.
    cors = [{"AllowedOrigins": ["https://REPLACE_WITH_PROJECT.pages.dev"],
             "AllowedMethods": ["GET", "HEAD"], "AllowedHeaders": ["Range"],
             "ExposeHeaders": ["ETag", "Content-Range", "Content-Length", "Content-Encoding"], "MaxAgeSeconds": 3600}]
    (output / "r2-cors.json").write_text(json.dumps(cors, indent=2) + "\n")
    report = {"data_origin": args.data_origin, "rewritten": changed, "renamed_assets": renamed,
              "pages": inventory(pages), "r2": inventory(r2)}
    (output / "inventory.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"pages_bytes": report["pages"]["total_bytes"], "r2_bytes": report["r2"]["total_bytes"],
                      "pages_files": report["pages"]["files"], "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()
