import { AdditiveBlending, CanvasTexture, Color, Sprite, SpriteMaterial, Box3, DirectionalLight, HemisphereLight, LoadingManager, PerspectiveCamera,
  Scene, Vector3, WebGLRenderer } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// The GLBs and their original shared textures are all in the offline bundle.
export function createViewer(canvas, textures, stop) {
  const context = canvas.getContext('webgl2', { alpha: true, antialias: true });
  if (!context) throw new Error('WebGL 2 unavailable');
  const renderer = new WebGLRenderer({ canvas, context, alpha: true, antialias: true });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.autoUpdate = false;
  const scene = new Scene();
  // The ship fits in a unit sphere. Keep depth precision for nearly flush decals.
  const camera = new PerspectiveCamera(28, 1, .25, 16);
  const controls = new OrbitControls(camera, canvas);
  controls.enablePan = false;
  controls.autoRotateSpeed = .85;
  controls.addEventListener('start', stop);
  const models = new Map();
  let active, anim, last, intro;
  const distance = 4.4;
  controls.minDistance = distance * .37;
  controls.maxDistance = distance * 2.4;
  const glow = glowTexture();

  scene.add(new HemisphereLight(0xc7dbff, 0x6b7da1, .84));
  function light(color, power, x, y, z) {
    const sun = new DirectionalLight(color, power);
    sun.position.set(x, y, z);
    scene.add(sun);
    return sun;
  }
  const key = light(0xfff2dd, 3.25, 4, 6, 3);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  Object.assign(key.shadow.camera, { left:-1, right:1, top:1, bottom:-1, near:5, far:11 });
  key.shadow.camera.updateProjectionMatrix();
  key.shadow.normalBias = .002;
  light(0x8cd9ff, 3.25, -5, 1, 4);
  light(0x83adff, 1.7, -3, -1, -4);

  // Fit the visible vertices at the default distance. A long horizontal hull can
  // fill a wide screen, then pull back as the user tips it towards the top edge.
  // The actual camera distance remains under the user's zoom control.
  function draw() {
    if (!active || canvas.hidden || context.isContextLost()) return;
    camera.updateMatrixWorld();
    const m = camera.matrixWorldInverse.elements;
    let limit = 0;
    const points = active.userData.hull;
    for (let i = 0; i < points.length; i += 3) {
      const x = points[i], y = points[i+1], z = points[i+2];
      const u = Math.abs(x*m[0] + y*m[4] + z*m[8]);
      const v = Math.abs(x*m[1] + y*m[5] + z*m[9]);
      const depth = distance - (x*m[2] + y*m[6] + z*m[10]);
      limit = Math.max(limit, u / (.88 * camera.aspect * depth), v / (.80 * depth));
    }
    // Leave space for the screen-facing glows even when looking across a nozzle.
    for (const { x, y, z, radius } of active.userData.flares) {
      const u = Math.abs(x*m[0] + y*m[4] + z*m[8]) + radius;
      const v = Math.abs(x*m[1] + y*m[5] + z*m[9]) + radius;
      const depth = distance - (x*m[2] + y*m[6] + z*m[10]);
      limit = Math.max(limit, u / (.97 * camera.aspect * depth), v / (.97 * depth));
    }
    camera.zoom = Math.min(1.9, Math.tan(camera.fov * Math.PI / 360) / limit);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  }
  controls.addEventListener('change', draw);
  controls.addEventListener('start', () => cancelAnimationFrame(intro));

  async function load(ship) {
    // GLTFLoader can resolve with missing maps. Track failures per model, including
    // overlapping requests while the visitor is changing ships.
    let failed = false;
    const manager = new LoadingManager();
    manager.onError = () => { failed = true; };
    manager.setURLModifier(path => {
      // Three creates and revokes these URLs for GLB bufferView images.
      if (path.startsWith('blob:')) return path;
      if (Object.hasOwn(textures, path)) return textures[path];
      failed = true;
      throw new Error('Missing preview texture');
    });
    const loader = new GLTFLoader(manager);
    const compressed = Uint8Array.from(atob(ship.mesh), c => c.charCodeAt(0));
    const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
    const { scene: root } = await loader.parseAsync(await new Response(stream).arrayBuffer(), '');
    if (failed) throw new Error('Failed to load ship textures');
    // Godot treats collision geometry as physics only. Exclude it from framing too.
    const hidden = [];
    root.traverse(node => {
      if (/colonly|_LOD|_FAR$|-col$/.test(node.name)) hidden.push(node);
    });
    for (const node of hidden) node.removeFromParent();
    const box = new Box3().setFromObject(root, true);
    if (box.isEmpty()) throw new Error('Empty ship');
    const center = box.getCenter(new Vector3());
    const scale = 2 / box.getSize(new Vector3()).length();
    const hull = [], sockets = [];
    const point = new Vector3();
    let order = 0;
    root.traverseVisible(node => {
      if (/^socket_(engine|light)_/.test(node.name)) sockets.push(node);
      if (!node.isMesh) return;
      // Keep coplanar surfaces in GLB order regardless of image decode timing.
      node.renderOrder = order++;
      node.castShadow = node.receiveShadow = true;
      if (node.material.map) node.material.map.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
      for (let i = 0; i < node.geometry.attributes.position.count; i++) {
        node.getVertexPosition(i, point).applyMatrix4(node.matrixWorld).sub(center).multiplyScalar(scale);
        hull.push(point.x, point.y, point.z);
      }
    });
    if (!hull.length || !Number.isFinite(scale)) throw new Error('Invalid hull');
    root.position.sub(center).multiplyScalar(scale);
    root.scale.multiplyScalar(scale);
    root.userData.hull = new Float32Array(hull);
    root.userData.flares = illuminate(sockets, glow, ship);
    return root;
  }

  function resize(reset = false) {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    camera.aspect = w / h;
    renderer.setPixelRatio(Math.min(2, devicePixelRatio));
    renderer.setSize(w, h, false);
    if (reset) {
      cancelAnimationFrame(intro);
      camera.position.set(.96, .76, -1).setLength(distance);
    }
    controls.update();
    draw();
  }

  function tick(now) {
    controls.update(Math.min(.06, (now - last) / 1000));
    last = now;
    anim = requestAnimationFrame(tick);
  }

  return {
    get(ship) {
      const pending = models.get(ship) || load(ship).catch(error => {
        if (models.get(ship) === pending) models.delete(ship);
        throw error;
      });
      models.delete(ship);
      models.set(ship, pending);
      return pending;
    },
    show(root, touring, rear) {
      if (active) scene.remove(active);
      active = root;
      scene.add(active);
      // Keep a short history. Do not retain an entire tour's GPU allocations.
      while (models.size > 2) {
        const [oldest, pending] = models.entries().next().value;
        models.delete(oldest);
        pending.then(release, () => {}); // Load failures are handled by display().
      }
      renderer.shadowMap.needsUpdate = true;
      resize(true);
      if (touring && rear) {
        camera.position.set(-.86, .55, 1).setLength(distance);
        controls.update();
      } else if (!touring && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        const end = camera.position.clone();
        const start = performance.now();
        const arrive = now => {
          const t = Math.max(0, 1 - (now - start) / 1050) ** 3;
          camera.position.copy(end).applyAxisAngle(camera.up, -.32 * t).multiplyScalar(1 + .21 * t);
          controls.update();
          if (t) intro = requestAnimationFrame(arrive);
        };
        arrive(start);
      }
    },
    resize, draw,
    spin(on) {
      cancelAnimationFrame(intro);
      cancelAnimationFrame(anim);
      controls.autoRotate = on;
      if (on) {
        last = performance.now();
        anim = requestAnimationFrame(tick);
      }
    },
    zoom(factor) {
      cancelAnimationFrame(intro);
      camera.position.multiplyScalar(factor);
      controls.update();
    },
    rotate(x, y) {
      camera.position.applyAxisAngle(new Vector3(0, 1, 0), x);
      const side = new Vector3().crossVectors(camera.up, camera.position).normalize();
      camera.position.applyAxisAngle(side, y);
      controls.update();
    },
  };
}

