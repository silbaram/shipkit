import { createViewer } from './viewer.js';

const $ = id => document.getElementById(id);
const data = JSON.parse($('data').textContent);
$('data').remove();

const labels = {
  download: ['Get Shipkit', '다운로드'],
  model: ['3D model', '3D 모델'], sprites: ['2D sprites', '2D 시트'], mode: ['View', '보기'],
  fleet: ['Fleet', '함대'], details: ['Ship details', '함선 정보'],
  drag: ['Drag to orbit · Scroll to zoom', '드래그로 회전 · 스크롤로 확대'],
  note: ['Sample ships only. Create and export your own in Shipkit for desktop.',
         '샘플 함선 체험용입니다. 직접 생성하고 내보내려면 데스크톱용 Shipkit을 사용하세요.'],
  rotate: ['Auto rotate', '자동 회전'], orbit: ['3D ship. Use arrow keys to rotate.', '방향키로 3D 함선 회전'],
  out: ['Zoom out', '축소'], in: ['Zoom in', '확대'], reset: ['Reset camera', '시점 초기화'],
  length: ['Length', '전장'], tris: ['Triangles', '삼각형 수'], seed: ['Seed', '시드'],
  top: ['Top', '상면'], oblique: ['Oblique', '사선'], isometric: ['Isometric', '아이소메트릭'],
  dimetric: ['2:1 Pixel isometric', '2:1 픽셀 아이소메트릭'], projection: ['Projection', '투영'],
  prev: ['Previous frame', '이전 칸'], next: ['Next frame', '다음 칸'], frame: ['Direction', '방향'],
  sheet: ['Full sheet', '전체 시트'], single: ['Single frame', '한 칸 보기'],
  fighter: ['Fighter', '전투기'], battleship: ['Battleship', '전함'], cruiser: ['Cruiser', '순양함'],
  carrier: ['Carrier', '항모'], freighter: ['Freighter', '화물선'], frigate: ['Frigate', '호위함'],
  destroyer: ['Destroyer', '구축함'], transport: ['Transport', '운송선'], miner: ['Miner', '채굴선'],
  corvette: ['Corvette', '코르벳'], engines: ['Engines', '엔진'],
  gallery: ['Ultra gallery', '울트라 갤러리'], focus: ['Expand view', '크게 보기'], exit: ['Exit expanded view', '원래 크기로'],
  previousShip: ['Previous ship', '이전 함선'], nextShip: ['Next ship', '다음 함선'],
  tour: ['Fleet tour', '함대 감상'], pause: ['Pause tour', '감상 정지'],
  previousImage: ['Previous image', '이전 사진'], nextImage: ['Next image', '다음 사진'],
  close: ['Close', '닫기'], credits: ['Credits & licenses', '출처 및 라이선스'],
  loading: ['Loading model…', '모델 불러오는 중…'],
  fallback: ['3D requires WebGL 2. Showing 2D sprites.', '3D에는 WebGL 2가 필요합니다. 2D 시트로 전환했습니다.'],
  lost: ['3D paused. Waiting for graphics to recover.', '그래픽 연결이 복구될 때까지 2D로 표시합니다.'],
  loadError: ['Model failed to load. Select 3D to retry.', '모델을 불러오지 못했습니다. 3D를 눌러 다시 시도하세요.'],
};
let korean = false;
const t = key => labels[key][Number(korean)];
const pad = n => String(n).padStart(2, '0');
const title = ship => ship.faction[0].toUpperCase() + ship.faction.slice(1);
const pressed = (button, on) => button.setAttribute('aria-pressed', String(on));
const ctx = canvas => canvas.getContext('2d');
const dialog = document.querySelector('dialog');
dialog.querySelector('pre').textContent = data.credits;
$('credits').onclick = () => { stopTour(); dialog.showModal(); };

