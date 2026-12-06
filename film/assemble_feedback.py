"""Preflight a pinned next-cut selection; render only explicitly selected media.

No discovery automatically selects a preview. No scene export/render, paid API or
source-owner write occurs here. See film/README.md for the handoff contract.
"""

import argparse
import csv
import json
import shutil
import struct
import subprocess
import tempfile
import time
from pathlib import Path

from render import PRIMARY, ROOT, SKILL, drawtext, probe, run, sha
from render_v2 import verified_delivery


def timeline(edit):
    if edit["fps"] != 60 or sum(s["frames"] for s in edit["shots"]) != 3600:
        raise ValueError("Edit must have exactly 3,600 frames at 60 fps")
    if edit["shots"][0].get("brand") != "intro.mp4" or edit["shots"][0]["frames"] != 180:
        raise ValueError("Preserve the organiser's three-second intro")
    if edit["shots"][-1].get("brand") != "outro.mp4" or edit["shots"][-1]["frames"] != 300:
        raise ValueError("Preserve the organiser's five-second outro")
    ids, start, result = set(), 0, []
    for shot in edit["shots"]:
        if shot["id"] in ids or shot["frames"] <= 0:
            raise ValueError("Shot IDs must be unique and lengths positive")
        ids.add(shot["id"])
        result.append({**shot, "start_frame": start, "end_frame": start + shot["frames"]})
        start += shot["frames"]
    return result


def model_inputs(path, root):
    with path.open("rb") as handle:
        header = handle.read(20)
        if len(header) != 20:
            raise ValueError("Incomplete GLB header")
        magic, version, total, length, kind = struct.unpack("<4sIIII", header)
        if magic != b"glTF" or version != 2 or total != path.stat().st_size or kind != 0x4E4F534A:
            raise ValueError("Incomplete or invalid GLB container")
        metadata = json.loads(handle.read(length))["extras"]
    inputs = metadata.get("sha256", {})
    if not inputs:
        raise ValueError("City GLB has no embedded input hashes")
    for name, fingerprint in inputs.items():
        current = root / name
        if not current.is_file() or sha(current) != fingerprint:
            raise ValueError(f"City embedded source changed: {name}")
    return {"verified_embedded_inputs": len(inputs), "modelId": metadata.get("modelId")}


