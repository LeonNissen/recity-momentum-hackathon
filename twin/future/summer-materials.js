import * as T from 'three';

// All distances are metres. Repeatable surfaces stay registered during flight.
export function random(seed) {
  let s = seed >>> 0;
  return () => (s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296;
}
export function seedAt(x, z) {
  let h = Math.imul(Math.round(x * 10), 73856093) ^ Math.imul(Math.round(z * 10), 19349663);
  h = Math.imul(h ^ (h >>> 16), 0x45d9f3b);
  return (h ^ (h >>> 16)) >>> 0;
}
function canvas(n, paint, repeat = true) {
  const c = document.createElement('canvas');
  c.width = c.height = n;
  paint(c.getContext('2d'), n);
  const t = new T.CanvasTexture(c);
  t.colorSpace = T.SRGBColorSpace;
  if (repeat) t.wrapS = t.wrapT = T.RepeatWrapping;
  t.anisotropy = 8;
  return t;
}
function grain(ctx, n, r, amount) {
  const im = ctx.getImageData(0, 0, n, n),
    a = im.data;
  for (let i = 0; i < a.length; i += 4) {
    const d = (r() + r() + r() - 1.5) * amount;
    for (let j = 0; j < 3; j++) a[i + j] += d;
  }
  ctx.putImageData(im, 0, 0);
}
function surface(kind) {
  return canvas(1024, (c, n) => {
    const r = random(781),
      fill = (x, y, w, h, col) => {
        c.fillStyle = col;
        c.fillRect(x, y, w, h);
      };
    const track = kind === 'rail',
      road = kind === 'street' || kind === 'arterial' || kind === 'junction';
    fill(0, 0, n, n, track ? '#756e63' : road ? '#515456' : kind === 'garden' ? '#919765' : '#e3e0d8');
    // Broad patches of sun bleaching and repairs under finer aggregate.
    for (let i = 0; i < 900; i++) {
      const x = r() * n,
        y = r() * n,
        d = 8 + r() * 130,
        g = c.createRadialGradient(x, y, 0, x, y, d);
      g.addColorStop(0, r() < 0.5 ? '#43382206' : '#fffbe906');
      g.addColorStop(1, '#ffffff00');
      fill(x - d, y - d, d * 2, d * 2, g);
    }
    if (kind === 'solar') {
      fill(0, 0, n, n, '#57636a');
      for (let x = 0; x < n; x += 128)
        for (let y = 0; y < n; y += 256) {
          fill(x + 3, y + 5, 122, 217, r() < 0.5 ? '#22394b' : '#294354');
          for (let j = 1; j < 6; j++) fill(x + j * 21, y + 5, 1, 217, '#50687b');
          for (let j = 1; j < 11; j++) fill(x + 3, y + 5 + j * 19.7, 122, 1, '#435f73');
          fill(x, y + 224, 128, 27, '#252e31');
          fill(x, y + 220, 128, 3, '#adb7b9');
        }
    } else if (track) {
      for (let i = 0; i < 50000; i++)
        fill(r() * n, r() * n, 2 + r() * 8, 3 + r() * 8, r() < 0.5 ? '#413a3266' : '#c5bbaa77');
      for (let y = 0; y < n; y += 128) {
        fill(132, y, 760, 54, '#362e27');
        fill(135, y, 755, 41, '#635144');
        for (const x of [298, 726]) fill(x - 31, y - 5, 62, 52, '#413e38');
      }
      for (const x of [298, 726]) {
        fill(x - 18, 0, 43, n, '#342e27');
        fill(x - 12, 0, 24, n, '#9b6948');
        fill(x - 5, 0, 13, n, '#d8d5c6');
      }
    } else if (road && kind !== 'junction') {
      for (const x of [210, 359, 665, 814]) fill(x, 0, 50, n, '#201f231c');
      for (const x of [0, 976]) {
        fill(x, 0, 48, n, '#99968b');
        fill(x + 4, 0, 40, n, '#b5afa2');
        for (let y = 0; y < n; y += 128) fill(x, y, 48, 2, '#686964');
      }
      for (const x of [48, 963]) fill(x, 0, 13, n, '#262b2e');
      if (kind === 'arterial') {
        for (const x of [499, 519]) fill(x, 0, 7, n, '#e7b74e');
        for (const x of [269, 749]) fill(x, 0, 7, 300, '#e1ddd0');
        for (const x of [75, 941]) fill(x, 0, 8, n, '#d7d4c5');
      } else for (const x of [110, 906]) fill(x, 0, 6, 110, '#c7c4b8');
      for (let i = 0; i < 18; i++) fill(r() * n, r() * n, 20 + r() * 95, 12 + r() * 65, '#2c30331f');
    } else if (kind === 'garden') {
      for (let i = 0; i < 8500; i++)
        fill(r() * n, r() * n, 3 + r() * 24, 3 + r() * 13, ['#42582729', '#a8a35140', '#62743f57', '#c2b17430'][i % 4]);
    } else if (!road) {
      const metal = kind === 'metal',
        spacing = metal ? 40.96 : 128;
      for (let x = 0; x < n - 0.01; x += spacing) {
        fill(x, 0, spacing, n, 'rgba(64,53,41,' + r() * 0.075 + ')');
        fill(x, 0, metal ? 7 : 4, n, metal ? '#818380' : '#8c8e87');
        fill(x + 3, 0, 2, n, '#f7f6ed');
        if (!metal) for (let y = (x % 256) * 2; y < n; y += 512) fill(x, y, spacing, 3, '#a19d96');
      }
      for (let i = 0; i < 135; i++) {
        const x = r() * n,
          y = r() * n;
        fill(x, y, 1 + r() * 3, 6 + r() * 75, '#6e665520');
        if (i % 11 === 0) fill(x, y, 14 + r() * 42, 19 + r() * 37, '#aaa69e88');
      }
    }
    grain(c, n, r, track ? 44 : road ? 17 : kind === 'garden' ? 37 : 12);
  });
}
export function finishes() {
  const cache = new Map();
  function material(kind) {
    if (!cache.has(kind)) {
      const map = surface(kind);
      const relief = map.clone();
      relief.colorSpace = T.NoColorSpace;
      relief.needsUpdate = true;
      const hard = kind === 'solar' || kind === 'metal';
      const material = new T.MeshStandardMaterial({
        name: 'Summer ' + kind,
        map,
        vertexColors: true,
        side: T.DoubleSide,
        flatShading: true,
        roughness: kind === 'solar' ? 0.32 : hard ? 0.48 : 0.86,
        metalness: kind === 'solar' ? 0.22 : hard ? 0.17 : 0,
        bumpMap: relief,
        bumpScale: kind === 'rail' ? 0.12 : kind === 'garden' ? 0.07 : 0.034,
      });
      if (kind === 'roof') {
        const metal = surface('metal');
        material.onBeforeCompile = (s) => {
          s.uniforms.metalRoof = { value: metal };
          s.vertexShader =
            'attribute float standingSeam; varying float metalSheet;\n' +
            s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nmetalSheet=standingSeam;');
          s.fragmentShader =
            'uniform sampler2D metalRoof; varying float metalSheet;\n' +
            s.fragmentShader
              .replace(
                '#include <map_fragment>',
                'diffuseColor *= mix(texture2D(map,vMapUv),texture2D(metalRoof,vMapUv),metalSheet);',
              )
              .replace(
                '#include <roughnessmap_fragment>',
                '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.46,metalSheet);',
              );
        };
        material.customProgramCacheKey = () => 'summer-roof-1';
      }
      cache.set(kind, material);
    }
    return cache.get(kind);
  }
  const contact = canvas(
    64,
    (c, n) => {
      const im = c.createImageData(n, n);
      for (let y = 0; y < n; y++)
        for (let x = 0; x < n; x++) {
          const d = Math.hypot(Math.max(0, Math.abs(x - 31.5) - 15), Math.max(0, Math.abs(y - 31.5) - 15)) / 16;
          im.data[(y * n + x) * 4 + 3] = Math.round(112 * Math.max(0, 1 - d) ** 2);
        }
      c.putImageData(im, 0, 0);
    },
    false,
  );
  return { material, contact, owns: (m) => [...cache.values()].includes(m) };
}

// Retain geographically registered vegetation and broad land colour. Compress
// blown pavement highlights and suppress ghost cars/shadows in the orthoimage.
export function groundFinish(m) {
  m.roughness = 0.96;
  m.onBeforeCompile = (s) => {
    s.vertexShader =
      'varying vec2 site;\n' +
      s.vertexShader.replace(
        '#include <begin_vertex>',
        '#include <begin_vertex>\nsite=(modelMatrix*vec4(position,1.)).xz;',
      );
    s.fragmentShader =
      `varying vec2 site;
   float hashGround(vec2 p){vec3 a=fract(p.xyx*.1031);a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
   float groundNoise(vec2 p){vec2 i=floor(p),t=fract(p);t=t*t*(3.-2.*t);
     return mix(mix(hashGround(i),hashGround(i+vec2(1,0)),t.x),mix(hashGround(i+vec2(0,1)),hashGround(i+1.),t.x),t.y);}
   ` +
      s.fragmentShader.replace(
        '#include <color_fragment>',
        `#include <color_fragment>
     vec3 photo=diffuseColor.rgb;
     float lum=dot(photo,vec3(.24,.64,.12));
     float green=smoothstep(.065,.23,(photo.g-max(photo.r*.96,photo.b*1.09))/(lum+.06));
     float wear=groundNoise(site*.17)*.025+groundNoise(site*1.6)*.016;
     float grit=(groundNoise(site*18.)-.5)*max(0.,1.-length(fwidth(site))*5.)*.045;
     vec2 slab=site/5.;
     vec2 edge=abs(fract(slab+.5)-.5)/max(fwidth(slab),vec2(.0001));
     float joint=1.-smoothstep(0.,.7,min(edge.x,edge.y));
     float pavingTone=.103+.075*smoothstep(.04,.91,lum)+.021*hashGround(floor(slab));
     vec3 paving=vec3(1.,.973,.915)*(pavingTone-joint*.032*max(0.,1.-length(fwidth(slab))*6.));
     vec3 grass=mix(vec3(.034,.066,.024),vec3(.20,.26,.095),smoothstep(.01,.55,lum));
     diffuseColor.rgb=max(vec3(.012),mix(paving,grass,green)+wear+grit-.021);
   `,
      );
  };
  m.customProgramCacheKey = () => 'summer-ground-1';
}

// The supplied facade ORM distinguishes glass from masonry. Shade the
// recessed head and jambs in the same UV space as the existing window bays.
export function windowFinish(material) {
  if (!material.roughnessMap || !material.map) return;
  material.onBeforeCompile = (s) => {
    s.fragmentShader = s.fragmentShader.replace(
      '#include <roughnessmap_fragment>',
      `#include <roughnessmap_fragment>
     vec2 bay=fract(vMapUv*vec2(6.,4.));
     float glass=1.-smoothstep(.27,.55,roughnessFactor);
     float reveal=smoothstep(.14,.24,bay.x)*smoothstep(.16,.31,bay.y);
     float closeUp=1.-smoothstep(.025,.14,length(fwidth(vMapUv)));
     diffuseColor.rgb=mix(diffuseColor.rgb, diffuseColor.rgb*(.63+.53*reveal)+vec3(.011,.023,.036)*reveal,glass*closeUp);
     roughnessFactor=mix(roughnessFactor,.19,glass*.65);
   `,
    );
  };
  material.customProgramCacheKey = () => 'summer-windows-1';
}
