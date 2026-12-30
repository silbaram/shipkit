// End-to-end checks for the standalone page, including touch input and an offline launch.
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { chromium } from 'playwright-core';
import { reference } from './check-model.mjs';

const entry = new URL('index.html', import.meta.url);
const html = await readFile(entry);
const data = JSON.parse(html.toString().match(/<script id="data" type="application\/json">([^<]+)<\/script>/)[1]);
assert.equal(data.ships.length, 12);
assert.equal(new Set(data.ships.map(s => s.role)).size, 10);
assert.equal(new Set(data.ships.map(s => s.faction)).size, 3);
const models = await Promise.all(data.ships.map(reference));
const server = createServer((req, res) => {
  if (req.url !== '/') return res.writeHead(404).end();
  res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' }).end(html);
});
const browser = await chromium.launch({
  channel: process.env.CHROME_CHANNEL || 'chrome', args: ['--enable-unsafe-swiftshader'],
});
const errors = [];
const checkLayout = async page => {
  const issues = await page.evaluate(() => {
    const problems = [];
    if (document.documentElement.scrollWidth > innerWidth) problems.push('horizontal scrolling');
    const name = document.querySelector('.identity').getBoundingClientRect();
    const mode = document.querySelector('.switch').getBoundingClientRect();
    if (name.right > mode.left && name.left < mode.right && name.bottom > mode.top && name.top < mode.bottom) problems.push('title and controls overlap');
    const grid = document.getElementById('atlas').getBoundingClientRect();
    const controls = document.getElementById('frames').getBoundingClientRect();
    if (grid.height && grid.bottom > controls.top) problems.push('controls cover the sheet');
    for (const el of document.querySelectorAll('button, header, #frames, #views, #atlas, .identity dl')) {
      if (el.clientWidth && el.scrollWidth > el.clientWidth + 2) problems.push(el.id || el.innerText);
    }
    return problems;
  });
  assert.deepEqual(issues, []);
};

// The browser compositor can round a colour channel differently by one level.
async function samePixels(page, a, b) {
  if (a.equals(b)) return true;
  return page.evaluate(async sources => {
    const [left, right] = await Promise.all(sources.map(async src => {
      const image = new Image();
      image.src = src;
      await image.decode();
      const canvas = document.createElement('canvas');
      canvas.width = image.width;
      canvas.height = image.height;
      const ctx = canvas.getContext('2d');
      ctx.drawImage(image, 0, 0);
      return ctx.getImageData(0, 0, image.width, image.height).data;
    }));
    return left.length === right.length && left.every((v, i) => Math.abs(v - right[i]) <= 1);
  }, [a, b].map(buffer => 'data:image/png;base64,' + buffer.toString('base64')));
}

async function checkCamera(page) {
  async function checkPixels() {
    await page.waitForSelector('#orbit:visible');
    const result = await page.locator('#orbit').evaluate(canvas => {
      const gl = canvas.getContext('webgl2');
      const { width: w, height: h } = canvas;
      const pixels = new Uint8Array(w * h * 4);
      gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
      let visible = 0;
      for (let i = 0; i < w * h; i++) {
        if (!pixels[4 * i + 3]) continue;
        if (i < w || i >= w * (h - 1) || i % w === 0 || i % w === w - 1) return 'clipped';
        visible++;
      }
      return visible > 100 ? 'visible' : 'empty';
    });
    assert.equal(result, 'visible', '3D model at default zoom');
  }
  for (const button of await page.locator('#fleet button').all()) {
    await button.click();
    await checkPixels();
    await page.focus('#orbit');
    for (let i = 0; i < 6; i++) await page.keyboard.press('ArrowRight');
    for (let i = 0; i < 4; i++) await page.keyboard.press('ArrowUp');
    await checkPixels();
  }
  // A recoverable context loss must not permanently disable 3D or interrupt 2D.
  for (const resume of [true, false]) {
    if (!resume) await page.click('#sprites');
    const ext = await page.evaluateHandle(() =>
      document.getElementById('orbit').getContext('webgl2').getExtension('WEBGL_lose_context'));
    await ext.evaluate(e => e.loseContext());
    await page.waitForSelector('#model:disabled');
    assert(await page.isVisible('#tile'));
    await ext.evaluate(e => e.restoreContext());
    await page.waitForSelector('#model:enabled');
    await ext.dispose();
    if (resume) await checkPixels();
    else assert(await page.isVisible('#tile'));
  }
}

