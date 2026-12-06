import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Group, Vector3 } from 'three';
import { streamCity } from '../future/browser-stream.js';

async function fixture(t, search) {
  let now = 0;
  const previous = {};
  for (const [key, value] of Object.entries({window:{}, location:{search}})) {
    previous[key] = Object.getOwnPropertyDescriptor(globalThis,key);
    Object.defineProperty(globalThis,key,{configurable:true,value});
  }
  t.after(()=>{
    for(const key of ['window','location']) {
      if(previous[key]) Object.defineProperty(globalThis,key,previous[key]);
      else delete globalThis[key];
    }
  });
  t.mock.method(performance,'now',()=>now);
  const manifest={planId:'p',modelId:'m',tiles:Array.from({length:15},(_,i)=>({
    min:[i*10000,0,0],max:[i*10000+10,10,10],coarse:{path:`c${i}`},detail:{path:`d${i}`},
  }))};
  const fetched=[];
  const camera={position:new Vector3()};
  const groups=Object.fromEntries(['shared','plan','today'].map(k=>[k,new Group()]));
  const stream=await streamCity({manifest,camera,groups,controls:{target:new Vector3()},
    url:n=>n, loader:{async loadAsync(path){fetched.push(path);return{parser:{json:{extras:{planId:'p',modelId:'m'}}}}}},
    adopt:()=>()=>{},render:()=>{},settled:()=>{},
  });
  stream.start();
  await new Promise(resolve=>setTimeout(resolve,70));
  return{stream,camera,fetched,setNow:n=>{now=n}};
}

test('recorder retains all detail beyond distance and resident limits while moving',async t=>{
  const f=await fixture(t,'?recordDetail=all');
  assert.equal(window.seattleStream.coarseLoaded,15);
  assert.equal(window.seattleStream.detailResident,15);
  assert.equal(window.seattleStream.detailLoaded,15);
  assert.equal(window.seattleStream.nearComplete,true);
  f.camera.position.set(300000,1000,0);f.stream.update();
  assert.equal(window.seattleStream.detailResident,15);
  assert.equal(f.stream.floorLayers('plan').length,32);
});

test('normal viewer still waits for idle and only refines the nearby tile',async t=>{
  const f=await fixture(t,'');
  assert.equal(window.seattleStream.coarseLoaded,15);
  assert.equal(window.seattleStream.detailLoaded,0);
  f.setNow(1000);f.stream.update();
  await new Promise(resolve=>setTimeout(resolve,70));
  assert.equal(window.seattleStream.detailResident,1);
  assert.deepEqual(f.fetched.filter(n=>n.startsWith('d')),['d0']);
});
