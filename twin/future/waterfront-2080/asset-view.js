import * as T from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const base = '/landmarks/waterfront-2080/';
const status = document.querySelector('[role=status]');
async function start() {
  const { assets } = await (await fetch(base + 'manifest.json')).json();
  const id = new URLSearchParams(location.search).get('asset') || assets[0].id;
  const asset = assets.find(a => a.id === id);
  if (!asset) throw Error('Unknown landmark');
  const select = document.querySelector('select');
  for (const a of assets) select.add(new Option(a.id, a.id, false, a.id === id));
  select.onchange = () => { location.search = '?asset=' + encodeURIComponent(select.value); };
  document.querySelector('#download').href = base + asset.file;
  const canvas = document.querySelector('canvas');
  const renderer = new T.WebGLRenderer({ canvas, antialias: true });
  renderer.setClearColor(0x152d40);
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(39, 1, 0.1, 20000);
  scene.add(new T.HemisphereLight(0xc8e7ff, 0x91a0bf, 1.4));
  const sun = new T.DirectionalLight(0xffcb98, 2.9); sun.position.set(-600, 900, 800); scene.add(sun);
  const { scene: model } = await new GLTFLoader().loadAsync(base + asset.file);
  model.traverse(m => { if (m.isMesh && !m.material.isMeshBasicMaterial) m.material.flatShading = true; });
  scene.add(model);
  const box = new T.Box3().setFromObject(model), size = box.getSize(new T.Vector3());
  const centre = box.getCenter(new T.Vector3());
  const radius = size.length() / 2;
  const controls = new OrbitControls(camera, canvas); controls.target.copy(centre);
  const render = () => renderer.render(scene, camera);
  function resize() {
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    camera.aspect = canvas.clientWidth / canvas.clientHeight; camera.updateProjectionMatrix();
    const distance = radius / Math.sin(T.MathUtils.degToRad(camera.fov / 2)) * Math.max(1, 1 / camera.aspect) * 1.15;
    camera.position.copy(centre).add(new T.Vector3(-0.7, 0.35, 1).normalize().multiplyScalar(distance));
    controls.update(); render();
  }
  controls.addEventListener('change', render); window.addEventListener('resize', resize); resize();
  status.textContent = `${asset.id} · metres · Y up · ground-centred origin · drag to orbit`;
  document.body.dataset.loaded = asset.id;
}
start().catch(error => { console.error(error); status.textContent = error.message; });
