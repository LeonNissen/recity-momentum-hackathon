import * as T from 'three';
import { TilesRenderer } from '3d-tiles-renderer/three';
import { GoogleCloudAuthPlugin } from '3d-tiles-renderer/core/plugins';
import { GLTFExtensionsPlugin } from '3d-tiles-renderer/three/plugins';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import wrapper from 'three/examples/jsm/libs/draco/gltf/draco_wasm_wrapper.js?url';
import wasm from 'three/examples/jsm/libs/draco/gltf/draco_decoder.wasm?url';
import mapsLogo from './google-maps-attribution.svg?url';
import { corners } from './cells.js';

// This mask comes only from the project's solver. It exposes the proposed terrain,
// buildings and waterways wherever an existing city cell is being redesigned.
function proposalMask(cells) {
  const changed = cells.filter((c) => c.kind === 'new homes' || (c.measure && !c.after && !c.built && !c.held));
  const box = new T.Box2();
  const rings = changed.map(corners);
  for (const ring of rings) for (const [x, y] of ring) box.expandByPoint(new T.Vector2(x, y));
  box.expandByScalar(6);
  const size = box.getSize(new T.Vector2());
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 2048;
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#000';
  ctx.fillRect(0, 0, 2048, 2048);
  ctx.fillStyle = '#fff';
  for (const ring of rings) {
    ctx.beginPath();
    ring.forEach(([x, y], i) =>
      ctx[i ? 'lineTo' : 'moveTo'](((x - box.min.x) * 2048) / size.x, ((y - box.min.y) * 2048) / size.y),
    );
    ctx.fill();
  }
  const texture = new T.CanvasTexture(canvas);
  texture.flipY = texture.generateMipmaps = false;
  texture.magFilter = texture.minFilter = T.NearestFilter;
  return { texture, bounds: new T.Vector4(box.min.x, box.min.y, size.x, size.y) };
}

export function googleContext({ key, origin, cells, camera, renderer, scene, changed, failed }) {
  const tiles = new TilesRenderer();
  const dracoManager = new T.LoadingManager();
  dracoManager.setURLModifier((url) => (url.endsWith('.wasm') ? wasm : wrapper));
  const draco = new DRACOLoader(dracoManager).setDecoderConfig({ type: 'wasm' });
  tiles.registerPlugin(new GoogleCloudAuthPlugin({ apiToken: key, autoRefreshToken: true }));
  tiles.registerPlugin(new GLTFExtensionsPlugin({ dracoLoader: draco, autoDispose: false }));
  tiles.errorTarget = 6;
  tiles.setCamera(camera);
  const [lon, lat] = origin.map(T.MathUtils.degToRad);
  const enu = new T.Matrix4();
  // GEOID18 at the model origin (NOAA NGS, 47.6076 N, 122.342 W). The
  // projected design is a local tangent-plane approximation over Seattle.
  tiles.ellipsoid.getEastNorthUpFrame(lat, lon, -23.685, enu);
  const convergence = Math.atan(Math.tan(lon - T.MathUtils.degToRad(-123)) * Math.sin(lat));
  tiles.group.matrix
    .copy(enu.invert())
    .premultiply(new T.Matrix4().makeRotationZ(convergence))
    .premultiply(new T.Matrix4().makeRotationX(-Math.PI / 2));
  tiles.group.matrixAutoUpdate = false;
  tiles.group.matrixWorldNeedsUpdate = true;
  scene.add(tiles.group);
  const mask = proposalMask(cells);
  const proposed = { value: 1 };
  const credits = document.querySelector('#google-credits');
  credits.querySelector('img').src = mapsLogo;
  let last = '',
    disposed = false,
    lastVisible = false;
  tiles.addEventListener('load-model', ({ scene: tileScene }) => {
    tileScene.traverse((mesh) => {
      if (!mesh.isMesh) return;
      for (const mat of Array.isArray(mesh.material) ? mesh.material : [mesh.material]) {
        mat.onBeforeCompile = (shader) => {
          shader.uniforms.planMask = { value: mask.texture };
          shader.uniforms.planBounds = { value: mask.bounds };
          shader.uniforms.planShown = proposed;
          shader.vertexShader =
            'varying vec2 cityMetres;\n' +
            shader.vertexShader.replace(
              '#include <project_vertex>',
              '#include <project_vertex>\nvec4 pCity = modelMatrix * vec4(transformed, 1.0); cityMetres = vec2(pCity.x,-pCity.z);',
            );
          shader.fragmentShader =
            'varying vec2 cityMetres; uniform sampler2D planMask; uniform vec4 planBounds; uniform float planShown;\n' +
            shader.fragmentShader.replace(
              '#include <clipping_planes_fragment>',
              '#include <clipping_planes_fragment>\nif (planShown > 0.5 && texture2D(planMask,(cityMetres-planBounds.xy)/planBounds.zw).r > 0.49) discard;',
            );
        };
        mat.needsUpdate = true;
      }
    });
  });
  tiles.addEventListener('load-error', ({ tile }) => {
    if (!disposed && (!tile || !tiles.visibleTiles.size))
      queueMicrotask(() => {
        if (!disposed) failed();
      });
  });
  return {
    group: tiles.group,
    update(plan) {
      proposed.value = Number(plan);
      camera.updateMatrixWorld();
      tiles.group.updateMatrixWorld();
      tiles.setResolutionFromRenderer(camera, renderer);
      tiles.update();
      const visible = tiles.visibleTiles.size > 0;
      const attribution = tiles
        .getAttributions()
        .filter((a) => a.type === 'string')
        .map((a) => a.value)
        .join(' · ');
      if (last !== attribution) {
        credits.querySelector('span').textContent = attribution;
        last = attribution;
      }
      credits.hidden = !visible;
      if (visible !== lastVisible) {
        lastVisible = visible;
        changed(visible);
      }
    },
    dispose() {
      disposed = true;
      scene.remove(tiles.group);
      tiles.dispose();
      draco.dispose();
      mask.texture.dispose();
      credits.hidden = true;
    },
  };
}