const sceneNames = {
  corsair: ['Corsair · Main guns firing', '커세어 · 주포 사격'],
  sovereign: ['Sovereign · Ring engines', '소버린 · 고리 엔진'],
  vanguard: ['Vanguard · Split bow', '이지스 · 분리형 함수'],
  turret: ['Rail turrets', '레일 포탑'], engine: ['Engine nozzles', '엔진 노즐'],
  hangar: ['Flight deck and hangar', '비행 갑판과 격납고'], cockpit: ['Fighter cockpit', '전투기 조종석'],
  gatling: ['Gatling gun', '개틀링'], freighter: ['Cargo tanks', '화물 탱크'],
};
const scenes = Object.keys(data.gallery);
let sceneIndex = 0;
function reveal(delta) {
  sceneIndex = (sceneIndex + delta + scenes.length) % scenes.length;
  const key = scenes[sceneIndex];
  $('scene').src = data.gallery[key];
  $('caption').textContent = $('scene').alt = sceneNames[key][Number(korean)];
  $('scene-index').textContent = pad(sceneIndex + 1) + ' / ' + pad(scenes.length);
}
$('gallery').onclick = () => {
  stopTour();
  spin(false);
  reveal(0);
  $('showcase').showModal();
};
$('earlier').onclick = () => reveal(-1);
$('later').onclick = () => reveal(1);
$('showcase').onkeydown = e => {
  if (e.key === 'ArrowLeft') reveal(-1);
  if (e.key === 'ArrowRight') reveal(1);
};

let ship, viewer, mode3D = true, full = false, projection = 'isometric', heading = 0, request = 0;
const sheet = () => ship.views[projection];
const current = () => Math.round(heading * sheet().count) % sheet().count;
const fleet = $('fleet'), views = $('views'), tile = $('tile'), atlas = $('atlas');
let cachedView, cachedImage;

function picture(view) {
  if (view !== cachedView) {
    const img = new Image();
    img.src = view.png;
    cachedView = view;
    cachedImage = img;
    img.onload = () => {
      if (ship && view === sheet() && !mode3D) drawFrame();
    };
  }
  return cachedImage;
}

// Crop the original PNG grid. No interpolated rotations or mirrored frames.
function paint(canvas, view, i, trim = 0) {
  const image = picture(view);
  if (!image.naturalWidth) {
    ctx(canvas).clearRect(0, 0, canvas.width, canvas.height);
    return;
  }
  const { columns, cell } = view;
  const size = cell - 2 * trim;
  canvas.width = canvas.height = size;
  ctx(canvas).drawImage(image, i % columns * cell + trim, Math.floor(i / columns) * cell + trim,
                        size, size, 0, 0, size, size);
}

function drawFrame() {
  const view = sheet(), frame = current();
  $('index').value = pad(frame + 1) + ' / ' + pad(view.count);
  $('scrub').max = view.count - 1;
  $('scrub').value = frame;
  tile.hidden = full;
  atlas.hidden = !full;
  pressed($('sheet'), full);
  $('sheet').querySelector('span').textContent = t(full ? 'single' : 'sheet');
  for (const button of views.children) pressed(button, button.dataset.text === projection);
  if (!full) {
    paint(tile, view, frame);
    return;
  }
  if (atlas.childElementCount !== view.count) {
    atlas.replaceChildren();
    for (let i = 0; i < view.count; i++) {
      const button = document.createElement('button');
      button.append(document.createElement('canvas'));
      button.onclick = () => { full = false; seek(i); tile.focus({ preventScroll: true }); };
      atlas.append(button);
    }
  }
  const cols = matchMedia('(max-width:740px)').matches ? 6 : view.columns;
  const rows = Math.ceil(view.count / cols);
  atlas.style.gridTemplateRows = 'repeat(' + rows + ',minmax(0,1fr))';
  [...atlas.children].forEach((button, i) => {
    button.setAttribute('aria-label', t('frame') + ' ' + (i + 1));
    pressed(button, i === frame);
    paint(button.firstChild, view, i);
  });
}

function seek(i) {
  const n = sheet().count;
  heading = ((i % n + n) % n) / n;
  drawFrame();
}

