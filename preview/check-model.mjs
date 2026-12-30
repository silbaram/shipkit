// Project the model independently of the PNG atlas and the viewer's cropping code.
import assert from 'node:assert/strict';
import { gunzipSync } from 'node:zlib';
import { Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const views = {
  top: [16, 1, 0],
  oblique: [32, .68, 0],
  isometric: [32, Math.sqrt(1 / 3), Math.PI / 4],
  dimetric: [32, .5, Math.PI / 4],
};

export async function reference(ship) {
  // Node only needs the geometry. The browser checks the real materials.
  const loader = new GLTFLoader().register(parser => ({
    name: 'geometryOnly',
    beforeRoot() { parser.json.materials = parser.json.materials.map(() => ({})); },
  }));
  const bytes = gunzipSync(Buffer.from(ship.mesh, 'base64'));
  const { scene } = await loader.parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.length), '');
  const vertices = [];
  let triangles = 0, engines = 0;
  scene.updateMatrixWorld();
  scene.traverseVisible(node => {
    if (node.name.startsWith('socket_engine_')) engines++;
    if (!node.isMesh) return;
    for (let parent = node; parent; parent = parent.parent) {
      if (/colonly|_LOD|_FAR$|-col$/.test(parent.name)) return;
    }
    const { index, attributes } = node.geometry;
    triangles += (index || attributes.position).count / 3;
    for (let i = 0; i < attributes.position.count; i++) {
      vertices.push(new Vector3().fromBufferAttribute(attributes.position, i).applyMatrix4(node.matrixWorld));
    }
  });
  assert.equal(ship.engines, engines);
  assert.equal(ship.triangles, triangles, ship.faction + ' triangle count');
  assert(ship.mpp > 0);
  const bounds = {};
  for (const [name, [count, slope, offset]] of Object.entries(views)) {
    assert.equal(ship.views[name].count, count);
    bounds[name] = [];
    const lift = Math.sqrt(1 - slope * slope);
    for (let frame = 0; frame < count; frame++) {
      const angle = frame * Math.PI * 2 / count + offset;
      const c = Math.cos(angle), s = Math.sin(angle);
      let left = Infinity, top = Infinity, right = -Infinity, bottom = -Infinity;
      for (const { x, y, z } of vertices) {
        const u = c * x - s * z;
        const v = slope * (s * x + c * z) - lift * y;
        left = Math.min(left, u);
        right = Math.max(right, u);
        top = Math.min(top, v);
        bottom = Math.max(bottom, v);
      }
      // The sample exporter adds a one-pixel outline on each side.
      bounds[name].push([(right - left) / ship.mpp + 2, (bottom - top) / ship.mpp + 2]);
    }
  }
  return { triangles, bounds };
}
