"""Join rendered shots of the Seattle model into one film: cross-fades, a title per shot, no sound.

Needs ffmpeg with drawtext and xfade; no Blender. Every number in a title is read from the model's `meta.json`,
which `prep.py` writes from the toolkit exports and the plan file.

    uv run python tools/model3d/film.py --run runs/model3d/seattle/modal/film-v1
    uv run python tools/model3d/film.py --run runs/model3d/seattle/modal/story-v1 --cut story
"""

import argparse
import csv
import json
import subprocess
from pathlib import Path

FONT = "/System/Library/Fonts/Helvetica.ttc"
FADE = 0.8  # seconds of cross-fade between two clips
GRADE = "vignette=angle=0.4,noise=alls=4:allf=t"  # what a lens and a sensor add; applied under the titles
MORPH = (2.2, 1.6)  # before/after on one camera: start and length of the blend, seconds


def clips(meta: dict) -> list[dict]:
    """The film: a file per clip, relative to the run folder, with its title and the line under it."""
    b, r = meta["buildings"], meta.get("redesign") or {}
    return [
        {"file": "film_today.mp4", "title": "Seattle today",
         "sub": f"{b['footprints']:,} buildings from the toolkit, {b['share_measured']:.0%} with a measured height"},
        {"file": "film_flood.mp4", "title": "The river flood expected once in 100 years",
         "sub": "Water depth from the toolkit, Duwamish valley"},
        {"file": "film_plan.mp4", "before": "before/film_plan.mp4", "title": "The proposed city",
         "sub": f"{r.get('cells_new_homes', 0):,} cells of new homes for {r.get('residents_in_new_homes', 0):,} residents, "
                f"{r.get('cells_park', 0) + r.get('cells_wetland', 0):,} cells of park and wetland"},
    ]


def exposure(path: Path, design: str = "compact_sponge") -> dict:
    """Residents per hazard zone, today and in the plan, from results/exposure.csv: {hazard: (today, after)}."""
    if not path.exists():
        return {}
    with path.open() as handle:
        return {row["hazard"]: (float(row["residents_today"]), float(row["residents_after"]))
                for row in csv.DictReader(handle)
                if row["city"] == "seattle" and row["design"] == design and row["residents_today"] and row["residents_after"]}


def story_clips(meta: dict, exposed: dict) -> list[dict]:
    """Felix's storyline (docs/film-storyline.md): a sunny morning, the storm, the water rising, the city holds."""
    r = meta.get("redesign") or {}
    flood, slide = exposed.get("flood_river"), exposed.get("landslide")
    wave = {"file": "story_wave.mp4", "title": "The river floods the valley",
            "sub": "Arrival: our own model, timing assumed. Final depth: the toolkit's 1-in-100-year flood"
                   + (f". Residents in it: {flood[0]:,.0f} today, {flood[1]:,.0f} in the plan" if flood else "")}
    return [
        {"file": "story_morning.mp4", "title": "A morning in the proposed city",
         "sub": f"{r.get('residents_in_new_homes', 0):,} residents in new homes, "
                f"{r.get('cells_park', 0) + r.get('cells_wetland', 0):,} cells of park and wetland"},
        {"file": "story_turn.mp4", "before": "story_turn-morning.mp4", "title": "A storm comes in", "sub": "Duwamish valley"},
        wave,  # build() keeps the clips that exist: render story_wave or story_rise, not both
        {"file": "story_rise.mp4", "title": "The river rises to the flood expected once in 100 years",
         "sub": "Final depth from the toolkit; the speed of the rise is ours"
                + (f". Residents in the flood zone: {flood[0]:,.0f} today, {flood[1]:,.0f} in the plan" if flood else "")},
        {"file": "story_slopes.mp4", "before": "before/story_slopes.mp4", "gamma": 1.5, "title": "The city holds",  # today's houses fade to forest
         "sub": "Slopes that can slide are forest now"
                + (f". Residents in the landslide zone: {slide[0]:,.0f} today, {slide[1]:,.0f} in the plan" if slide else "")},
    ]


def duration(path: Path) -> float:
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)])
    return float(out)


def escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace(",", "\\,")


def text(label: str, size: int, y: str, start: float, end: float) -> str:
    alpha = f"if(lt(t,{start}),0,if(lt(t,{start + 0.6}),(t-{start})/0.6,if(lt(t,{end - 0.6}),1,if(lt(t,{end}),({end}-t)/0.6,0))))"
    return (f"drawtext=fontfile={FONT}:expansion=none:text='{escape(label)}':fontcolor=white:fontsize={size}:x=96:y={y}:"
            f"shadowcolor=black@0.6:shadowx=2:shadowy=2:alpha='{alpha}'")


def build(run: Path, spec: list[dict], out: Path, note: str) -> list[str]:
    spec = [c for c in spec if (run / c["file"]).exists()]
    if not spec:
        raise SystemExit(f"no film clips in {run}")
    inputs, parts, labels, at = [], [], [], 0.0
    for i, clip in enumerate(spec):
        length = duration(run / clip["file"])
        inputs += ["-i", str(run / clip["file"])]
        src = f"[{len(inputs) // 2 - 1}:v]"
        if clip.get("before") and (run / clip["before"]).exists():  # the same camera move, today first, then the proposal
            inputs += ["-i", str(run / clip["before"])]
            w = f"clip((T-{MORPH[0]})/{MORPH[1]},0,1)"
            parts.append(f"[{len(inputs) // 2 - 1}:v]{src}blend=all_expr='A*(1-{w})+B*{w}'[m{i}]")
            src = f"[m{i}]"
            title_at = MORPH[0] + MORPH[1] * 0.5
        else:
            title_at = 0.6
        parts.append(f"{src}{text(clip['title'], 54, 'h-190', title_at, length - 0.4)},"
                     f"{text(clip['sub'], 28, 'h-118', title_at + 0.3, length - 0.4)},"
                     f"{text(note, 18, 'h-50', 0.0, length + 9)},format=yuv420p,settb=AVTB[c{i}]")
        grade = f"eq=gamma={clip['gamma']}," if clip.get("gamma") else ""  # a clip rendered too dark to read
        parts[-1] = parts[-1].replace(src, f"{src}{grade}{GRADE},", 1)
        labels.append((f"[c{i}]", length))
    last, at = labels[0][0], labels[0][1]
    for i, (label, length) in enumerate(labels[1:], 1):
        parts.append(f"{last}{label}xfade=transition=fade:duration={FADE}:offset={at - FADE:.3f}[x{i}]")
        last, at = f"[x{i}]", at + length - FADE
    return ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(parts), "-map", last,
            "-c:v", "libx264", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", type=Path, required=True, help="folder with film_today.mp4, film_flood.mp4, film_plan.mp4 and before/film_plan.mp4")
    ap.add_argument("--meta", type=Path, default=Path("runs/model3d/seattle/input/meta.json"))
    ap.add_argument("--cut", choices=["film", "story"], default="film")
    ap.add_argument("--exposure", type=Path, default=Path("results/exposure.csv"))
    ap.add_argument("--out", type=Path)
    ap.add_argument("--note", default="Model built from toolkit data. Facades, trees and light are invented; new blocks and parks are a proposal")
    args = ap.parse_args()
    out = args.out or args.run / f"{args.cut}.mp4"
    meta = json.loads(args.meta.read_text())
    spec = story_clips(meta, exposure(args.exposure)) if args.cut == "story" else clips(meta)
    subprocess.check_call(build(args.run, spec, out, args.note))
    print(json.dumps({"file": str(out), "seconds": round(duration(out), 2), "bytes": out.stat().st_size}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
