import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const views = [
  [
    [-2060, 915, 2350],
    [-165, 95, -115],
    'A speculative waterfront built on Seattle’s street grid and building footprints',
  ],
  [[-740, 365, 825], [-200, 218, -120], 'Two curving towers share gardens high above Pike Place'],
  [[-475, 183, 800], [-315, 32, 394], 'An elevated train links a chain of planted islands in Elliott Bay'],
  [[-1430, 193, -340], [-1100, 81, -720], 'The Space Needle anchors the north end of the new skyline'],
  [
    [0, 4100, -94],
    [0, 0, -95],
    'Elliott Bay runs along the lower edge. The shoreline and terrain are simplified',
  ],
];
const status = document.querySelector('[role=status]');
async function start() {
  const canvas = document.querySelector('canvas');
  const renderer = new T.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = T.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false;
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(39, 1, 1, 16000);
  const controls = new OrbitControls(camera, canvas);
  controls.minDistance = 45;
  controls.maxDistance = 8100;
  controls.maxPolarAngle = Math.PI * 0.49;
  const sky = new T.HemisphereLight(0xc8e7ff, 0x91a0bf, 1.4);
  const sun = new T.DirectionalLight(0xffcb98, 2.9);
  sun.castShadow = true;
  Object.assign(sun.shadow.camera, {
    left: -2300,
    right: 2300,
    bottom: -2250,
    top: 2250,
    near: 1,
    far: 10000,
  });
  sun.shadow.camera.updateProjectionMatrix();
  sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.normalBias = 1.2;
  sun.shadow.bias = -0.00012;
  scene.add(sun, sky);
  const render = () => renderer.render(scene, camera);
  controls.addEventListener('change', render);
  const buttons = [...document.querySelectorAll('nav button')];
  let selected = 0;
  function select(i) {
    selected = i;
    const [eye, target, caption] = views[i];
    camera.position.fromArray(eye);
    controls.target.fromArray(target);
    camera.position
      .sub(controls.target)
      .multiplyScalar(Math.max(1, Math.min(1.95, 1.48 / camera.aspect)))
      .add(controls.target);
    controls.update();
    buttons.forEach((b, j) => b.setAttribute('aria-pressed', String(j === i)));
    document.querySelector('#caption').textContent = caption;
    render();
  }
  buttons.forEach((b, i) => (b.onclick = () => select(i)));
  function resize() {
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    camera.aspect = canvas.clientWidth / canvas.clientHeight;
    camera.updateProjectionMatrix();
    select(selected);
  }
  const button = document.querySelector('#sun');
  function light(day) {
    button.dataset.day = String(day);
    button.textContent = day ? 'Sunset' : 'Daylight';
    sky.intensity = day ? 2 : 1.35;
    sun.color.set(day ? 0xfff3dc : 0xffbf89);
    sun.position.set(-3100, day ? 4800 : 1800, 1400);
    renderer.shadowMap.needsUpdate = true;
    render();
  }
  button.onclick = () => light(button.dataset.day !== 'true');
  window.addEventListener('resize', resize);
  resize();
  const { scene: model } = await new GLTFLoader().loadAsync(document.querySelector('.download').href);
  model.traverse((m) => {
    if (!m.isMesh || m.material.isMeshBasicMaterial) return;
    m.castShadow = m.receiveShadow = true;
    m.material.flatShading = true;
  });
  scene.add(model);
  light(button.dataset.day === 'true');
  status.hidden = true;
}
start().catch((error) => {
  console.error(error);
  status.textContent =
    'Could not display the model. Check WebGL and rebuild the local data with make twin-data';
});