function spin(on) {
  viewer?.spin(on);
  pressed($('turn'), on);
}

// Schedule from a completed load so a slow decode never skips the next ship.
let touring = false, timer;
function tourState(on) {
  touring = on;
  const button = $('tour');
  const label = button.querySelector('span');
  label.dataset.text = on ? 'pause' : 'tour';
  label.textContent = t(label.dataset.text);
  button.querySelector('use').setAttribute('href', on ? '#pause' : '#play');
  pressed(button, on);
}
function stopTour() {
  if (!touring) return;
  clearTimeout(timer);
  tourState(false);
  spin(false);
}
function continueTour() {
  spin(true);
  timer = setTimeout(() => step(1, true), 6000);
}
$('tour').onclick = () => {
  if (touring) return stopTour();
  tourState(true);
  continueTour();
};
document.addEventListener('visibilitychange', () => { if (document.hidden) stopTour(); });

let reason, resume3D = false;
function showStatus(key) {
  reason = key;
  $('tour').disabled = Boolean(key) && !touring;
  $('model').disabled = key === 'lost' || key === 'fallback';
  $('model').title = $('model').disabled ? t(key) : '';
  $('message').hidden = !key;
  $('message').textContent = key ? t(key) : '';
  $('message').classList.toggle('fallback', Boolean(key) && key !== 'loading');
}

function startViewer() {
  const canvas = $('orbit');
  const instance = createViewer(canvas, data.textures, () => { stopTour(); spin(false); });
  // Register after Three so its renderer is ready before we draw again.
  canvas.addEventListener('webglcontextlost', event => {
    event.preventDefault();
    resume3D = mode3D;
    showStatus('lost');
    setMode(false);
  });
  canvas.addEventListener('webglcontextrestored', () => {
    showStatus(null);
    if (resume3D) setMode(true);
  });
  return instance;
}

async function display() {
  const id = ++request;
  $('name').textContent = title(ship);
  $('serial').textContent = ship.number;
  $('engines').textContent = pad(ship.engines);
  $('position').textContent = pad(data.ships.indexOf(ship) + 1);
  document.body.dataset.faction = ship.faction;
  $('role').textContent = t(ship.role);
  $('length').textContent = ship.length + ' m';
  $('triangles').textContent = ship.triangles.toLocaleString('en-US');
  $('seed').textContent = ship.seed;
  [...fleet.children].forEach((button, i) => pressed(button, data.ships[i] === ship));
  spin(false);
  if (!$('model').disabled) showStatus(null);
  if (!mode3D) return drawFrame();
  showStatus('loading');
  $('orbit').style.visibility = 'hidden';
  try {
    viewer ??= startViewer();
    const root = await viewer.get(ship);
    if (id !== request) return;
    viewer.show(root, touring, data.ships.indexOf(ship) % 2 === 1);
    $('orbit').style.visibility = 'visible';
    showStatus(null);
    if (touring) continueTour();
  } catch (error) {
    if (id !== request) return;
    console.warn('Shipkit 3D preview:', error);
    setMode(false);
    showStatus(viewer ? 'loadError' : 'fallback');
  }
}

function setMode(on) {
  stopTour();
  if (!on) expand(false);
  mode3D = on;
  document.body.classList.toggle('sheets', !on);
  pressed($('model'), on);
  pressed($('sprites'), !on);
  $('camera').hidden = $('orbit').hidden = !on;
  $('frames').hidden = $('sprite').hidden = on;
  display();
}

function translate() {
  document.documentElement.lang = korean ? 'ko' : 'en';
  $('lang').querySelector('span').textContent = korean ? 'English' : '한국어';
  document.querySelectorAll('[data-text]').forEach(el => { el.textContent = t(el.dataset.text); });
  document.querySelectorAll('[data-label]').forEach(el => {
    const text = t(el.dataset.label);
    el.setAttribute('aria-label', text);
    if (el.tagName === 'BUTTON') el.title = text;
  });
  $('role').textContent = t(ship.role);
  showStatus(reason);
  if (!mode3D) drawFrame();
}

