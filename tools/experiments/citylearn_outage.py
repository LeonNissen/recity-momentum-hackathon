"""CityLearn: one week of a small district, with and without a simulated power outage.

Runs the built-in dataset of the 2023 challenge (buildings with solar panels, batteries,
heat pumps and hot-water storage) under two controllers, once on a healthy grid and once
with a 24-hour grid outage (hours 48 to 71) fed into CityLearn's outage simulation. Prints the district KPIs and saves
one figure of the district's net electricity draw.

Usage: python citylearn_outage.py <out_dir>
"""

import json
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from citylearn.agents.baseline import BusinessAsUsualAgent
from citylearn.agents.rbc import BasicRBC
from citylearn.citylearn import CityLearnEnv
from citylearn.power_outage import PowerOutage

DATASET = "citylearn_challenge_2023_phase_2_local_evaluation"
STEPS = 24 * 7
OUTAGE = range(48, 72)


class FixedOutage(PowerOutage):
    """Grid down for the hours in OUTAGE, for every building at once."""

    def get_signals(self, time_steps: int, **kwargs) -> np.ndarray:
        signal = np.zeros(time_steps, dtype="float32")
        signal[[h for h in OUTAGE if h < time_steps]] = 1
        return signal


out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)


def run(agent_cls, outage: bool):
    t0 = time.time()
    env = CityLearnEnv(
        DATASET,
        central_agent=True,
        episode_time_steps=STEPS,
        simulate_power_outage=outage,
        random_seed=7,
    )
    if outage:
        for b in env.buildings:
            b.stochastic_power_outage = True
            b.stochastic_power_outage_model = FixedOutage()
    agent = agent_cls(env)
    obs, _ = env.reset(seed=7)
    while not env.terminated:
        obs, _, _, _, _ = env.step(agent.predict(obs))
    kpis = env.evaluate()
    district = kpis[kpis["level"] == "district"].set_index("cost_function")["value"].dropna().round(4).to_dict()
    net = np.array(env.net_electricity_consumption, dtype=float)
    outage_hours = [int(np.nansum(b.power_outage_signal[:STEPS])) for b in env.buildings]
    result = {
        "agent": agent_cls.__name__,
        "outage": outage,
        "buildings": len(env.buildings),
        "steps": int(len(net)),
        "seconds": round(time.time() - t0, 2),
        "outage_hours_per_building": outage_hours,
        "district_net_kwh": round(float(np.nansum(net)), 1),
        "district_peak_kw": round(float(np.nanmax(net)), 2),
        "kpis": district,
    }
    return result, net


results, series = [], {}
for agent_cls in (BusinessAsUsualAgent, BasicRBC):
    for outage in (False, True):
        r, net = run(agent_cls, outage)
        results.append(r)
        series[f"{r['agent']}, {'outage' if outage else 'grid on'}"] = net
        print(json.dumps(r))

(out / "citylearn_outage.json").write_text(json.dumps(results, indent=2))

fig, ax = plt.subplots(figsize=(10, 4))
for label, net in series.items():
    ax.plot(net, label=label, lw=1.2)
ax.set_xlabel("hour")
ax.set_ylabel("district net electricity from the grid, kWh per hour")
ax.set_title(f"CityLearn, {DATASET}, first {STEPS} hours")
ax.legend(fontsize=8)
fig.tight_layout()
fig.savefig(out / "citylearn_outage.png", dpi=130)