async function checkSlider(page, width) {
  await page.setViewportSize({ width, height: 568 });
  await checkLayout(page);
  const rect = await page.locator('#scrub').boundingBox();
  assert(rect.width > 180, 'full sheet slider too narrow');
  const client = await page.context().newCDPSession(page);
  const drag = (type, x) => client.send('Input.dispatchTouchEvent', {
    type: 'touch' + type, touchPoints: x == null ? [] : [{ x, y: rect.y + rect.height / 2 }],
  });
  await page.evaluate(() => {
    const slider = document.getElementById('scrub');
    window.steps = new Set([slider.value]);
    slider.addEventListener('input', () => window.steps.add(slider.value));
  });
  const start = Math.ceil(rect.x + 8), end = Math.floor(rect.x + rect.width - 8);
  await drag('Start', start);
  await drag('Move', end + 4);
  for (let x = end; x >= start - 4; x -= 4) await drag('Move', x);
  await drag('End');
  await client.detach();
  assert.equal(await page.evaluate(() => window.steps.size), 32, 'touch access to all directions');
}

async function check(mobile) {
  const page = await browser.newPage({
    isMobile: mobile, hasTouch: mobile, offline: !mobile, reducedMotion: 'reduce',
    viewport: mobile ? { width: 390, height: 844 } : { width: 1360, height: 820 },
  });
  page.setDefaultTimeout(10000);
  const url = mobile ? 'http://127.0.0.1:' + server.address().port + '/' : entry.href;
  page.on('pageerror', error => errors.push(error.message));
  page.on('console', msg => {
    if (msg.type() === 'error' || /Shipkit 3D preview|couldn.t load texture/i.test(msg.text())) {
      errors.push(msg.text().slice(0, 200));
    }
  });
  page.on('request', r => {
    if (r.url() !== url && !/^(data|blob):/.test(r.url())) errors.push(r.url().slice(0, 80));
  });
  // Keep the last 3D frame readable for the desktop clipping and recovery checks.
  if (!mobile) await page.addInitScript(() => {
    const get = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function(type, options) {
      return get.call(this, type, type === 'webgl2' ? { ...options, preserveDrawingBuffer: true } : options);
    };
  });
  const press = selector => mobile ? page.tap(selector) : page.click(selector);
  await page.goto(url);
  const ready = async () => {
    await page.waitForSelector('#orbit:visible, #message.fallback:visible');
    assert.deepEqual(errors, []);
    assert(await page.isVisible('#orbit'), await page.innerText('#message'));
  };
  await ready();
  await checkLayout(page);
  assert.equal(await page.locator('#fleet img').count(), 12);
  await page.evaluate(() => Promise.all([...document.querySelectorAll('#sky, #fleet img')].map(img => img.decode())));
  const bounds = await page.locator('#orbit').boundingBox();
  const x = Math.round(bounds.x + bounds.width / 2), y = Math.round(bounds.y + bounds.height / 2);
  const shot = () => page.screenshot({ clip: { x: x - 100, y: y - 100, width: 200, height: 200 } });
  const before = await shot();
  let rotated;
  if (mobile) {
    const client = await page.context().newCDPSession(page);
    const touch = (type, xs) => client.send('Input.dispatchTouchEvent', {
      type: 'touch' + type, touchPoints: xs.map((offset, id) => ({ id, x: x + offset, y })),
    });
    await touch('Start', [-50]);
    await touch('Move', [45]);
    await touch('End', []);
    rotated = await shot();
    await touch('Start', [-30, 30]);
    await touch('Move', [-47, 47]);
    await touch('End', []);
  } else {
    await page.mouse.move(x - 70, y);
    await page.mouse.down();
    await page.mouse.move(x + 70, y + 35, { steps: 4 });
    await page.mouse.up();
    rotated = await shot();
    await page.mouse.wheel(0, -180);
  }
  assert(!await samePixels(page, rotated, before), 'rotation');
  await page.waitForTimeout(160);
  assert(!await samePixels(page, await shot(), rotated), 'zoom');
  await press('#reset');
  assert(await samePixels(page, await shot(), before), 'reset camera');
  await press('#turn');
  await page.waitForTimeout(250);
  assert(!await samePixels(page, await shot(), before), 'auto rotate');
  await press('#turn');
  await press('#focus');
  assert(await page.isHidden('#fleet'));
  await press('#focus');
  await press('#back');
  await ready();
  assert.equal(await page.innerText('#position'), '12');
  await press('#forward');
  await ready();
  assert.equal(await page.innerText('#position'), '01');
  if (!mobile) {
    await press('#tour');
    await page.waitForFunction(() => document.getElementById('position').textContent === '02');
    await ready();
    assert.equal(await page.getAttribute('#tour', 'aria-pressed'), 'true');
    await page.focus('#orbit');
    await page.keyboard.press('ArrowRight');
    assert.equal(await page.getAttribute('#tour', 'aria-pressed'), 'false');
  }
  await press('#gallery');
  for (let i = 0; i < 9; i++) {
    await page.locator('#scene').evaluate(image => image.decode());
    assert.equal(await page.locator('#scene').evaluate(image => image.naturalWidth), 1280);
    assert.equal(await page.innerText('#scene-index'), String(i + 1).padStart(2, '0') + ' / 09');
    await press('#later');
  }
  await press('#earlier');
  assert.equal(await page.innerText('#scene-index'), '09 / 09');
  await press('#showcase form button');
  await press('#credits');
  assert.match(await page.innerText('dialog pre'), /Michael Davies[\s\S]*CC BY 3.0[\s\S]*PixelPlanets[\s\S]*three.js authors/);
  await press('dialog[open] form button');
  assert.match(await page.getAttribute('.cta', 'href'), /silbaram\/shipkit\/releases\/latest$/);
  if (!mobile) await checkCamera(page);
  const frames = await page.evaluate(async refs => {
    const loaded = canvas => {
      const c = canvas.getContext('2d');
      return c.getImageData(0, 0, canvas.width, canvas.height).data.some((v, i) => i % 4 === 3 && v > 0);
    };
    const wait = () => new Promise(r => setTimeout(r, 50));
    let count = 0;
    document.getElementById('sprites').click();
    for (const [index, ship] of document.querySelectorAll('#fleet button').entries()) {
      ship.click();
      const { triangles, bounds } = refs[index];
      if (document.getElementById('triangles').textContent !== triangles.toLocaleString('en-US')) {
        throw Error('Wrong triangle count for ' + ship.innerText);
      }
      for (const view of document.querySelectorAll('#views button')) {
        view.click();
        const expected = bounds[view.dataset.text];
        const tile = document.getElementById('tile');
        for (let i = 0; i < 60 && !loaded(tile); i++) await wait();
        if (!loaded(tile)) throw Error('Empty sprite');
        document.getElementById('sheet').click();
        const cells = [...document.querySelectorAll('#atlas canvas')];
        if (cells.length !== expected.length) throw Error('Wrong sheet ' + view.dataset.text);
        for (const [i, cell] of cells.entries()) {
          const { width, height } = cell;
          const pixels = cell.getContext('2d').getImageData(0, 0, width, height).data;
          let left = width, right = -1, top = height, bottom = -1;
          for (let p = 0; p < width * height; p++) {
            if (!pixels[p * 4 + 3]) continue;
            const x = p % width, y = Math.floor(p / width);
            left = Math.min(left, x);
            right = Math.max(right, x);
            top = Math.min(top, y);
            bottom = Math.max(bottom, y);
          }
          // Each edge may round by one pixel during rasterization.
          const [w, h] = expected[i];
          if (Math.abs(right - left + 1 - w) > 2 || Math.abs(bottom - top + 1 - h) > 2) {
            throw Error('Projection mismatch: ' + ship.innerText + ' ' + view.dataset.text + ' frame ' + i);
          }
        }
        count += cells.length;
        cells.at(-1).parentElement.click();
        if (tile.toDataURL() !== cells.at(-1).toDataURL()) throw Error('Selected frame differs');
        document.getElementById('right').click();
        if (tile.toDataURL() !== cells[0].toDataURL()) throw Error('Frame failed to wrap');
      }
    }
    return count;
  }, models);
  assert.equal(frames, 1344);
  await press('#sheet');
  if (mobile) {
    await checkSlider(page, 320);
    await checkSlider(page, 390);
  }
  await press('#lang');
  assert.equal(await page.innerText('#role'), '순양함');
  await checkLayout(page);
  if (mobile) {
    for (const [width, height] of [[320, 568], [480, 320], [844, 390], [768, 1024], [390, 844]]) {
      await page.setViewportSize({ width, height });
      await checkLayout(page);
    }
  }
  await press('#model');
  await ready();
  const cruiser = await shot();
  await press('#fleet button:nth-child(2)');
  await ready();
  const fighter = await shot();
  assert(!await samePixels(page, fighter, cruiser), 'switch 3D model');
  await checkLayout(page);
  await page.close();
  console.log(mobile ? 'Mobile Chromium (touch emulation, HTTP)' : 'Desktop Chromium (offline file)',
              'OK, 12 ships,', frames, 'frames');
}

try {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  await check(false);
  await check(true);
  const page = await browser.newPage({ offline: true });
  await page.addInitScript(() => {
    const get = HTMLCanvasElement.prototype.getContext;
    HTMLCanvasElement.prototype.getContext = function(type, ...args) {
      return type === 'webgl2' ? null : get.call(this, type, ...args);
    };
  });
  await page.goto(entry.href);
  await page.waitForSelector('#tile:visible', { timeout: 5000 });
  assert(await page.isDisabled('#model'));
  assert.deepEqual(errors, []);
  console.log('No external requests, 2D fallback OK');
} finally {
  server.close();
  await browser.close();
}