for (const item of data.ships) {
  const button = document.createElement('button');
  button.innerHTML = '<img alt=""><span><strong></strong><small></small></span>';
  button.querySelector('strong').textContent = title(item);
  button.querySelector('small').dataset.text = item.role;
  button.dataset.faction = item.faction;
  button.onclick = () => select(item);
  button.firstChild.src = item.thumb;
  fleet.append(button);
}
function select(item, automatic = false) {
  if (!automatic) stopTour();
  ship = item;
  display();
  const button = fleet.children[data.ships.indexOf(ship)];
  const x = button.offsetLeft - (fleet.clientWidth - button.offsetWidth) / 2;
  fleet.scrollTo({ left: x, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' });
}
function step(delta, automatic = false) {
  const count = data.ships.length;
  select(data.ships[(data.ships.indexOf(ship) + count + delta) % count], automatic);
}
$('back').onclick = () => step(-1);
$('forward').onclick = () => step(1);
function expand(on) {
  document.body.classList.toggle('expanded', on);
  const button = $('focus');
  pressed(button, on);
  button.querySelector('use').setAttribute('href', on ? '#collapse' : '#expand');
  button.dataset.label = on ? 'exit' : 'focus';
  button.setAttribute('aria-label', button.title = t(button.dataset.label));
}
$('focus').onclick = () => expand(!document.body.classList.contains('expanded'));
document.addEventListener('keydown', e => {
  if (document.querySelector('dialog[open]')) return;
  if (e.key === 'Escape') { stopTour(); expand(false); }
  if (e.target.closest('#fleet') && ['ArrowLeft', 'ArrowRight'].includes(e.key)) {
    e.preventDefault();
    step(e.key === 'ArrowLeft' ? -1 : 1);
    fleet.children[data.ships.indexOf(ship)].focus({ preventScroll: true });
  }
});
$('total').textContent = pad(data.ships.length);
ship = data.ships[0];
for (const key of Object.keys(ship.views)) {
  const button = document.createElement('button');
  button.dataset.text = key;
  button.onclick = () => { projection = key; drawFrame(); };
  views.append(button);
}
$('lang').onclick = () => { korean = !korean; translate(); };
$('model').onclick = () => { if (!mode3D) setMode(true); };
$('sprites').onclick = () => { resume3D = false; if (mode3D) setMode(false); };
$('scrub').oninput = event => seek(Number(event.target.value));
$('left').onclick = () => seek(current() - 1);
$('right').onclick = () => seek(current() + 1);
$('sheet').onclick = () => { full = !full; drawFrame(); };
$('reset').onclick = () => { stopTour(); spin(false); viewer?.resize(true); };
$('turn').onclick = () => touring ? stopTour() : spin($('turn').getAttribute('aria-pressed') !== 'true');
$('in').onclick = () => { stopTour(); viewer?.zoom(.8); };
$('out').onclick = () => { stopTour(); viewer?.zoom(1.25); };

let drag;
tile.onpointerdown = e => {
  tile.setPointerCapture(e.pointerId);
  drag = { x: e.clientX, frame: current() };
};
tile.onpointermove = e => {
  if (drag && tile.hasPointerCapture(e.pointerId)) seek(drag.frame + Math.round((e.clientX - drag.x) / 12));
};
tile.onlostpointercapture = () => { drag = null; };
tile.onkeydown = e => {
  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    e.preventDefault();
    seek(current() + (e.key === 'ArrowLeft' ? -1 : 1));
  }
};
$('orbit').onkeydown = e => {
  const delta = { ArrowLeft: [-.15, 0], ArrowRight: [.15, 0], ArrowUp: [0, -.15], ArrowDown: [0, .15] }[e.key];
  if (delta) {
    e.preventDefault();
    stopTour();
    spin(false);
    viewer?.rotate(...delta);
  }
};

new ResizeObserver(() => {
  if (mode3D) viewer?.resize();
  else drawFrame();
}).observe($('space'));
translate();
display();
