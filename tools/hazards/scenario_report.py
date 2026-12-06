"""Refresh only the Seattle #i138 measured-results section from the two scenario manifests.

Run after wildfire_spread.py and earthquake_loss.py: uv run python tools/hazards/scenario_report.py
Other research sections are preserved, including sections added by other hazard models.
"""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[2]
fire = json.loads((root / 'data/hazards/seattle/wildfire_spread.json').read_text())
quake = json.loads((root / 'data/hazards/seattle/earthquake_loss.json').read_text())
config = json.loads((root / 'tools/hazards/cities.json').read_text())['seattle']
current_plan_hash = hashlib.sha256((root / config['plan']).read_bytes()).hexdigest()
if fire['inputs']['plan_sha256'] != current_plan_hash or quake['data']['plan_sha256'] != current_plan_hash:
    raise ValueError('Rerun both scenarios against the current plan before refreshing the research tables')
f = fire['frames'][-1]
q = quake['frames'][1]
def number(value):
    return f'{value:,.0f}'


def interval(value):
    return f"{number(value['mean'])} ({number(value['p05'])}–{number(value['p95'])})"


start, end = '<!-- i138-results-start -->', '<!-- i138-results-end -->'
lines = [start,
'## 11. Vegetation fire under a dry east wind (#i138)',
'',
'`wildfire_spread.py`, our own stochastic cellular automaton, not scored exposure. '
'[Governing equations, sources and assumptions](../../tools/hazards/README.md#wildfire-and-seattle-fault-loss-models-i138). '
f"Nominal 100 m analytical grid; native inputs keep their source resolution; {len(fire['frames'])} frames at an unvalidated transferred 20-minute clock. "
f"{len(fire['ignitions'])} separated highest woody-WUI-share ignitions, east-origin wind {fire['wind']['speed_m_s']:g} m/s assumed uniform; no spotting or structural ignition",
'',
f"Runtime plan: `{fire['inputs']['plan']}`, SHA256 `{fire['inputs']['plan_sha256']}`. "
f"Residents on the grid: {number(fire['check']['today_population_total'])} today / {number(fire['check']['plan_population_total'])} plan. "
'No residents are hard-coded. This section is generated from the committed manifests after the final current-main rerun',
'',
'| Model time (uncalibrated) | Vegetation burned, today / planting km² | Reached residents, today / plan | Building equivalents, today / retained plan |',
'|---|---:|---:|---:|']
for minute in sorted({0, min(240, f['minute']), min(720, f['minute']), f['minute']}):
    v = next(x for x in fire['frames'] if x['minute'] == minute)
    lines.append(f"| {minute // 60} h | {v['burned_km2']:.4f} / {v['burned_km2_plan']:.4f} | {number(v['residents_affected_today'])} / {number(v['residents_affected_plan'])} | {number(v['buildings_affected_today'])} / {number(v['buildings_affected_plan'])} |")
lines += ['',
f"**The model does not show lower resident exposure in this plan:** {number(f['residents_affected_today'])} today versus {number(f['residents_affected_plan'])} plan. "
'It reaches cells beyond the fixed WUI scored zone; zero scored WUI residents would not establish zero risk in this own model. '
'A reached cell means vegetation in that cell burns; its residents/building centroids are exposure proxies, not proof that every building ignites',
'',
f"The proposed planting covers {fire['comparisons']['firebreak_planted_footprint_km2']:.4f} km² of freed footprint across "
f"{fire['comparisons']['firebreak_cells']} designated cells. Its assumed 80% local effectiveness is area-weighted; existing forest is preserved. "
f"In this seeded realization it changes burned vegetation from {f['plan_without_firebreak']['burned_km2']:.4f} to {f['burned_km2_plan']:.4f} km². "
'This single-sample equality is not evidence of zero true benefit. '
f"Removing only the one-cell wildfire receiving margin, retaining flood margins and all other current rules, gives {number(f['plan_without_fire_margin']['residents_affected'])} reached residents "
f"versus {number(f['residents_affected_plan'])} with that margin. Planting is held fixed for this siting comparison; no adopted plan file is overwritten",
'',
f"**Perimeter validation: INCONCLUSIVE.** {100*fire['check']['burned_area_share_in_toolkit_wui']:.2f}% of modelled burned vegetation overlaps the toolkit WUI zone, "
f"against {100*fire['check']['flammable_area_share_in_toolkit_wui']:.2f}% of available vegetation ({fire['check']['wui_enrichment']:.3f}×, weak enrichment). "
'WUI categories are not ordered severity classes or an observed fire scar. The manifest lists area by every toolkit category. '
'No-wind burns a larger area than this directional dry-east scenario; this is not a maximum-area worst-case optimisation. '
'Checks establish valid states, no nonfuel ignition, nondecreasing reached area and treated reach as a subset under paired random edges; '
f"the toolkit zone-population reconciliation differs by {fire['check']['zone_sum_error_residents']:.6f} residents. No energy/fuel-mass conservation or calibrated timing is claimed",
'',
'Outputs: `wildfire_spread.json`, `wildfire_spread.npz` (state, treated state, elevation, canopy, fuel fraction, treatment/ignition masks, minutes and corners), '
f"{2 * len(fire['frames'])} PNG overlays under `wildfire_spread/`. Orange is active burning, dark red consumed model vegetation. "
'`burned_km2` weights vegetation fraction; `reached_cell_footprint_km2` is the larger whole-cell envelope used for resident/centroid exposure',
'',
'## 12. Seattle Fault conditional loss distribution (#i138)',
'',
'`earthquake_loss.py` is a **loss estimate, not seismic-wave propagation**. '
'[DNR publishes a Seattle Fault M7.2 event](https://dnr.wa.gov/sites/default/files/2025-03/ger_seismic_scenario_seattle.pdf); '
'the magnitude supplies scenario context and the liquefaction correction. **Demand is the toolkit 475-year rock PGA, not that event’s ShakeMap.** '
'[FEMA Hazus 5.1](https://www.fema.gov/sites/default/files/documents/fema_hazus-earthquake-model-technical-manual-5-1.pdf) '
'equivalent-PGA fragilities plus class-conditioned settlement damage are applied with assumed types/code/foundation and reference-spectrum transfer, detailed in the manifest and methods README',
'',
f"Same runtime plan SHA256 `{quake['data']['plan_sha256']}`. "
f"{quake['monte_carlo']['trials']} paired Monte Carlo draws per intensity case, all residents conserved. "
'The table is the central 1× PGA case: conditional mean (5th–95th percentile). These intervals describe sampling variability under the assumed inventory, '
'not uncertainty about true construction, ground conditions, event demand, fatalities or injuries',
'',
'| Damage state | Residents today | Residents plan | Buildings today | Retained-stock equivalents in plan |',
'|---|---:|---:|---:|---:|']
for state in ('none', 'slight', 'moderate', 'extensive', 'complete'):
    d = quake['distributions']
    lines.append(f"| {state} | {interval(d['today']['residents'][state])} | {interval(d['plan']['residents'][state])} | {interval(d['today']['buildings'][state])} | {interval(d['plan']['buildings'][state])} |")
