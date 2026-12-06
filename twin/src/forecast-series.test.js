import test from 'node:test';
import assert from 'node:assert/strict';
import {forecastPath,validateCurve,windowIndices} from './forecast-series.js';

test('forecast target time is horizon after origin, not the origin itself',()=>{
  const c={origin_utc:[0,10800000],target_utc:[21600000,32400000],actual:[1,2],models:{a:[1.1,2.1]}};
  assert.equal(validateCurve(c,6),c);
  assert.throws(()=>validateCurve({...c,target_utc:c.origin_utc},6),/misaligned/);
  assert.throws(()=>validateCurve({...c,models:{a:[1]}},6),/lengths/);
});
test('visible window retains actual row indices for predictions and observations',()=>{
  assert.deepEqual(windowIndices([0,3,6,9,12],3,9),[1,2,3]);
});
test('lines break at missing values or long data gaps instead of bridging them',()=>{
  assert.equal(forecastPath([0,3,30,33,36],[1,2,3,NaN,4],[0,1,2,3,4],x=>x,y=>y,6),'M0.00,1.00 L3.00,2.00 M30.00,3.00 M36.00,4.00');
});
