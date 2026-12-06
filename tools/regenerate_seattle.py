"""Regenerate every shown-plan consumer in dependency order (#i134), with resumable logs.

No toolkit calls, uploads, external agents, model-source edits or servers.
make revised-plan; then make check. --from/--through resume a failed step explicitly.
"""
import argparse
import json
from pathlib import Path
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]


def commands():
    def py(script, *args, packages=()):
        return ["uv", "run", *[v for p in packages for v in ("--with", p)], "python", f"tools/{script}.py", *args]

    city = ["--city", "seattle"]
    write = [*city, "--write", "--log"]
    style = ["--style", "compact_sponge"]
    rain = json.loads((ROOT / "data/hazards/seattle/cloudburst.json").read_text())["rain"]
    steps = [
        ("designer", py("designer", *write, "--maps")),
        ("scorecard", py("scorecard", *write, *style)),
        ("landcarbon", py("landcarbon", *write)),
        ("planting", py("landcarbon_commitments", *write, *style)),
        ("lifecycle-carbon", py("lifecycle_carbon", "--write", "--log")),
        ("buildings", py("buildings_after", *write, *style)),
        ("heritage", py("heritage", *write)),
        ("rationale", py("rationale", *write)),
        ("energy", py("energy", *write)),
        ("stress", py("stress", *write)),
        ("siting", py("siting", *write, *style)),
        ("compound", py("compound", *write)),
        ("escape", py("escape", *write, packages=("networkx",))),
        ("scenario-plan", py("hazards/shown_plan", *city, *style)),
        ("river", py("hazards/river_flood", *city, "--log")),
        ("coast", py("hazards/coast_flood", *city, "--log")),
        ("ground", py("hazards/ground", *city, "--log")),
        ("grid", py("hazards/grid_outage", *city, "--log", packages=("networkx",))),
        ("microgrid", py("hazards/microgrid", *city, "--log", packages=("networkx", "pypsa", "highspy"))),
        ("grid-design", py("hazards/grid_design", *city, "--log", packages=("networkx", "pypsa", "highspy"))),
        ("evacuation", py("hazards/evacuation", *city, "--log", packages=("eclipse-sumo", "sumolib"))),
        ("cloudburst", py("hazards/cloudburst", *city, "--rain-mm", str(rain["mm"]), "--rain-hours", str(rain["hours"]),
                          "--rain-source", rain["source"], "--log", packages=("landlab==2.12.0", "numpy==2.5.5"))),
        ("wave", py("hazards/flood_wave", *city, "--log")),
        ("results-initial", py("results", *city, *style, "--write")),
        ("shapes", py("shapes", *city, *style, "--write", "--check", "--log")),
        ("capacity", py("smart_capacity", "--write", "--log")),
        ("results-cohorts", py("results", *city, *style, "--write")),
        ("compare", py("hazards/compare", *city, "--log")),
        ("results", py("results", *city, *style, "--write")),
        ("phasing", py("phasing")),
        ("caption-inputs", py("presentation_inputs")),
        ("sponge", py("hazards/sponge_streets", "--log", packages=("landlab==2.12.0", "numpy==2.5.5"))),
        ("physical-flood", py("hazards/physical_flood", *city, "--q", "12000", "--write-docs", "--log")),
        ("wildfire", py("hazards/wildfire_spread", *city, "--log")),
        ("earthquake", py("hazards/earthquake_loss", *city, "--log")),
        ("landslide-runout", py("hazards/landslide_runout", *city, "--log")),
        ("relocation-proof", py("relocation_proof", "--write", "--log")),
        ("functional-exposure", py("functional_exposure", "--write", "--log")),
        ("building-uses", py("building_uses")),
        ("scenario-report", py("hazards/scenario_report")),
        ("agent-quake-data", ["uv", "run", "--project", "response_agent", "python", "response_agent/quake.py", "seattle", "--write", "--log"]),
        ("agent-slope-data", ["uv", "run", "--project", "response_agent", "python", "response_agent/landslide.py", "seattle", "--write", "--log"]),
        ("agent-drill-data", ["uv", "run", "--project", "response_agent", "python", "response_agent/drill.py", "seattle", "--date", "2026-12-05", "--write", "--log"]),
        ("compare-final", py("hazards/compare", *city, "--log")),
        ("results-final", py("results", *city, *style, "--write")),
        ("revision", py("plan_revision")),
        ("research", py("refresh_plan_docs")),
        ("superseded-receipts", py("calllog", "prune")),
        ("historical", py("freeze_variant_receipts")),
        ("receipts", py("calllog", "prune")),
    ]
    return steps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", dest="start")
    parser.add_argument("--through")
    args = parser.parse_args()
    steps = commands()
    names = [n for n, _ in steps]
    start = names.index(args.start) if args.start else 0
    end = names.index(args.through) + 1 if args.through else len(steps)
    logs = ROOT / "runs/revision-regeneration"
    logs.mkdir(parents=True, exist_ok=True)
    for name, command in steps[start:end]:
        began = time.monotonic()
        print(f"START {name}", flush=True)
        with (logs / f"{name}.log").open("w") as stream:
            process = subprocess.run(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
        print(f"END {name}: exit {process.returncode}, {time.monotonic()-began:.1f}s", flush=True)
        if process.returncode:
            print((logs / f"{name}.log").read_text()[-7000:], flush=True)
            raise SystemExit(process.returncode)


if __name__ == "__main__":
    main()
