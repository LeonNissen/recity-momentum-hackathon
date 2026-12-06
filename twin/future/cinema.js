import * as T from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';

// Recorder-only look. Metres, source geometry and source population stay intact.
export function cinemaLook({ renderer, scene, camera, sun, sky }) {
  renderer.toneMapping = T.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.3;
  renderer.shadowMap.type = T.PCFSoftShadowMap;
  sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.bias = -.00008;
  sun.shadow.normalBias = .9;
  sun.color.set(0xffd8ac);
  sun.intensity = 3.05;
  sky.color.set(0xb8d6f0);
  sky.groundColor.set(0x8f918b);
  sky.intensity = 1.35;
  scene.environmentIntensity = .6;
  scene.fog.color.set(0xb8cbd1);
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const ao = new GTAOPass(scene, camera, 1920, 1080);
  ao.blendIntensity = .30;
  ao.updateGtaoMaterial({ radius: 13, thickness: 3, distanceFallOff: .65, scale: .8, samples: 24 });
  ao.updatePdMaterial({ radius: 5, depthPhi: 4, normalPhi: 4 });
  // Every worker uses identical spatial noise; no animated noise or history buffer.
  for (const texture of [ao.gtaoNoiseTexture, ao.pdNoiseTexture]) {
    let seed = 9173;
    for (let i = 0; i < texture.image.data.length; i++) {
      seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
      texture.image.data[i] = seed >>> 24;
    }
    texture.needsUpdate = true;
  }
  composer.addPass(ao);
  composer.addPass(new UnrealBloomPass(new T.Vector2(1920, 1080), .13, .42, 1.25));
  composer.addPass(new ShaderPass({
    uniforms: { tDiffuse: { value: null } },
    vertexShader: 'varying vec2 vUv; void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv;
      void main(){ vec4 c=texture2D(tDiffuse,vUv); float l=dot(c.rgb,vec3(.2126,.7152,.0722));
      c.rgb=mix(vec3(l),c.rgb,1.045);
      c.rgb*=mix(vec3(.94,1.01,1.055),vec3(1.045,1.012,.965),smoothstep(.08,.9,l));
      vec2 p=(vUv-.5)*vec2(1.,.78); c.rgb*=1.-.20*smoothstep(.20,.65,length(p));
      gl_FragColor=c; }`,
  }));
  composer.addPass(new OutputPass());
  const time = { value: 0 };
  const water = new WeakMap();
  function register(name, mesh) {
    if (name === 'Cascades' || name === 'Cascades_edge') mesh.material.fog = true;
    for (const map of [mesh.material.map, mesh.material.normalMap, mesh.material.roughnessMap]) {
      if (!map) continue;
      map.anisotropy = renderer.capabilities.getMaxAnisotropy();
      map.generateMipmaps = true;
      map.minFilter = T.LinearMipmapLinearFilter;
      map.magFilter = T.LinearFilter;
      map.needsUpdate = true;
    }
    if (!['Proposed_water', 'Proposed_lakes', 'Lakes_and_Sound', 'Sound_beyond_city'].includes(name)) return;
    const source = mesh.material;
    if (!water.has(source)) {
      const m = new T.MeshPhysicalMaterial({ color: 0x477f90, roughness: .27, metalness: .12,
        clearcoat: .5, clearcoatRoughness: .3, envMapIntensity: 1.4, vertexColors: false,
        side: source.side, polygonOffset: source.polygonOffset, polygonOffsetFactor: source.polygonOffsetFactor });
      m.onBeforeCompile = (s) => {
        s.uniforms.cinemaTime = time;
        s.vertexShader = 'varying vec3 cinemaWorld;\n' + s.vertexShader.replace('#include <worldpos_vertex>',
          '#include <worldpos_vertex>\n cinemaWorld=(modelMatrix*vec4(transformed,1.)).xyz;');
        s.fragmentShader = 'uniform float cinemaTime; varying vec3 cinemaWorld;\n' + s.fragmentShader
          .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
            vec2 p=cinemaWorld.xz; float t=cinemaTime;
            float fine=1.-smoothstep(1.,9.,length(fwidth(p)));
            float broad=1.-smoothstep(4.,18.,length(fwidth(p)));
            vec2 q=p+vec2(sin(p.y*.013)*17.,cos(p.x*.009)*23.);
            vec2 slope=vec2(sin(dot(q,vec2(.038,.061))+t*.34),cos(dot(q,vec2(-.052,.024))-t*.27))*.022*broad;
            slope+=vec2(sin(q.y*.43+t*.55),cos(q.x*.32-t*.43))*.012*fine;
            normal=normalize(normal+mat3(viewMatrix)*vec3(slope.x,0.,slope.y));`);
      };
      m.customProgramCacheKey = () => 'cinema-water-v1';
      water.set(source, m);
    }
    mesh.material = water.get(source);
    mesh.castShadow = false;
  }
  return {
    register,
    resize(w, h) { composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(w, h); },
    render() {
      time.value = (window.__recordNow ?? 0) / 1000;
      // A fixed world-distance atmosphere avoids pumping between route stops.
      scene.fog.density = .00016;
      composer.render(0);
    },
  };
}
