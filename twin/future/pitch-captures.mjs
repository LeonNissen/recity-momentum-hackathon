import assert from 'node:assert/strict';

// Capture after each act has established its scene, rather than recording the
// first frame while a map texture may still be loading. Does not measure time.
export async function capturePitchActs(page, out) {
  const shots = [];
  for (const [act, time] of [[1, 20], [2, 60], [3, 134]]) {
    await page.evaluate((time) => window.twinFlythrough.scrub(time), time);
    await page.waitForFunction(() => !window.twinFlythrough.snapshot().pending
      && !/loading|unavailable/i.test(document.getElementById('flythrough-simulation-status').textContent));
    const state = await page.evaluate(() => window.twinFlythrough.snapshot());
    assert.equal(state.pitch.act, act);
    const file = `act-${act}-detail.png`;
    await page.screenshot({ path: `${out}/${file}` });
    shots.push({ act, time, file, modelId: state.pitch.modelId });
  }
  return shots;
}
