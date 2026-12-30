// Keep the published page self-contained so it works over file:// and in an itch.io iframe.
import { readFile, writeFile } from 'node:fs/promises';
import { gzipSync } from 'node:zlib';
import { build } from 'esbuild';
import { chromium } from 'playwright-core';
import { drawSky } from './sky.js';

const read = path => readFile(new URL(path, import.meta.url), 'utf8');
const samples = JSON.parse(await read('../out/browser-samples.json'));
samples.credits += '\nThree.js  |  https://threejs.org/\n' + await read('node_modules/three/LICENSE');
// Keep all twelve ships offline without shipping redundant uncompressed mesh buffers.
for (const ship of samples.ships) {
  ship.mesh = gzipSync(Buffer.from(ship.glb, 'base64'), { level: 9 }).toString('base64');
  delete ship.glb;
}
samples.gallery = {};
for (const name of ['corsair', 'sovereign', 'vanguard', 'turret', 'engine', 'hangar', 'cockpit', 'gatling', 'freighter']) {
  const file = new URL('../docs/images/ultra_' + name + '.jpg', import.meta.url);
  samples.gallery[name] = 'data:image/jpeg;base64,' + await readFile(file, 'base64');
}
// Ship small thumbnails, so visiting the fleet does not decode twelve full atlases.
const browser = await chromium.launch({ channel: process.env.CHROME_CHANNEL || 'chrome' });
let sky;
try {
  const painter = await browser.newPage({ offline:true });
  sky = await painter.evaluate(drawSky);
  for (const ship of samples.ships) {
    ship.thumb = await painter.evaluate(async ({ cell, columns, count, png }) => {
      const image = new Image();
      image.src = png;
      await image.decode();
      const canvas = document.createElement('canvas');
      canvas.width = cell;
      canvas.height = Math.round(cell * .77);
      const x = (count - 3) % columns * cell;
      const y = Math.floor((count - 3) / columns) * cell + Math.floor((cell - canvas.height) / 2);
      canvas.getContext('2d').drawImage(image, -x, -y);
      return canvas.toDataURL();
    }, ship.views.oblique);
  }
} finally {
  await browser.close();
}
const result = await build({
  entryPoints: ['app.js'], bundle: true, minify: true, write: false,
  format: 'iife', target: 'es2022', legalComments: 'inline',
});
const style = await read('style.css');
const page = (await read('template.html'))
  .replace('/* STYLE */', () => style)
  .replace('/* SKY */', () => sky)
  .replace('/* DATA */', () => JSON.stringify(samples).replaceAll('<', '\\u003c'))
  .replace('/* APP */', () => result.outputFiles[0].text);
await writeFile(new URL('index.html', import.meta.url), page);
console.log('Built preview/index.html', Buffer.byteLength(page), 'bytes');