lines += ['',
'**Building scope:** the plan column excludes unplaced new/rebuilt structures; it is not a total future-building loss estimate. '
'Residents in newly populated cells remain included using the same assumed vulnerability mix and resident-only virtual proxies where no mapped stock exists. '
f"The run has {quake['inventory']['valid_buildings']:,} mapped buildings, {quake['inventory']['outside_buildings']} outside-grid buildings omitted, "
f"{quake['inventory']['missing_height_buildings']:,} missing heights and {quake['inventory']['virtual_cells']:,} virtual resident-proxy cells. "
'No retrofit advantage is assigned to the plan',
'',
'| Assumed PGA proxy multiplier (not time) | Expected residents ≥moderate today / plan | Expected buildings ≥moderate today / retained plan |',
'|---|---:|---:|']
for v in quake['frames']:
    lines.append(f"| {v['pga_scale']:g}× | {number(v['residents_affected_today'])} / {number(v['residents_affected_plan'])} | {number(v['buildings_affected_today'])} / {number(v['buildings_affected_plan'])} |")
lines += ['',
'| Candidate site class | Total sites | Central conditional usable mean (5th–95th percentile) |',
'|---|---:|---:|']
for kind, values in quake['facilities']['counts'].items():
    lines.append(f"| {kind} | {values['total']} | {values['mean_usable_proxy']:.2f} ({values['p05']:.0f}–{values['p95']:.0f}) |")
lines += ['',
'Every named candidate site has a conditional `p_usable` and an explicit proxy/rule in `infrastructure`. '
'The same candidate shelters/stops and substations are screened on both city populations. Usable means none/slight assumed damage only: '
'no access route, network service, power availability, shelter capacity or inspection clearance is established. '
'Changing the frame selects another PGA sensitivity; the explorer’s named site list explicitly stays on the central 1× case',
'',
f"Checks: probability sums differ from one by at most {quake['check']['probability_sum_max_error']:.3g}; "
f"liquefaction zone-population reconciliation differs by {quake['check']['toolkit_zone_absolute_error']:.6f} residents. "
'Every Monte Carlo building total is exact; resident totals agree to floating-point precision. '
'Monte Carlo means are checked against analytical expectations, with errors in standard errors recorded in the manifest. '
'Intensity, settlement and assumed code sensitivities are included. **No observed-event damage validation is available**',
'',
'Outputs: `earthquake_loss.json`, `earthquake_loss.npz` (probabilities by intensity/side/cell/state and every trial’s city totals), '
'six PNG probability overlays. Both models register in the explorer and the 2080 camera editor; '
'the bundled **Wildfire and Seattle Fault · own scenario models** route is 76 seconds and holds high quake sensitivity on its last frame. '
'Required toolkit worst-case maps remain available separately. All runs are local CPU; Modal spend $0',
'', end, '']
section = '\n'.join(lines)
path = root / 'docs/research/seattle-simulations.md'
text = path.read_text()
if start in text:
    before, rest = text.split(start, 1)
    _, after = rest.split(end, 1)
    text = before.rstrip() + '\n\n' + after.lstrip('\n')
text = text.rstrip() + '\n\n' + section
path.write_text(text)
print('Updated #i138 measured section from both manifests')
