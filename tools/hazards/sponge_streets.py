"""Reproduce the four fixed cloudburst storage experiments (#i119). No plan or headline changes.

uv run --with landlab python tools/hazards/sponge_streets.py [--log]
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys

import hazcommon as common


def picture(folder, rows):
    """Small pitch figure; counts are modelled cells, not official hazard-zone exposure."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), layout="constrained")
    labels = ["Plan only", "Empty storage\n0 mm/h", "Empty storage\n5 mm/h", "Full storage\n0 mm/h"]
    counts = [row["residents_plan_over_30cm"] for row in rows]
    bars = axes[0].bar(labels, counts, color=["#65778c", "#087f8c", "#50a895", "#a57b52"])
    axes[0].bar_label(bars, padding=3)
    axes[0].set_ylim(0, 850)
    axes[0].set_ylabel("Residents in cells deeper than 30 cm at 2 h")
    axes[0].set_title("Same residents, same rain, same terrain")
    storage = rows[1]
    bars = axes[1].bar(["Installed", "Filled after storm"], [storage["installed_m3"], storage["final_storage_m3"]], color=["#65778c", "#087f8c"])
    axes[1].bar_label(bars, labels=[f"{storage['installed_m3']:,.0f}", f"{storage['final_storage_m3']:,.0f}"], padding=3)
    axes[1].set_ylim(0, 155000)
    axes[1].set_ylabel("Storage volume in the simulation box (m³)")
    axes[1].set_title("Main case: empty stores, zero infiltration")
    fig.suptitle("Seattle district cloudburst: 22.6 mm in 1 hour\nOur own model · no change to scored hazard zones", fontsize=13)
    fig.savefig(folder / "img/sponge_comparison.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--log", action="store_true")
    args = parser.parse_args()
    folder = common.out_dir(common.city_config("seattle"))
    baseline = json.loads((folder / "cloudburst.json").read_text())
    rain = baseline["rain"]
    experiments, rows = {}, []
    for mode in ("control", "storage", "infiltration", "full"):
        subprocess.run([sys.executable, str(common.ROOT / "tools/hazards/cloudburst.py"),
                        "--city", "seattle", "--rain-mm", str(rain["mm"]), "--rain-hours", str(rain["hours"]),
                        "--rain-source", rain["source"], "--sponge-mode", mode, *(["--log"] if args.log else [])], check=True)
        result = json.loads((folder / f"sponge_{mode}.json").read_text())
        experiments[mode] = result
        rows.append({"mode": mode, "residents_today_over_30cm": result["design"]["residents_in_cells_over_30cm_today"],
                     "residents_plan_over_30cm": result["design"]["residents_in_cells_over_30cm_plan"],
                     "installed_m3": result["retention"]["installed_in_box_m3"],
                     "initial_storage_m3": result["retention"]["initial_storage_m3"],
                     "final_storage_m3": result["retention"]["final_storage_m3"],
                     "additional_captured_m3": result["retention"]["additional_captured_m3"],
                     "infiltrated_m3": result["retention"]["infiltrated_m3"],
                     "balance_error": result["retention"]["balance_error"]})
    # Baseline replay is a required control. No measure is tuned against the outcomes.
    control = experiments["control"]["design"]
    for key in ("residents_in_cells_over_30cm_today", "residents_in_cells_over_30cm_plan"):
        if control[key] != baseline["design"][key]:
            raise ValueError(f"Control differs from saved baseline on {key}; investigate rather than tune")
        if experiments["full"]["design"][key] != control[key]:
            raise ValueError("Full stores with no infiltration must reproduce control")
    result = {"kind": "own model, not scored exposure", "rain": rain, "box": baseline["box"],
              "experiments": rows, "control_matches_saved_baseline": True,
              "plan_residents_reduction_storage": control["residents_in_cells_over_30cm_plan"] - experiments["storage"]["design"]["residents_in_cells_over_30cm_plan"],
              "shown_plan_sha256": experiments["storage"]["retention"]["shown_plan_sha256"]}
    (folder / "sponge_streets.json").write_text(json.dumps(result, indent=2) + "\n")
    with (folder / "sponge_streets.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    picture(folder, rows)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
