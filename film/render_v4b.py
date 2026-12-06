"""Assemble the explicitly authorised B rough cut; preserve A/v3 and scene sources.

Uses the tested per-clip normalisation/atomic 60-second encoder. This B edit
deliberately permits recorded preview/older-plan stand-ins; it makes no claim
of a homogeneous current-model final. No Blender/export/cloud job is started.
"""

import argparse
import csv
import json
import shutil
import subprocess
import time
from pathlib import Path

from assemble_feedback import render_edit, timeline
from render import PRIMARY, ROOT, SKILL, drawtext, probe, run, sha


def corrected_prompt(work, source, text):
    """Mask the inherited scout caption; redraw the exact requested typed line."""
    filters = ["drawbox=x=0:y=810:w=iw:h=270:color=0x071410:t=fill"]
    for count in range(1, len(text) + 1):
        start = (count - 1) * 0.045
        finish = count * 0.045 if count < len(text) else 4
        filters.append(drawtext(work, f"typed-{count:02d}", text[:count], 54, 96, 900)
                       + f":enable='gte(t,{start})*lt(t,{finish})'")
    output = work / "corrected-prompt.mp4"
    run(["ffmpeg", "-v", "error", "-threads", "2", "-filter_threads", "2", "-i", source,
         "-vf", ",".join(filters), "-frames:v", "240", "-an", "-c:v", "libx264", "-threads", "2",
         "-preset", "fast", "-crf", "19", output])
    return output


def proof_card(work):
    with (ROOT / "results/exposure.csv").open() as handle:
        row = next(r for r in csv.DictReader(handle) if
                   (r["city"], r["design"], r["hazard"]) == ("seattle", "compact_sponge", "flood_river"))
    fewer = float(row["residents_today"]) - float(row["residents_after"])
    filters = [drawtext(work, "proof-number", f"{fewer:,.0f} fewer residents", 88, 135, 380, "0xACC893"),
               drawtext(work, "proof-scope", "in the mapped 500-year river-flood zone", 45, 135, 500),
               drawtext(work, "proof-limit", "Our plan on toolkit zones / not lives saved", 25, 135, 960)]
    out = work / "proof-card.png"
    run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=0x071410:s=1920x1080:r=60",
         "-vf", ",".join(filters), "-frames:v", "1", "-threads", "2", out])
    return out, row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edit", type=Path, default=ROOT / "film/edit-v4b.json")
    parser.add_argument("--out", type=Path, default=Path.home() / "Downloads/seattle-film-v4b-rough.mp4")
    args = parser.parse_args()
    edit = json.loads(args.edit.read_text())
    shots = timeline(edit)
    content = [s for s in shots if "brand" not in s]
    assert all(120 <= s["frames"] <= 240 for s in content), "B content shots must be 2–4 seconds"
    delivered = sorted({s["beat"] for s in shots if s.get("beat")})
    assert len(delivered) >= 5
    film = PRIMARY / "runs/film"
    previous = {str(p): sha(p) for name in ["seattle-60s-v1.mp4", "seattle-60s-v2-rough.mp4",
                "seattle-60s-v3-rough.mp4", "seattle-60s-v4-trailer.mp4"] if (p := film / name).exists()}
    outdir = film / "v4b"
    outdir.mkdir(exist_ok=True)
    receipt_path = outdir / "delivery-receipt.json"
    previous_b = json.loads(receipt_path.read_text()) if receipt_path.exists() else None
    if args.out.exists():
        assert previous_b and sha(args.out) == previous_b.get("sha256"), "Refuse to overwrite an unrecognised Downloads file"
    inputs = outdir / ("inputs-" + time.strftime("%Y%m%d-%H%M%S"))
    inputs.mkdir(exist_ok=False)
    card, card_row = proof_card(inputs)
    sources, preparations = {}, {}
    for shot in shots:
        path = SKILL / "assets" / shot["brand"] if "brand" in shot else card if "card" in shot else film / shot["source"]
        if shot.get("typed_prompt"):
            original = {"path": str(path), "sha256": sha(path)}
            path = corrected_prompt(inputs, path, shot["typed_prompt"])
            preparations[shot["id"]] = {"original": original, "operation": "mask inherited caption, exact lower-case typed overlay",
                                        "text": shot["typed_prompt"], "prepared_sha256": sha(path)}
        info = probe(path)
        offset = shot.get("in_frame", 0)
        if "still" not in shot:
            assert float(info["format"]["duration"]) * 60 + 0.1 >= offset + shot["frames"], shot["id"]
        sources[shot["id"]] = {"path": str(path), "sha256": sha(path), "in_frame": offset,
                               "probe": info, "evidence": shot.get("evidence")}
    report = {"ready": True, "kind": "authorised mixed-source B rough cut", "timeline": shots,
              "sources": sources, "source_preparation": preparations, "delivered_beats": delivered,
              "stand_ins": {s["id"]: s["stand_in"] for s in shots if s.get("stand_in")},
              "preview_qualities": {s["id"]: s["quality"] for s in shots if s.get("quality")},
              "card_row": card_row, "exposure_sha256": sha(ROOT / "results/exposure.csv"),
              "edit_sha256": sha(args.edit), "prior_deliveries": previous,
              "source_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()}
    local = outdir / args.out.name
    render_edit(edit, report, local)
    assert all(sha(Path(p)) == fingerprint for p, fingerprint in previous.items()), "Earlier version changed"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.out.with_name("." + args.out.stem + f"-{time.time_ns()}.mp4")
    shutil.copy2(local, temporary)
    assert sha(temporary) == report["sha256"]
    if args.out.exists():
        archive = outdir / ("prior-b-" + time.strftime("%Y%m%d-%H%M%S") + ".mp4")
        shutil.copy2(args.out, archive)
    temporary.replace(args.out)
    contact = args.out.with_name(args.out.stem + "-contact.jpg")
    shutil.copy2(local.with_name(local.stem + "-contact.jpg"), contact)
    with args.out.with_name(args.out.stem + "-edl.csv").open("w") as handle:
        writer = csv.writer(handle)
        writer.writerow(["shot", "start_seconds", "seconds", "source", "in_frame", "stand_in"])
        writer.writerows((s["id"], s["start_frame"] / 60, s["frames"] / 60,
                          sources[s["id"]]["path"], s.get("in_frame", 0), s.get("stand_in", "")) for s in shots)
    report.update(downloads=str(args.out), contact=str(contact), contact_sha256=sha(contact), prior_deliveries_preserved=True)
    receipt_path.write_text(json.dumps(report, indent=2) + "\n")
    args.out.with_name(args.out.stem + "-receipt.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"video": str(args.out), "contact": str(contact), "delivered_beats": delivered,
                      "stand_ins": report["stand_ins"], "sha256": report["sha256"]}, indent=2))


if __name__ == "__main__":
    main()
