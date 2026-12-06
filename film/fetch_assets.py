"""Fetch the public CC0 film assets, keeping all binary files under runs/film/assets.

Only standard-library networking/ZIP support; no account, payment or model API.
"""

import argparse
import hashlib
import http.cookiejar
import json
import shutil
import urllib.request
import zipfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIMARY = ROOT.parents[2] if ROOT.parent.name == "worktrees" else ROOT


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def save(opener, url, path, expected):
    if path.exists():
        if digest(path) != expected:
            raise ValueError(f"Existing asset hash differs: {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".download")
    with opener.open(url, timeout=120) as source, temporary.open("wb") as target:
        shutil.copyfileobj(source, target, 1024 * 1024)
    if digest(temporary) != expected:
        raise ValueError(f"Download hash changed: {path}; review the source and manifest before adoption")
    temporary.rename(path)


def extract(archive, target):
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as package:
        for item in package.infolist():
            path = (target / item.filename).resolve()
            if not path.is_relative_to(target.resolve()):
                raise ValueError("Archive path leaves asset directory")
            if path.exists() and not item.is_dir():
                if zlib.crc32(path.read_bytes()) != item.CRC:
                    raise ValueError(f"Existing extracted asset differs: {path}")
            elif not path.exists():
                package.extract(item, target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="Comma-separated IDs from assets-manifest.json")
    parser.add_argument("--out", type=Path, default=PRIMARY / "runs/film/assets")
    args = parser.parse_args()
    manifest = json.loads((ROOT / "film/assets-manifest.json").read_text())
    chosen = set(args.only.split(",")) if args.only else {a["id"] for a in manifest["assets"]}
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    opener.addheaders = [("User-Agent", "Mozilla/5.0 (local film asset downloader)")]
    for asset in manifest["assets"]:
        if asset["id"] not in chosen:
            continue
        print("ASSET", asset["id"], asset["license"], flush=True)
        if asset["kind"] == "kenney":
            archive = args.out / asset["archive"]
            if not archive.exists():
                opener.open(asset["source_url"]).read()
                req = urllib.request.Request(
                    "https://kenney.nl/download-link/" + ("assets/" + asset["slug"]).encode().hex(),
                    headers={"Referer": asset["source_url"]},
                )
                url = json.loads(opener.open(req).read())["url"]
            else:
                url = asset["source_url"]
            save(opener, url, archive, asset["sha256"])
            extract(archive, args.out / asset["id"])
        else:
            for file in asset["files"]:
                save(opener, file["download_url"], args.out / file["path"], file["sha256"])
    print("Verified public asset downloads; no payment or account used", flush=True)


if __name__ == "__main__":
    main()
