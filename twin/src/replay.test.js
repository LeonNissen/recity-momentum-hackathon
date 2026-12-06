import assert from 'node:assert/strict';
import { test } from 'node:test';
import { CODES, assetState, chartScale, clockAt, levelAt, outcomeText, paint, stateAt, triggerText, zoneOfCode } from './replay.js';

// A made-up replay of 5 hours: the water rises to 2 m and falls again. Two zones, one substation, one road group.
const shelter = (name, over) => ({ name, lon: 1, lat: 1, capacity: 500, residents_assigned_all_zones: over ? 900 : 100, over_capacity: over });
const replay = {
  scenario: { worst_case_level_m: 2.0, hours: 5 },
  sources: { assumptions: { zone_band_m: 0.5, slack_h: 2 } },
  series: [0.2, 0.8, 1.4, 2.0, 0.6].map((level, hour) => ({
    hour, time_utc: `2019-02-11 ${String(10 + hour).padStart(2, '0')}:00:00+00:00`, level_m: level,
    forecast_m: [level + 0.1], upper_m: [level + 0.3], residents_under_water: hour * 10,
  })),
  assets: [
    { name: 'zone 1', kind: 'zone', floods_at_m: 0.3, facts: { floods_up_to_m: 1.0, residents: 100, shelters: [shelter('shelter 1', false)] } },
    { name: 'zone 2', kind: 'zone', floods_at_m: 1.1, facts: { floods_up_to_m: 1.5, residents: 40, shelters: [shelter('shelter 1', false), shelter('shelter 2', true)] } },
    { name: 'substation 0 (unnamed)', kind: 'substation', floods_at_m: 1.8, facts: { lon: 1, lat: 1, residents_on_it: 7 } },
    { name: 'roads at 2.4 m', kind: 'roads', floods_at_m: 2.4, facts: { km: 1.5, segments: 3 } },
  ],
  actions: [
    { hour: 1, kind: 'zone', target: 'zone 2', floods_at_m: 1.1, needs_lead_h: 1.5, trigger: 'forecast', forecast_water_in_h: 1, upper_forecast_m: 1.7, water_arrived_hour: 2, lead_achieved_h: 1, outcome: 'late' },
    { hour: 2, kind: 'substation', target: 'substation 0 (unnamed)', floods_at_m: 1.8, needs_lead_h: 2, trigger: 'observed', forecast_water_in_h: 0, upper_forecast_m: 1.85, water_arrived_hour: 3, lead_achieved_h: 1, outcome: 'late' },
    { hour: 2, kind: 'roads', target: 'roads at 2.4 m', floods_at_m: 2.4, needs_lead_h: 1, trigger: 'forecast', forecast_water_in_h: 1, upper_forecast_m: 2.45, water_arrived_hour: null, lead_achieved_h: null, outcome: 'false alarm' },
    { hour: 4, kind: 'all_clear', target: 'city', action: 'all clear' },
  ],
};
for (const action of replay.actions) action.facts = replay.assets.find((asset) => asset.name === action.target)?.facts;

test('levelAt joins the hourly levels by straight lines and stops at the ends', () => {
  assert.equal(levelAt(replay, 0), 0.2);
  assert.ok(Math.abs(levelAt(replay, 1.5) - 1.1) < 1e-9);
  assert.equal(levelAt(replay, 99), 0.6);
  assert.equal(levelAt(replay, -3), 0.2);
});

test('clockAt counts from the first hour of the series, in UTC', () => {
  assert.equal(clockAt(replay, 0), '2019-02-11 10:00');
  assert.equal(clockAt(replay, 2.5), '2019-02-11 12:30');
});

test('zoneOfCode gives each flood level its band: the first zone from the shore, later ones half a metre deep', () => {
  const { zones, index } = zoneOfCode(replay);
  assert.equal(zones.length, 2);
  assert.equal(index[0], 0); // 0.0 m: the shore belongs to zone 1
  assert.equal(index[10], 0); // 1.0 m: the upper edge is inside
  assert.equal(index[11], 1);
  assert.equal(index[15], 1);
  assert.equal(index[16], -1); // above every zone
  assert.equal(index[CODES.water], -1);
});

