// Bake once at build time to keep terrain generation off the visitor's main thread.
export function drawSky() {
  const canvas = document.createElement('canvas');
  const w = canvas.width = 2048;
  const h = canvas.height = w / 2;
  const c = canvas.getContext('2d');
  let seed = 734;
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const field = Float32Array.from({ length: 65536 }, random);
  function noise(x, y) {
    const i = Math.floor(x), j = Math.floor(y);
    const p = i & 255, q = (i + 1) & 255, r = (j & 255) * 256, s = ((j + 1) & 255) * 256;
    const u = x - i, v = y - j, a = u * u * (3 - 2 * u), b = v * v * (3 - 2 * v);
    return (field[r+p] * (1-a) + field[r+q] * a) * (1-b) + (field[s+p] * (1-a) + field[s+q] * a) * b;
  }
  function clouds(x, y) {
    let n = 0;
    for (let k = 1; k <= 64; k *= 2) n += (noise(x*k, y*k) - .5) / k;
    return n;
  }
  const frame = c.createImageData(w, h);
  const pixels = frame.data;
  for (let y = 0; y < h; y++) {
    const v = y / h;
    for (let x = 0; x < w; x++) {
      const u = x / w;
      const dx = 2 * (u - 1.18), dy = v - 2.92;
      const depth = 2.51 - Math.sqrt(dx*dx + dy*dy);
      const sun = Math.exp(-Math.pow((u - .85) * 7, 2));
      const grain = random() * 3;
      let r, g, b;
      if (depth < 0) {
        const warp = clouds(u * 7, v * 3);
        const mist = clouds(u * 10 + warp, v * 8 + warp * 2);
        const lane = v + u * .61 - .73 + .14 * warp;
        const n = Math.pow(Math.max(0, mist + warp * .5 + .56), 2) * Math.exp(-8 * lane * lane);
        r = 5 + n * 26;
        g = 10 + n * 54;
        b = 21 + n * 95;
        const mx = 2 * (u - .415), my = v - .235;
        const d = Math.sqrt(mx*mx + my*my) / .049;
        if (d < 1) {
          const craters = clouds(mx * 145, my * 145);
          const moon = Math.max(0, (mx + my * .38) * 20 - .58 * Math.sqrt(1-d*d));
          const light = moon * (1 + craters * .6) + .24 * d ** 18;
          r = 10 + light * 88;
          g = 17 + light * 116;
          b = 29 + light * 144;
        }
      } else {
        // Foreshorten clouds towards the limb, and shade the ocean underneath.
        const t = Math.atan2(dx, -dy) * 21;
        const z = Math.sqrt(depth) * 14;
        const terrain = clouds(t, z);
        const cloud = clouds(t * 1.6 + terrain * 1.4, z * 2.3 + terrain * 2);
        const light = Math.exp(-depth * 5.9) * (.37 + sun * .78);
        const ice = Math.max(0, cloud + terrain * .52 + .06) * light;
        const night = terrain > .2 && noise(t*46,z*46) > .78 ? random() ** 5 * 140 : 0;
        r = 7 + light * 9 + 165 * ice + night;
        g = 16 + light * 52 + 186 * ice + .7 * night;
        b = 34 + light * 117 + 202 * ice + .38 * night;
      }
      const dist = Math.abs(depth);
      const glow = (Math.exp(-dist * 15) * .52 + Math.exp(-dist * 70)) * (.56 + sun * .8);
      const rim = Math.exp(-dist * 330) * (.6 + sun * .7);
      const i = (y*w + x) * 4;
      pixels[i] = r + 42*glow + 140*rim + grain;
      pixels[i+1] = g + 131*glow + 184*rim + grain;
      pixels[i+2] = b + 213*glow + 190*rim + grain;
      pixels[i+3] = 255;
    }
  }
  c.putImageData(frame, 0, 0);
  for (let i = 0; i < w*h/380; i++) {
    const x = random()*w, y = random()*h;
    if (Math.hypot(x/h - 2.36, y/h - 2.92) < 2.51 || Math.hypot(x/h - .83, y/h - .235) < .049) continue;
    const size = random() ** 9;
    c.fillStyle = 'rgba(215,233,255,' + (.2 + random() * .8) + ')';
    c.beginPath();
    c.arc(x, y, .44 + size * .98, 0, 2*Math.PI);
    c.fill();
    if (size > .93) {
      const halo = c.createRadialGradient(x,y,0,x,y,9);
      halo.addColorStop(0,'#e1f4ffcc');
      halo.addColorStop(.25,'#80b6ff44');
      halo.addColorStop(1,'#4185ff00');
      c.fillStyle = halo;
      c.fillRect(x-9,y-9,18,18);
    }
  }
  return canvas.toDataURL('image/webp', .91);
}