def audit(edit, selection, root=ROOT, film=PRIMARY / "runs/film", brand=SKILL / "assets"):
    """Read-only validation. Any changed/missing source prevents rendering."""
    shots = timeline(edit)
    errors, sources, warnings = [], {}, []
    model = selection.get("model", {})
    model_hash = model.get("sha256")
    if not model_hash or not model.get("path") or not model.get("producer_commit"):
        errors.append("Missing frozen city model path, SHA-256 and producer commit")
    else:
        path = Path(model["path"])
        if not path.is_file() or sha(path) != model_hash:
            errors.append("Frozen city export is missing or its hash changed")
        else:
            try:
                model = {**model, **model_inputs(path, root)}
            except (ValueError, KeyError) as error:
                errors.append(str(error))
        compared = subprocess.run([
            "git", "diff", "--exit-code", model["producer_commit"], "HEAD", "--",
            "tools/model3d", "data/styles/seattle-compact_sponge.geojson",
            "data/shapes/seattle-compact_sponge.geojson", "data/rehousing/seattle-plan-compact_sponge.tif",
            "twin/future/rail.js", "twin/future/cascade", "twin/future/harbour",
            "twin/future/waterfront-2080/build.mjs", "twin/future/waterfront-2080/geometry.js",
            "twin/future/waterfront-2080/city.js", "twin/future/waterfront-2080/design.js",
        ], cwd=root, capture_output=True)
        if compared.returncode:
            errors.append("City producer differs from checkout geometry/plan sources (or revision is unavailable)")
    for shot in shots:
        key = shot["id"]
        selected = selection.get("shots", {}).get(key, {})
        if "brand" in shot:
            selected = {"path": str(brand / shot["brand"]), "in_frame": 0}
        elif "still" in shot:
            selected = {"path": str(film / shot["still"]), "in_frame": 0}
        elif not selected:
            errors.append(f"{key}: no selected handoff from {shot['owner']}")
            continue
        path = Path(selected["path"])
        if not path.is_file():
            errors.append(f"{key}: selected file does not exist: {path}")
            continue
        fingerprint = sha(path)
        if "brand" not in shot and "still" not in shot:
            if fingerprint != selected.get("sha256"):
                errors.append(f"{key}: selected MP4 hash is absent or changed")
            receipt = Path(selected.get("receipt", ""))
            receipt_data = None
            if not receipt.is_file() or sha(receipt) != selected.get("receipt_sha256"):
                errors.append(f"{key}: delivery receipt is absent or changed")
            else:
                receipt_data = json.loads(receipt.read_text())
                if fingerprint not in json.dumps(receipt_data):
                    errors.append(f"{key}: delivery receipt does not identify this MP4 hash")
                if key == "forecast":
                    for name, fingerprint_source in receipt_data.get("sources", {}).items():
                        recorded = root / name
                        if not recorded.is_file() or sha(recorded) != fingerprint_source:
                            errors.append(f"forecast: recorded data/source changed: {name}")
            if shot.get("city") and selected.get("city_model_sha256") != model_hash:
                errors.append(f"{key}: city-model hash differs from the frozen export")
            if shot.get("city") and model_hash:
                provenance = Path(selected.get("provenance", ""))
                if not provenance.is_file() or sha(provenance) != selected.get("provenance_sha256"):
                    errors.append(f"{key}: scene-to-model provenance is absent or changed")
                elif model_hash not in provenance.read_text():
                    errors.append(f"{key}: scene provenance does not identify the frozen model")
            if key == "end-card" and receipt_data is not None:
                if receipt_data.get("end_card", {}).get("sha256") != sha(root / "results/exposure.csv"):
                    errors.append("end-card: rendered receipt refers to an older exposure CSV")
            if not selected.get("evidence"):
                errors.append(f"{key}: missing scene evidence/illustration label")
            if selected.get("quality") != "final":
                warnings.append(f"{key}: scene owner has not marked this handoff final; review preview only")
        info = probe(path)
        stream = next(s for s in info["streams"] if s["codec_type"] == "video")
        offset = selected.get("in_frame", 0)
        if not isinstance(offset, int) or offset < 0:
            errors.append(f"{key}: in_frame must be a non-negative 60-fps frame index")
        elif "still" not in shot:
            available = float(stream.get("duration", info["format"].get("duration", 0))) * 60
            if available + 0.1 < offset + shot["frames"]:
                errors.append(f"{key}: source is too short for selected trim; no padding or speed change allowed")
        sources[key] = {**selected, "path": str(path.resolve()), "sha256": fingerprint, "probe": info}
    current_exposure = sha(root / "results/exposure.csv")
    if selection.get("exposure_sha256") != current_exposure:
        errors.append("Selection's exposure CSV hash is absent or stale; end card must use current rows")
    return {"ready": not errors, "errors": errors, "warnings": warnings,
            "timeline": shots, "sources": sources, "model": model,
            "exposure_sha256": current_exposure, "edit_sha256": None}


