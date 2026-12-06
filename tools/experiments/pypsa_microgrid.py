"""PyPSA one-bus microgrid: what solar and storage keep a district lit when the grid is cut.

One bus with a district load, solar, a battery, the public grid and load shedding. Solved for
two weeks at hourly steps, three times: grid always there, grid cut for 24 hours, grid cut for
72 hours. The optimiser sizes solar and battery; shed load is priced very high, so it only
appears where sizing cannot avoid it. Solar is capped at what the roofs are assumed to hold.

Every input below is an ASSUMPTION for trying the tool, not a sourced number. Nothing printed
here may be shown as a fact about a city ([EVID-1]).

Usage: python pypsa_microgrid.py <out_dir>
"""

import json
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pypsa

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

HOURS = 24 * 14
PEAK_LOAD_MW = 10.0  # assumption: a district of roughly 10,000 homes on a hot afternoon
PVOUT_KWH_PER_KWP_DAY = 3.8  # assumption: in the range of the toolkit's solar_pvout layer
SOLAR_MAX_MW = 25.0  # assumption: what fits on the district's roofs
SOLAR_EUR_PER_MW_YEAR = 45_000  # assumption, annualised
BATTERY_EUR_PER_MW_YEAR = 30_000  # assumption, annualised, power part
BATTERY_EUR_PER_MWH_YEAR = 15_000  # assumption, annualised, energy part
GRID_EUR_PER_MWH = 90  # assumption
SHED_EUR_PER_MWH = 10_000  # value of lost load, assumption
YEAR_SHARE = HOURS / 8760

idx = pd.date_range("2026-07-01", periods=HOURS, freq="h")
hour = idx.hour.to_numpy()
# Load: a base plus a cooling hump in the afternoon and evening.
load = PEAK_LOAD_MW * (0.45 + 0.55 * np.clip(np.sin((hour - 9) / 14 * np.pi), 0, None) ** 1.5)
# Solar: a clear-sky half sine, scaled so one day yields PVOUT kWh per kWp.
shape = np.clip(np.sin((hour - 6) / 12 * np.pi), 0, None)
solar_pu = shape * PVOUT_KWH_PER_KWP_DAY / shape[:24].sum()


def solve(outage_hours: int) -> dict:
    t0 = time.time()
    n = pypsa.Network()
    n.set_snapshots(idx)
    n.add("Bus", "district")
    n.add("Load", "demand", bus="district", p_set=load)
    n.add(
        "Generator", "solar", bus="district", p_nom_extendable=True, p_nom_max=SOLAR_MAX_MW, p_max_pu=solar_pu,
        capital_cost=SOLAR_EUR_PER_MW_YEAR * YEAR_SHARE,
    )
    grid_pu = np.ones(HOURS)
    start = 24 * 5 + 12  # the cut begins at noon on day 6
    grid_pu[start : start + outage_hours] = 0
    n.add("Generator", "grid", bus="district", p_nom=2 * PEAK_LOAD_MW, p_max_pu=grid_pu, marginal_cost=GRID_EUR_PER_MWH)
    n.add("Generator", "shed", bus="district", p_nom=2 * PEAK_LOAD_MW, marginal_cost=SHED_EUR_PER_MWH)
    n.add("Bus", "battery", carrier="battery")
    n.add("Store", "cells", bus="battery", e_nom_extendable=True, e_cyclic=True,
          capital_cost=BATTERY_EUR_PER_MWH_YEAR * YEAR_SHARE)
    n.add("Link", "charge", bus0="district", bus1="battery", p_nom_extendable=True, efficiency=0.95,
          capital_cost=BATTERY_EUR_PER_MW_YEAR * YEAR_SHARE)
    n.add("Link", "discharge", bus0="battery", bus1="district", p_nom_extendable=True, efficiency=0.95)
    status = n.optimize(solver_name="highs", log_to_console=False)
    p = n.generators_t.p
    cut = slice(start, start + outage_hours)
    cut_load = float(load[cut].sum())
    return {
        "load_in_cut_mwh": round(cut_load, 1),
        "served_in_cut_share": round(1 - float(p["shed"].to_numpy()[cut].sum()) / cut_load, 3) if cut_load else None,
        "outage_hours": outage_hours,
        "status": list(status),
        "solve_seconds": round(time.time() - t0, 2),
        "solar_mw": round(float(n.generators.p_nom_opt["solar"]), 2),
        "battery_mwh": round(float(n.stores.e_nom_opt["cells"]), 2),
        "battery_mw": round(float(n.links.p_nom_opt["charge"]), 2),
        "grid_mwh": round(float(p["grid"].sum()), 1),
        "solar_mwh": round(float(p["solar"].sum()), 1),
        "shed_mwh": round(float(p["shed"].sum()), 2),
        "load_mwh": round(float(load.sum()), 1),
        "objective_eur": round(float(n.objective), 0),
        "_series": {
            "grid": p["grid"].to_numpy(), "solar": p["solar"].to_numpy(), "shed": p["shed"].to_numpy(),
            "soc": n.stores_t.e["cells"].to_numpy(),
        },
    }


results = [solve(h) for h in (0, 24, 72)]

fig, axes = plt.subplots(len(results), 1, figsize=(11, 8), sharex=True)
for ax, r in zip(axes, results):
    s = r.pop("_series")
    ax.fill_between(range(HOURS), 0, s["solar"], color="#f2b01e", alpha=0.8, label="solar")
    ax.plot(s["grid"], color="#444", lw=1, label="grid")
    ax.plot(load, color="#c0392b", lw=1, ls="--", label="load")
    ax.plot(s["soc"], color="#2e86c1", lw=1, label="battery energy, MWh")
    ax.fill_between(range(HOURS), 0, s["shed"], color="black", label="shed")
    ax.set_title(
        f"grid cut {r['outage_hours']} h: solar {r['solar_mw']} MW, battery {r['battery_mwh']} MWh, shed {r['shed_mwh']} MWh, served in the cut {r['served_in_cut_share']}",
        fontsize=10,
    )
    ax.set_ylabel("MW")
axes[0].legend(ncol=5, fontsize=8)
axes[-1].set_xlabel("hour")
fig.tight_layout()
fig.savefig(out / "pypsa_microgrid.png", dpi=130)

(out / "pypsa_microgrid.json").write_text(json.dumps(results, indent=2))
for r in results:
    print(json.dumps(r))
