// Shared registry for model frames. Both viewers read the same exported manifests.
// The clock is the manifest's clock: Monte Carlo samples are never earthquake time.
export const FRAME_SCENARIOS = [
  { id: 'wildfire_spread', label: 'Wildfire spread · fuel, slope and east wind' },
  { id: 'earthquake_loss', label: 'Seattle Fault · probabilistic loss estimate' },
];
export const isFrameScenario = (id) => FRAME_SCENARIOS.some((entry) => entry.id === id);
export const frameName = (frame) => frame.label || (Number.isFinite(frame.minute) ? `${frame.minute} min` : 'Scenario frame');
export const frameValue = (value) => Number.isFinite(value) ? Math.round(value).toLocaleString('en-US') : 'not estimated';
export function frameSummary(frame, side = 'today') {
  return `${frameName(frame)} · residents affected ${frameValue(frame[`residents_affected_${side}`])}`
    + ` · buildings ${frameValue(frame[`buildings_affected_${side}`])}`;
}