function release(root) {
  const resources = new Set();
  root.traverse(node => {
    if (node.isSprite) resources.add(node.material); // Sprite geometry and glow map are shared.
    if (!node.isMesh) return;
    resources.add(node.geometry);
    resources.add(node.material);
    for (const value of Object.values(node.material)) {
      if (value?.isTexture) resources.add(value);
    }
  });
  for (const resource of resources) resource.dispose();
}

function glowTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 96;
  const c = canvas.getContext('2d');
  const gradient = c.createRadialGradient(48, 48, 0, 48, 48, 48);
  for (const [at, alpha] of [[0,1], [.12,.88], [.27,.36], [.54,.09], [1,0]]) {
    gradient.addColorStop(at, 'rgba(255,255,255,' + alpha + ')');
  }
  c.fillStyle = gradient;
  c.fillRect(0, 0, 96, 96);
  return new CanvasTexture(canvas);
}

// Exhaust and navigation lights follow the exported sockets as the camera orbits.
function illuminate(sockets, glow, ship) {
  const flares = [];
  const tint = { sovereign:0x3bffec, vanguard:0x4097ff, corsair:0xff8629 }[ship.faction];
  function flare(socket, color, size, strength, offset = 0) {
    const sprite = new Sprite(new SpriteMaterial({
      map:glow, color, opacity:strength, transparent:true, blending:AdditiveBlending, depthWrite:false,
    }));
    sprite.position.x = offset;
    sprite.scale.setScalar(size);
    socket.add(sprite);
    const { x, y, z } = sprite.getWorldPosition(new Vector3());
    const radius = sprite.getWorldScale(new Vector3()).x / 2;
    flares.push({ x, y, z, radius });
  }
  for (const socket of sockets) {
    if (socket.name.startsWith('socket_engine_')) {
      const width = ship.length * (ship.engines > 6 ? .042 : .064);
      flare(socket, tint, width * 3.5, .6);
      for (let i = 0; i < 10; i++) {
        const t = i / 10;
        flare(socket, i < 2 ? 0xdfffff : tint, width * (1.5 - t), (1-t) ** 2, width * 2.8 * t);
      }
    } else {
      const { color, size_m: size } = socket.userData;
      if (color && size) flare(socket, new Color().fromArray(color), size * 7, .85);
    }
  }
  return flares;
}
