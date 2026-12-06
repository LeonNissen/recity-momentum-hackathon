import * as T from 'three';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { HAZARD_COLORS } from './flythrough-evidence.js';

function positions(xyz, lift) {
  const result = new Float32Array(xyz.length);
  for (let i = 0; i < xyz.length; i += 3) {
    result[i] = xyz[i];
    result[i + 1] = xyz[i + 2] + lift;
    result[i + 2] = -xyz[i + 1];
  }
  return result;
}

// The pitch can emphasize one edge over all five. Both layers must follow
// the same selector so Hide lines also clears a paused presentation.
export function createZoneEdges(scene, boundaries, select, render) {
  const style = { depthTest: false, depthWrite: false, transparent: true, toneMapped: false, fog: false };
  const zones = new T.Group();
  zones.visible = false;
  scene.add(zones);
  for (const [id, color] of Object.entries(HAZARD_COLORS)) {
    if (!boundaries[id]?.length) continue;
    const geometry = new T.BufferGeometry();
    geometry.setAttribute('position', new T.BufferAttribute(positions(boundaries[id], 5), 3));
    const line = new T.LineSegments(geometry, new T.LineBasicMaterial({ ...style, color, opacity: .85 }));
    line.name = id;
    line.renderOrder = 7;
    zones.add(line);
  }
  const highlight = new LineSegments2(new LineSegmentsGeometry(),
    new LineMaterial({ ...style, color: 0xff66b7, linewidth: 2.5 }));
  highlight.renderOrder = 4;
  highlight.visible = false;
  scene.add(highlight);

  function set(all, id) {
    zones.visible = all && zones.children.length > 0;
    const next = boundaries[id]?.length ? id : '';
    if (next !== highlight.name) {
      highlight.geometry.dispose();
      highlight.geometry = new LineSegmentsGeometry();
      if (next) highlight.geometry.setPositions(positions(boundaries[next], 1));
      highlight.name = next;
      highlight.visible = Boolean(next);
    }
    select.value = zones.visible ? 'all' : next;
    select.classList.toggle('active', Boolean(select.value));
  }
  select.onchange = () => {
    set(select.value === 'all', select.value);
    render();
  };
  set(false, '');
  return {
    set,
    get all() { return zones.visible; },
    get selected() { return highlight.name; },
    visibleZones: () => zones.visible ? zones.children.map(line => line.name) : [],
  };
}
