"""The response agent's replay as files of the data explorer, and its numbers in the call log (#i38).

`response_agent/export_twin.py <city>` writes `response_agent/results/<city>/twin/` (committed).
`build(...)` here is called by `build_twin_data.py` for every city: it copies those files to
`twin/public/data/<city>/replay/` and returns what `cities.json` says about them. A city without
an exported replay gets none; nothing here depends on which city that is.

The numbers of a replay are our own (a model of ours on toolkit data), so each is logged with
its source and step before the app may show it:

    uv run python tools/build_replay_data.py --log [--writer <name>]

The build fails when a replay number is not in the log or differs from it, so the app cannot
show a number of a newer replay under the receipt of an older one.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import calllog  # noqa: E402

SOURCE = "response_agent/results/{city}/twin"
FILES = ("replay.json", "flood_level.png", "roads.geojson")
OUTCOMES = ("in time", "late", "false alarm", "missed")


def numbers(replay: dict) -> dict[str, tuple[float, str | None]]:
    """The replay's numbers the app shows as results: key (without the city) to value and unit."""
    scenario, outcome = replay["scenario"], replay["outcome"]
    out = {
        "replay.hours": (scenario["hours"], "h"),
        "replay.worst_case_level_m": (scenario["worst_case_level_m"], "m"),
        "replay.observed_surge_peak_m": (scenario["observed_surge_peak_m"], "m"),
        "replay.surge_factor": (scenario["surge_factor"], None),
        "replay.shelters": (replay["plan"]["shelters"], None),
        "replay.residents_under_water_peak": (max(row["residents_under_water"] for row in replay["series"]), "residents"),
    }
    for kind in ("zone", "substation", "roads"):
        for name in OUTCOMES:
            out[f"replay.{kind}.{name.replace(' ', '_')}"] = (outcome[kind].get(name, 0), None)
    for name in OUTCOMES:
        out[f"replay.residents.{name.replace(' ', '_')}"] = (outcome["residents"].get(name, 0), "residents")
    return out


def build(root: Path, city: dict, city_dir: Path, logged: dict[str, dict]) -> dict | None:
    """Copy the replay files of one city; None when the city has no exported replay."""
    source = root / SOURCE.format(city=city["id"])
    if not (source / "replay.json").is_file():
        return None
    replay = json.loads((source / "replay.json").read_text())
    for key, (value, _) in numbers(replay).items():
        entry = logged.get(f"{city['id']}.{key}")
        if entry is None or not calllog.same_value(entry["value"], value):
            was = "is not in the call log" if entry is None else f"is {entry['value']} in the call log"
            raise SystemExit(
                f"{city['id']}: replay number {key} = {value} {was}. "
                "Run `uv run python tools/build_replay_data.py --log` and commit data/calls/."
            )
    out = city_dir / "replay"
    out.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        shutil.copyfile(source / name, out / name)
    return {
        "file": f"{city['id']}/replay/replay.json",
        "grid_file": f"{city['id']}/replay/flood_level.png",
        "roads_file": f"{city['id']}/replay/roads.geojson",
        "roads_bytes": (source / "roads.geojson").stat().st_size,
        "hours": replay["scenario"]["hours"],
        "storm_peak_utc": replay["scenario"]["storm_peak_utc"],
        "gauge": replay["sources"]["gauge, own data"]["station"],
        "bounds": replay["grid"]["bounds"],
    }


def log(root: Path, writer: str) -> int:
    """One own-data record per city with an exported replay."""
    done = 0
    for folder in sorted((root / "response_agent" / "results").glob("*/twin")):
        city_id = folder.parent.name
        replay = json.loads((folder / "replay.json").read_text())
        scenario, gauge = replay["scenario"], replay["sources"]["gauge, own data"]
        step = (
            f"response agent replay for the twin, {city_id}: the storm of {scenario['storm_peak_utc'][:10]} at the "
            f"{gauge['station']} gauge with its surge times {scenario['surge_factor']} (peak at the "
            f"{scenario['worst_case_level_m']} m worst-case level), {scenario['hours']} hours; orders by response_agent/rules.py "
            "on the LightGBM upper forecast, outcomes counted by response_agent/run.py; residents are the toolkit's "
            "population on our bathtub flood model (response_agent/impact.py)"
        )
        sources = [f"response_agent/results/{city_id}/timeline.json", f"response_agent/results/{city_id}/twin/replay.json"]
        entries = [(f"{city_id}.{key}", json.dumps(value), unit) for key, (value, unit) in numbers(replay).items()]
        record = calllog.make_own_record(root, step, sources, entries, writer)
        print(f"{city_id}: {len(entries)} numbers logged as {record['id']}")
        done += 1
    return done


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--log", action="store_true", help="log the numbers of every exported replay")
    parser.add_argument("--writer", default="")
    args = parser.parse_args()
    if not args.log:
        parser.error("nothing to do without --log; the files are built by build_twin_data.py")
    return 0 if log(calllog.repo_root(Path.cwd()), args.writer) else 1


if __name__ == "__main__":
    sys.exit(main())