test('stateAt counts an order from its own hour on and keeps hindsight back until it can be known', () => {
  const before = stateAt(replay, 0.9);
  assert.equal(before.orders.length, 0);
  const one = stateAt(replay, 1);
  assert.equal(one.counts.zones, 1);
  assert.equal(one.counts.residentsOrdered, 40);
  assert.equal(one.counts.sheltersOpen, 2);
  assert.equal(one.counts.sheltersOver, 1);
  assert.equal(one.known(replay.actions[0]), false); // the water arrives at hour 2
  const two = stateAt(replay, 2.5);
  assert.equal(two.known(replay.actions[0]), true);
  assert.equal(two.counts.substations, 1);
  assert.equal(two.counts.residentsOnSubstationsOff, 7);
  assert.equal(two.counts.roadKmClosed, 1.5);
  assert.equal(two.counts.residentsUnderWater, 20); // the value of the hour that has begun, not a made-up one between
  assert.equal(two.known(replay.actions[2]), false); // a false alarm is only known at the end
  const end = stateAt(replay, 4);
  assert.equal(end.known(replay.actions[2]), true);
  assert.equal(end.cleared, true);
});

test('assetState: water wins over an order, an order turns to cleared after the all clear', () => {
  const zone2 = replay.assets[1];
  assert.equal(assetState(zone2, stateAt(replay, 0)), 'standby');
  assert.equal(assetState(zone2, stateAt(replay, 1)), 'ordered');
  assert.equal(assetState(zone2, stateAt(replay, 3)), 'water');
  assert.equal(assetState(zone2, stateAt(replay, 4)), 'cleared');
  assert.equal(assetState(replay.assets[0], stateAt(replay, 1)), 'water'); // zone 1 was never ordered and is reached
});

test('paint draws water up to the level, the zone tint above it, and nothing on open water or dry ground', () => {
  const codes = new Uint8Array([3, 12, 14, 30, CODES.water, CODES.dry, CODES.noData]);
  const { index } = zoneOfCode(replay);
  const pixels = paint(codes, index, ['standby', 'ordered'], 1.25);
  const alpha = (i) => pixels[i * 4 + 3];
  assert.ok(alpha(0) > alpha(1), 'deeper water is denser'); // 0.3 m cell under 1.25 m against 1.2 m cell
  assert.deepEqual([...pixels.slice(0, 3)], [38, 132, 255]);
  assert.deepEqual([...pixels.slice(8, 12)], [255, 168, 38, 150]); // 1.4 m: zone 2, ordered, still dry
  assert.equal(alpha(3), 0); // 3.0 m: above every zone
  assert.equal(alpha(4), 0);
  assert.equal(alpha(5), 0);
  assert.equal(alpha(6), 0);
});

test('triggerText and outcomeText carry the numbers of the rule', () => {
  assert.equal(triggerText(replay.actions[0], 2), 'upper forecast reaches 1.70 m in 1 h; the asset floods at 1.10 m; the action needs 1.5 h plus 2 h slack');
  assert.equal(triggerText(replay.actions[1], 2), 'observed level 1.85 m is already at 1.80 m');
  assert.equal(outcomeText(replay.actions[0]), 'late: water arrived 1 h after the order, 1.5 h were needed');
  assert.equal(outcomeText(replay.actions[2]), 'false alarm: the water did not reach it');
});

test('chartScale keeps every level and upper forecast inside the box', () => {
  const scale = chartScale(replay, 600, 100);
  assert.equal(scale.x(0), 0);
  assert.equal(scale.x(4), 600);
  for (const row of replay.series) {
    assert.ok(scale.y(row.level_m) > 0 && scale.y(row.level_m) < 100);
    assert.ok(scale.y(row.upper_m[0]) > 0);
  }
  assert.ok(scale.y(2.0) < scale.y(0.2));
});
