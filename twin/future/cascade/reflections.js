import * as T from 'three';

// One shared capture of the surrounding buildings. Use only the opaque city
// shells so scenario overlays, the towers themselves and the UI never reflect.
export function downtownReflection(renderer, scene, plan, sun, sky) {
  const backdrop = new T.Scene();
  backdrop.background = scene.background;
  backdrop.environment = scene.environment;
  backdrop.environmentIntensity = scene.environmentIntensity;
  backdrop.fog = scene.fog;
  const light = sun.clone();
  light.castShadow = false;
  light.position.sub(sun.target.position);
  backdrop.add(light, sky.clone());
  plan.updateWorldMatrix(true, true);
  plan.traverseVisible((mesh) => {
    if (!mesh.isMesh || !/^Rebuilt_(palette_|roofs|terraces)/.test(mesh.parent.name)) return;
    const copy = new T.Mesh(mesh.geometry, mesh.material);
    copy.matrixAutoUpdate = false;
    copy.matrix.copy(mesh.matrixWorld);
    backdrop.add(copy);
  });
  const target = new T.WebGLCubeRenderTarget(256, { generateMipmaps: true, minFilter: T.LinearMipmapLinearFilter });
  const probe = new T.CubeCamera(2, 200000, target);
  probe.position.set(688, 235, -1281);
  const pending = renderer.shadowMap.needsUpdate;
  probe.update(renderer, backdrop);
  renderer.shadowMap.needsUpdate = pending;
  return target.texture;
}