def render_edit(edit, report, output):
    if not report["ready"]:
        raise ValueError("Source preflight failed; no film assembled")
    output.parent.mkdir(parents=True, exist_ok=True)
    work = output.parent / ("feedback-build-" + time.strftime("%Y%m%d-%H%M%S"))
    work.mkdir(exist_ok=False)
    segments = []
    for index, shot in enumerate(report["timeline"]):
        source = report["sources"][shot["id"]]
        frozen = work / f"input-{index:02d}{Path(source['path']).suffix}"
        shutil.copy2(source["path"], frozen)
        if source.get("sha256") and sha(frozen) != source["sha256"]:
            raise ValueError(f"Source changed during copy: {shot['id']}")
        destination = work / f"{index:02d}-{shot['id']}.mp4"
        command = ["ffmpeg", "-v", "error", "-threads", "2", "-filter_threads", "2"]
        if "still" in shot:
            command += ["-loop", "1", "-framerate", "60"]
        command += ["-i", frozen]
        filters = ["fps=60", f"trim=start_frame={source.get('in_frame', 0)}:end_frame={source.get('in_frame', 0) + shot['frames']}",
                   "setpts=PTS-STARTPTS", "scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos",
                   "pad=1920:1080:(ow-iw)/2:(oh-ih)/2", "setsar=1", "format=yuv420p"]
        if shot.get("title"):
            filters += [drawtext(work, shot["id"] + "-title", shot["title"], 48, 76, 825)]
        note = source.get("evidence", shot.get("note"))
        if note:
            filters += ["drawbox=x=0:y=1028:w=iw:h=52:color=black@0.8:t=fill",
                        drawtext(work, shot["id"] + "-evidence", note, 20, 76, 1043)]
        command += ["-vf", ",".join(filters), "-frames:v", str(shot["frames"]), "-an", "-c:v", "libx264",
                    "-threads", "2", "-preset", "fast", "-crf", "19", "-movflags", "+faststart", destination]
        run(command)
        if int(probe(destination)["streams"][0]["nb_frames"]) != shot["frames"]:
            raise ValueError(f"Wrong prepared frame count: {shot['id']}")
        segments.append(destination)
    listing = work / "concat.txt"
    listing.write_text("".join(f"file '{p.name}'\n" for p in segments))
    candidate = work / "candidate.mp4"
    run(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "0", "-i", listing,
         "-c", "copy", "-an", "-movflags", "+faststart", candidate])
    info = verified_delivery(candidate, output)
    report.update(output=str(output), sha256=sha(output), probe=info, full_decode_errors=0)
    for index, shot in enumerate(report["timeline"]):
        middle = (shot["start_frame"] + shot["end_frame"]) / 120
        run(["ffmpeg", "-v", "error", "-threads", "2", "-ss", str(middle), "-i", output,
             "-frames:v", "1", "-vf", "scale=384:216", work / f"review-{index:02d}.png"])
    fresh_contact = work / "contact.jpg"
    run(["ffmpeg", "-v", "error", "-framerate", "1", "-i", work / "review-%02d.png",
         "-vf", f"tile=5x{(len(report['timeline']) + 4) // 5}:padding=6:margin=6", "-frames:v", "1",
         fresh_contact])
    contact_target = output.with_name(output.stem + "-contact.jpg")
    contact_temporary = output.with_name(f".{output.stem}-contact-{time.time_ns()}.jpg")
    shutil.copy2(fresh_contact, contact_temporary)
    contact_temporary.replace(contact_target)
    return work


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--edit", type=Path, default=ROOT / "film/feedback-edit.json")
    p.add_argument("--inputs", type=Path, default=PRIMARY / "runs/film/feedback-cut/selection.json")
    p.add_argument("--out", type=Path, default=PRIMARY / "runs/film/feedback-cut")
    p.add_argument("--render", action="store_true", help="Assemble selected media after a successful preflight")
    args = p.parse_args()
    edit = json.loads(args.edit.read_text())
    selection = json.loads(args.inputs.read_text()) if args.inputs.exists() else {}
    report = audit(edit, selection)
    report["edit_sha256"] = sha(args.edit)
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=args.out, delete=False) as handle:
        json.dump(report, handle, indent=2)
        temporary = Path(handle.name)
    temporary.replace(args.out / "preflight.json")
    with (args.out / "edl.csv").open("w") as handle:
        writer = csv.writer(handle)
        writer.writerow(["shot", "start_frame", "end_frame", "seconds", "owner", "purpose"])
        writer.writerows((s["id"], s["start_frame"], s["end_frame"], s["frames"] / 60,
                          s.get("owner", "organiser/retained benchmark"), s.get("purpose", "")) for s in report["timeline"])
    print(json.dumps({k: report[k] for k in ("ready", "errors", "warnings")}, indent=2))
    if args.render:
        render_edit(edit, report, args.out / (edit["name"] + ".mp4"))
        (args.out / "delivery-receipt.json").write_text(json.dumps(report, indent=2) + "\n")
    if not report["ready"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
