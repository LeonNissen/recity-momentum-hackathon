import * as T from 'three';
import { workshop } from './geometry.js';
import { downtown } from './waterfront.js';
import { port } from './port.js';
import { north } from './north.js';

export function buildHarbour() {
  const kit = workshop();
  downtown(kit);
  port(kit);
  north(kit);
  return kit.finish();
}

// Water keeps the source depth colours, terrain cuts, lighting and sky map.
// Derivative filtering fades the short waves before they alias on wide shots.
// Mipmapped, world-anchored noise breaks up highlights without screen-space
// shimmer, a reflection pass, or an animation loop while the camera is still.
let noise;
function rippleMap() {
  if (noise) return noise;
  const bytes = new Uint8Array(128 * 128 * 4);
  let seed = 41;
  for (let i = 0; i < bytes.length; i++)
    bytes[i] = (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) >>> 24;
  noise = new T.DataTexture(bytes, 128, 128);
  noise.wrapS = noise.wrapT = T.RepeatWrapping;
  noise.magFilter = T.LinearFilter;
  noise.minFilter = T.LinearMipmapLinearFilter;
  noise.generateMipmaps = true;
  noise.needsUpdate = true;
  return noise;
}
function sound(material, basin = false) {
  const m = material.clone();
  m.onBeforeCompile = (s) => {
    s.uniforms.bayNoise = { value: rippleMap() };
    s.vertexShader =
      'varying vec3 bayPosition;\n' +
      s.vertexShader.replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\nvec4 bayLocal=vec4(position,1.);\n#ifdef USE_INSTANCING\nbayLocal=instanceMatrix*bayLocal;\n#endif\nbayPosition=(modelMatrix*bayLocal).xyz;',
      );
    s.fragmentShader =
      'uniform sampler2D bayNoise; varying vec3 bayPosition;\n' +
      s.fragmentShader
        .replace(
          '#include <color_fragment>',
          `
 #include <color_fragment>
 vec2 p=bayPosition.xz;
 float inlet=1.-smoothstep(3300.,5400.,length((p-vec2(-1800.,1100.))*vec2(1.,.81)));
 float river=(1.-smoothstep(650.,1200.,abs(p.x+350.)))*smoothstep(3200.,4200.,p.y)*(1.-smoothstep(6000.,6800.,p.y));
 float bay=max(inlet,river)*(1.-smoothstep(450.,1250.,p.x))*(1.-smoothstep(2600.,3100.,-p.y))*(1.-smoothstep(.2,1.,abs(bayPosition.y)));
 if(${basin ? 'true' : 'false'})bay=1.;
 vec3 bayPatch=texture2D(bayNoise,p/42000.).rgb-.5;
 float swell=bayPatch.r+bayPatch.g;
 vec2 drift=texture2D(bayNoise,p/3800.).rg-.5;
 float fine=1.-smoothstep(.6,4.,length(fwidth(p)));
 float wave=texture2D(bayNoise,p*vec2(.002,.012)+drift*.02).r*2.-1.;
 float chop=texture2D(bayNoise,p*vec2(.0006,.0026)+drift*.024).g*2.-1.;
 vec3 sea=diffuseColor.rgb*vec3(.52,.63,.83)+vec3(.009,.017,.04);
 diffuseColor.rgb=mix(diffuseColor.rgb,sea*(1.+.12*swell+.085*chop+.14*wave*fine),bay);
 `,
        )
        .replace(
          '#include <roughnessmap_fragment>',
          '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.43+.05*chop,bay);',
        )
        .replace(
          '#include <normal_fragment_maps>',
          `#include <normal_fragment_maps>
 normal=normalize(normal+mat3(viewMatrix)*vec3(.022*chop,0.,.075*wave*fine+.025*chop)*bay);`,
        );
  };
  m.customProgramCacheKey = () => (basin ? 'marina-water' : 'sound-water');
  return m;
}

// Older exports combine the Needle and a solid wheel, and interpret the
// wheel's surveyed enclosure as a tower. Suppress just that visual proxy.
// Use projected positions because meshopt can put scale on the child node.
export function cleanLegacy(name, mesh) {
  const landmark = name === 'Seattle_landmarks';
  if (
    !landmark &&
    !/^(Rebuilt_|Solar|Seattle_roofs|Shingle_roofs|Office_facades|Mechanical_penthouses|Low-rise_facades|Utility_walls)/.test(
      name,
    )
  )
    return;
  const g = mesh.geometry;
  if (!g.index) return;
  mesh.updateWorldMatrix(true, false);
  if (!g.boundingBox) g.computeBoundingBox();
  const bounds = g.boundingBox.clone().applyMatrix4(mesh.matrixWorld);
  if (bounds.min.x > 0 || bounds.max.x < -85 || bounds.min.z > 200 || bounds.max.z < 110) return;
  const p = g.attributes.position,
    inside = new Uint8Array(p.count),
    v = new T.Vector3();
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld);
    const x = v.x + 37.075,
      y = 155.602 - v.z;
    inside[i] = landmark
      ? Math.abs(x) < 50 && Math.abs(y) < 50
      : Math.abs(0.907 * x + 0.421 * y) < 10.6 && Math.abs(-0.421 * x + 0.907 * y) < 11.3;
  }
  const a = g.index.array;
  let n = 0;
  for (let i = 0; i < a.length; i += 3) {
    if (inside[a[i]] && inside[a[i + 1]] && inside[a[i + 2]]) continue;
    a[n++] = a[i];
    a[n++] = a[i + 1];
    a[n++] = a[i + 2];
  }
  if (n !== a.length) g.setIndex(new T.BufferAttribute(a.slice(0, n), 1));
}
export function installHarbour(groups, legacy) {
  const h = buildHarbour();
  for (const m of h.groups.today.children) if (m.name === 'basin') m.material = sound(m.material, true);
  for (const [phase, g] of Object.entries(h.groups)) groups[phase].add(g);
  return {
    update(camera, externalImagery) {
      // The host keeps proposal buildings visible over external imagery.
      // Hide the proposal-only landings there along with their shared piers.
      h.groups.plan.visible = !externalImagery;
      if (!externalImagery) h.update(camera);
    },
    register(name, mesh) {
      if (name === 'Proposed_water' || name === 'Proposed_lakes') mesh.material = sound(mesh.material, true);
      if (name === 'Lakes_and_Sound' || name === 'Sound_beyond_city') mesh.material = sound(mesh.material);
      if (legacy) cleanLegacy(name, mesh);
    },
  };
}
