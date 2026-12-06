"""Cross-check of the battery size in tools/energy.py against PyPSA (#i18).

tools/energy.py sizes the battery with a small linear program in scipy, so that `make check`
needs no power-system package. This script builds the same case in PyPSA (one bus, the cooling
load of the design day repeated through the grid cut, the rooftop solar outside the flood zones,
a store and two links with the same losses) and prints both sizes. The battery starts empty and
has one hour of grid before the cut to fill up, which is the PyPSA way of saying "starts full".

Usage: uv run --with pypsa --with highspy python tools/experiments/energy_pypsa_check.py <city> [<city> ...]
"""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pypsa

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import citybench  # noqa: E402
import energy  # noqa: E402


def pypsa_battery_mwh(load: np.ndarray, solar: np.ndarray, round_trip: float) -> float:
    hours = len(load) + 1  # hour 0: the grid is still there
    eff = math.sqrt(round_trip)
    n = pypsa.Network()
    n.set_snapshots(pd.date_range("2050-07-21", periods=hours, freq="h"))
    n.add("Bus", "city")
    n.add("Bus", "battery")
    n.add("Load", "cooling", bus="city", p_set=np.concatenate([[0.0], load]))
    n.add("Generator", "roofs", bus="city", p_nom=1.0, p_max_pu=np.concatenate([[0.0], solar]))
    grid = np.zeros(hours)
    grid[0] = 1.0
    n.add("Generator", "grid", bus="city", p_nom=1e6, p_max_pu=grid)
    n.add("Store", "cells", bus="battery", e_nom_extendable=True, e_cyclic=False, e_initial=0.0, capital_cost=1.0)
    n.add("Link", "charge", bus0="city", bus1="battery", p_nom=1e6, efficiency=eff, marginal_cost=1e-6)
    n.add("Link", "discharge", bus0="battery", bus1="city", p_nom=1e6, efficiency=eff, marginal_cost=1e-6)
    status = n.optimize(solver_name="highs", log_to_console=False)
    if status[0] != "ok":
        raise RuntimeError(f"PyPSA did not solve: {status}")
    return float(n.stores.e_nom_opt["cells"])


def main() -> int:
    root = citybench.repo_root()
    constants = energy.load_constants()
    round_trip = energy.value(constants, "battery_round_trip")
    print("| City | Cut | Starts at hour | scipy (tools/energy.py) | PyPSA | Difference |")
    print("|---|---|---|---|---|---|")
    worst = 0.0
    for key in sys.argv[1:]:
        for cut_hours in (24, 72):
            result = energy.run_city(key, root, constants, cut_hours)
            start = result["storage"]["cut_starts_at_hour"]
            index = (start + np.arange(cut_hours)) % 24
            theirs = pypsa_battery_mwh(result["_day_load_mw"][index], result["_day_solar_mw"][index], round_trip)
            ours = result["storage"]["energy_mwh"]
            worst = max(worst, abs(ours - theirs) / theirs)
            print(f"| {result['name']} | {cut_hours} h | {start} | {ours:,.1f} MWh | {theirs:,.1f} MWh | {100 * (ours - theirs) / theirs:+.3f}% |")
    print(f"\nlargest difference: {100 * worst:.3f}%")
    return 0 if worst < 0.001 else 1


if __name__ == "__main__":
    raise SystemExit(main())
