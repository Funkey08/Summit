// Summit full-tab app, a field notebook: today's entry (the plan), the trail
// map one page back, the sketchbook for custom mountains, the logbook and the
// rules of the trail (what is blocked). The climb and the summit are the live
// scene with a paper card clipped to it.
import '../lib/core.js';
import { createScene } from '../lib/scene.js';
import { generateMountain, defaultParams, randomParams, SHAPES, LANDSCAPES, SUMMIT_TIMES } from '../lib/procedural.js';
import { getState, send, onStateChange, loadCatalog, loadMountain, resolveMountain, startClimb } from '../lib/app-state.js';
import { holdButton, h, fmt, DURATIONS } from '../lib/ui.js';

const C = globalThis.SummitCore;
const $ = (id) => document.getElementById(id);
const BOOK_VIEWS = ['plan', 'map', 'custom', 'logbook', 'settings'];
const VIEWS = BOOK_VIEWS.concat(['climb', 'summit']);

let state = null;
let catalog = [];
const ui = {
  scenes: {},
  plan: Object.assign({ minutes: 45, id: null, task: '' }, loadJSON('summit.plan', {})),
  custom: loadJSON('summit.custom', null),
  view: null,
  idleTimer: 0,
};

function loadJSON(key, fallback) {
  try { const v = JSON.parse(localStorage.getItem(key)); return v == null ? fallback : v; } catch (e) { return fallback; }
}
function saveJSON(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* private mode */ }
}
const savePlan = () => saveJSON('summit.plan', ui.plan);

/** One scene per slot, reused across peaks. */
function sceneIn(key, container, mountain, progress, opts) {
  const s = ui.scenes[key];
  if (s && s.mountain === mountain) { s.setProgress(progress); return s; }
  if (s) { s.setMountain(mountain, progress); return s; }
  ui.scenes[key] = createScene(container, Object.assign({ mountain, progress }, opts || {}));
  return ui.scenes[key];
}

/** The chosen peak if it belongs to the chosen time, else that time's first peak. */
const entryFor = (id) => {
  const inCat = C.peaksForDuration(catalog, ui.plan.minutes);
  return inCat.find((m) => m.id === id) || inCat[0] || catalog.find((m) => m.id === id) || catalog[0];
};
const flagged = (m) => h('span', { class: 'flag', role: 'img', 'aria-label': m.country }, C.flagEmoji(m.countryCode));
const blockedSummary = () => {
  const names = new Map();
  for (const g of C.SITE_GROUPS) for (const [d, n] of g.sites) names.set(d, n);
  const bl = (state.blocklist || []).map((d) => names.get(d) || d);
  if (!bl.length) return 'Nothing is on your rules list yet';
  if (bl.length <= 3) return bl.join(', ');
  return bl.slice(0, 2).join(', ') + ' and ' + (bl.length - 2) + ' more';
};

// ---------------- routing ----------------
function routeOf() {
  const r = (location.hash || '#climb').slice(1);
  if (r === 'map' || r === 'custom' || r === 'logbook' || r === 'settings') return r;
  if (state.session) return 'climb';
  if (state.celebrate) return 'summit';
  return 'plan';
}

function show(view) {
  const prev = ui.view;
  ui.view = view;
  for (const v of VIEWS) $('view-' + v).hidden = v !== view;
  const scene = view === 'climb' || view === 'summit';
  document.body.classList.toggle('on-scene', scene);
  document.body.dataset.view = view;
  $('book').classList.toggle('is-bare', view === 'logbook');
  const tab = view === 'plan' ? 'climb' : view;
  document.querySelectorAll('.tabs a, .mini-tabs a').forEach((a) => a.classList.toggle('is-active', a.dataset.tab === tab));
  // page turns: the map is one page back from today's entry
  const el = $('view-' + view);
  el.classList.remove('turn-back', 'turn-fwd');
  if (prev && prev !== view && BOOK_VIEWS.includes(view) && BOOK_VIEWS.includes(prev)) {
    void el.offsetWidth;
    el.classList.add(BOOK_VIEWS.indexOf(view) < BOOK_VIEWS.indexOf(prev) ? 'turn-back' : 'turn-fwd');
  }
}

async function render() {
  const view = routeOf();
  show(view);
  renderStatus(view);
  if (view === 'plan') await showPlan();
  else if (view === 'map') await showMap();
  else if (view === 'climb') await showClimb();
  else if (view === 'summit') await showSummit();
  else if (view === 'custom') await showCustom();
  else if (view === 'logbook') await showLogbook();
  else showSettings();
}

function renderStatus(view) {
  const el = $('status');
  el.textContent = '';
  if (state.session && view !== 'climb') {
    const left = C.remainingMs(state.session, Date.now());
    const name = (state.session.mountain && state.session.mountain.name) || 'your peak';
    el.appendChild(h('a', { href: '#climb' }, 'Climbing ' + name + ' · ' + fmt.remaining(left) + ' left'));
  }
}

// ---------------- today's entry ----------------
function buildPlan() {
  ui.planBuilt = true;
  const durs = $('plan-durations');
  for (const d of DURATIONS) {
    durs.appendChild(h('button', { type: 'button', role: 'radio', 'data-min': d, onclick: () => chooseMinutes(d) }, String(d)));
  }
  durs.appendChild(h('span', { class: 'unit', 'aria-hidden': 'true' }, 'min'));
  const task = $('plan-task');
  task.value = ui.plan.task || '';
  task.addEventListener('input', () => { ui.plan.task = task.value; savePlan(); });
  task.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); $('plan-begin').focus(); } });
  $('plan-begin').addEventListener('click', beginPlanned);
  const d = new Date();
  $('plan-date').textContent = d.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
}

function chooseMinutes(min) {
  ui.plan.minutes = min;
  const inCat = C.peaksForDuration(catalog, min);
  if (!inCat.find((m) => m.id === ui.plan.id)) ui.plan.id = inCat[0] ? inCat[0].id : null;
  savePlan();
  render();
}
/** Choosing a peak never changes the time: every listed peak already fits it. */
function choosePeak(id) {
  if (!catalog.find((m) => m.id === id)) return;
  ui.plan.id = id;
  savePlan();
  render();
}

async function showPlan() {
  if (!ui.planBuilt) buildPlan();
  const entry = entryFor(ui.plan.id);
  if (!entry) return;
  ui.plan.id = entry.id;
  document.querySelectorAll('#plan-durations button').forEach((b) => b.setAttribute('aria-checked', String(Number(b.dataset.min) === ui.plan.minutes)));
  const inCat = C.peaksForDuration(catalog, ui.plan.minutes);
  $('plan-fits-label').textContent = inCat.length + ' climbs of ' + ui.plan.minutes + ' minutes';
  const ul = $('plan-fits');
  ul.textContent = '';
  for (const m of inCat) {
    ul.appendChild(h('li', null, h('button', { type: 'button', 'aria-pressed': String(m.id === entry.id), onclick: () => choosePeak(m.id) },
      h('span', { class: 'box', 'aria-hidden': 'true' }), flagged(m), m.name, h('small', null, fmt.m(m.elevation) + ' m'))));
  }
  const m = await resolveMountain(entry);
  if (ui.view !== 'plan') return;
  ui.planMountain = m;
  const clock = m.trail.clock;
  const start = m.trail.points[0][2];
  $('plan-caption').textContent = m.name + ', from ' + (m.view && m.view.name ? m.view.name : 'the valley');
  $('plan-name').replaceChildren(flagged(m), document.createTextNode(m.name));
  $('plan-sub').textContent = [m.country, m.trail.name, m.minutes + ' minutes of focus'].filter(Boolean).join(' · ');
  const stats = [[fmt.m(m.elevation) + ' m', 'Summit'], ['+' + fmt.m(m.elevation - start) + ' m', 'Climb'], [fmt.clock(clock[0][1]), 'Set off'], [fmt.clock(clock[clock.length - 1][1]), 'Summit at']];
  $('plan-stats').replaceChildren(...stats.map(([v, l]) => h('div', null, h('b', null, v), h('span', { class: 'lab' }, l))));
  $('plan-profile').innerHTML = profileSVG(m);
  const stops = $('plan-stops');
  stops.textContent = '';
  const camps = (m.trail.camps || []).slice(0, 6);
  for (const c of camps) {
    stops.appendChild(h('li', null, h('time', null, fmt.clock(C.clockHourAt(clock, c.t))), h('span', null, c.name), h('em', null, fmt.m(c.elevation) + ' m')));
  }
  stops.appendChild(h('li', null, h('time', null, fmt.clock(clock[clock.length - 1][1])), h('span', null, 'The summit'), h('em', null, fmt.m(m.elevation) + ' m')));
  $('plan-begin').disabled = false;
  $('plan-begin').textContent = 'Begin the climb';
  const note = $('plan-note');
  note.textContent = '';
  note.append(blockedSummary() + ' will be unreachable until the summit. ', h('a', { href: '#settings' }, 'Change the rules'));
  $('plan-stamp').textContent = 'On the trail · ' + new Date().toLocaleDateString('en-GB', { day: 'numeric', month: 'short' }).toUpperCase();
  sceneIn('plan', $('plan-scene'), m, 0.97, { label: true });
}

async function beginPlanned() {
  const m = ui.planMountain;
  if (!m || state.session) return;
  $('plan-begin').disabled = true;
  const r = await startClimb(m, m.minutes, ui.plan.task);
  if (r && r.ok) {
    $('plan-stamp').classList.add('is-stamped');
    await new Promise((res) => setTimeout(res, matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 650));
    $('plan-stamp').classList.remove('is-stamped');
    location.hash = '#climb';
    await refresh();
  } else {
    $('plan-begin').disabled = false;
  }
}

/** The real trail's elevation, as a pencil sketch with the camps marked. */
function profileSVG(m) {
  const pts = m.trail.points;
  const els = pts.map((p) => p[2]);
  const lo = Math.min(...els);
  const hi = Math.max(...els);
  const W = 300;
  const H = 70;
  const y = (e) => H - 4 - ((e - lo) / Math.max(1, hi - lo)) * (H - 10);
  const d = pts.map((p, i) => (i ? 'L' : 'M') + (p[4] * W).toFixed(1) + ',' + y(p[2]).toFixed(1)).join('');
  const camps = (m.trail.camps || []).map((c) => '<circle class="camp" cx="' + (c.t * W).toFixed(1) + '" cy="' + y(c.elevation).toFixed(1) + '" r="2.2"/>').join('');
  return '<svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none"><path class="fill" d="' + d + 'L' + W + ',' + H + 'L0,' + H + 'Z"/><path class="line" d="' + d + '"/>' + camps + '</svg>';
}

// ---------------- the trail map ----------------
let worldPromise = null;
function loadWorld() {
  if (!worldPromise) worldPromise = fetch(new URL('../data/world-dots.json', import.meta.url)).then((r) => r.json());
  return worldPromise;
}

async function buildMap() {
  ui.mapBuilt = true;
  const world = await loadWorld();
  const step = world.step;
  let land = '';
  world.rows.forEach((row, i) => {
    const lat = world.latMax - i * step;
    if (lat < -58) return;
    for (let j = 0; j < row.length; j++) {
      if (row[j] !== '1') continue;
      const lon = world.lonMin + j * step;
      land += '<rect x="' + (lon + 180 - step * 0.34).toFixed(1) + '" y="' + (90 - lat - step * 0.34).toFixed(1) + '" width="' + (step * 0.68).toFixed(2) + '" height="' + (step * 0.68).toFixed(2) + '"/>';
    }
  });
  let grat = '';
  for (let lon = -150; lon <= 150; lon += 30) grat += '<path d="M' + (lon + 180) + ',14 V150"/>';
  for (let lat = 60; lat >= -45; lat -= 30) grat += '<path d="M0,' + (90 - lat) + ' H360"/>';
  $('map-world').innerHTML = '<svg viewBox="24 16 306 128" role="group" aria-label="World map of mountains"><g class="grat">' + grat + '</g><g class="land">' + land + '</g><g class="pks" id="map-pks"></g></svg>';
  $('map-pks').addEventListener('click', (e) => { const g = e.target.closest('.pk'); if (g) selectOnMap(g.dataset.id); });
  $('map-pks').addEventListener('keydown', (e) => { const g = e.target.closest('.pk'); if (g && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); selectOnMap(g.dataset.id); } });
  const bar = $('map-bar');
  const ticks = $('map-ticks');
  for (const d of DURATIONS) {
    bar.appendChild(h('button', { type: 'button', role: 'radio', 'data-min': d, 'aria-label': d + ' minutes', onclick: () => {
      ui.plan.minutes = d;
      const inCat = C.peaksForDuration(catalog, d);
      if (!inCat.find((m) => m.id === ui.plan.id)) ui.plan.id = inCat[0] ? inCat[0].id : null;
      savePlan(); showMap();
    } }));
    ticks.appendChild(h('span', { 'data-min': d }, String(d)));
  }
}

/** On the map every peak is shown; picking one from another time switches the time bar to it. */
function selectOnMap(id) {
  const e = catalog.find((m) => m.id === id);
  if (!e) return;
  ui.plan.id = id;
  ui.plan.minutes = e.minutes;
  savePlan();
  showMap();
}

async function showMap() {
  if (!ui.mapBuilt) await buildMap();
  const sel = entryFor(ui.plan.id);
  if (!sel) return;
  const order = catalog.slice().sort((a, b) => (a.id === sel.id) - (b.id === sel.id));
  $('map-pks').innerHTML = order.map((m) => {
    const x = m.lon + 180;
    const y = 90 - m.lat;
    const isSel = m.id === sel.id;
    const fit = m.minutes === ui.plan.minutes;
    const s = isSel ? 3.6 : 2.3;
    const fill = isSel ? '#ff6b3d' : fit ? '#2b2f3a' : '#f8f1e4';
    const left = x > 250 || (m.lon < -100 && !isSel);
    const tx = left ? x - s - 1.6 : x + s + 1.6;
    const name = m.name.replace(/^(Mt\.|Mount) /, '');
    const label = fit ? esc(name) + (isSel ? ' · ' + fmt.m(m.elevation) + ' m' : '') : '';
    return '<g class="pk' + (isSel ? ' sel' : '') + '" data-id="' + m.id + '" tabindex="0" role="button" aria-pressed="' + isSel + '" aria-label="' + esc(m.name) + ', ' + m.minutes + ' minutes">' +
      '<path d="M' + (x - s) + ',' + (y + s * 0.7) + ' L' + x + ',' + (y - s) + ' L' + (x + s) + ',' + (y + s * 0.7) + ' Z" fill="' + fill + '"/>' +
      '<text x="' + tx + '" y="' + (y + 1.4) + '" text-anchor="' + (left ? 'end' : 'start') + '">' + label + '</text></g>';
  }).join('');
  document.querySelectorAll('#map-bar button').forEach((b) => b.setAttribute('aria-checked', String(Number(b.dataset.min) === ui.plan.minutes)));
  document.querySelectorAll('#map-ticks span').forEach((s) => s.classList.toggle('on', Number(s.dataset.min) === ui.plan.minutes));
  const near = C.peaksForDuration(catalog, ui.plan.minutes).length;
  $('map-note').textContent = ui.plan.minutes + ' minutes: ' + near + ' climbs on ' + new Set(C.peaksForDuration(catalog, ui.plan.minutes).map((m) => m.region)).size + ' continents.';
  const m = await resolveMountain(sel);
  if (ui.view !== 'map') return;
  const start = m.trail.points[0][2];
  const clock = m.trail.clock;
  $('map-peak').replaceChildren(flagged(m), document.createTextNode(m.name + ', ' + m.country));
  $('map-alt').textContent = fmt.m(m.elevation) + ' m';
  $('map-gain').textContent = '+' + fmt.m(m.elevation - start) + ' m';
  $('map-trail').textContent = m.trail.name;
  $('map-time').textContent = m.minutes + ' min of focus';
  $('map-local').textContent = fmt.clock(clock[0][1]) + ' to ' + fmt.clock(clock[clock.length - 1][1]);
  $('map-go').textContent = state.session ? 'Back to the climb ›' : 'Plan this climb ›';
  $('map-profile').innerHTML = profileSVG(m);
  sceneIn('map', $('map-scene'), m, 0.97, { mode: 'compact' });
}

const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));

// ---------------- climb ----------------
async function showClimb() {
  const s = state.session;
  if (!s) return;
  const ref = s.mountain && s.mountain.id ? s.mountain : { id: 'unknown', name: 'Your climb' };
  if (!ui.climbMountain || ui.climbMountain.id !== ref.id) ui.climbMountain = await resolveMountain(ref);
  sceneIn('climb', $('climb-scene'), ui.climbMountain, C.progressAt(s, Date.now()));
  $('climb-route').textContent = (ref.name || ui.climbMountain.name || 'Your climb') + ' · ' + ((ui.climbMountain.trail && ui.climbMountain.trail.name) || '');
  $('climb-task').textContent = s.task || '';
  $('climb-summit').textContent = fmt.m(ui.climbMountain.elevation) + ' m';
  $('climb-blocked').textContent = blockedSummary() + ' stay blocked until the summit.';
  tickClimb();
}

function tickClimb() {
  const s = state && state.session;
  const scene = ui.scenes.climb;
  if (!s || !scene || ui.view !== 'climb') return;
  const now = Date.now();
  const p = C.progressAt(s, now);
  const st = scene.setProgress(p);
  ui.climbState = st;
  $('climb-alt').textContent = fmt.m(st.elevation);
  $('climb-left').textContent = fmt.remaining(C.remainingMs(s, now));
  $('climb-clock').textContent = st.clock;
  $('climb-camp').textContent = st.nextCamp ? 'Next: ' + st.nextCamp.name + ', ' + fmt.m(st.nextCamp.elevation) + ' m' : 'The final push to the summit';
  if (p >= 1 && !ui.finishing) {
    ui.finishing = true;
    send('getState').then(refresh).finally(() => { ui.finishing = false; });
  }
}

// ---------------- summit ----------------
async function showSummit() {
  const entry = state.logbook.find((e) => e.id === state.celebrate) || state.logbook[0];
  if (!entry) { location.hash = '#climb'; return; }
  let ref = { id: entry.mountainId, name: entry.name, elevation: entry.elevation, minutes: entry.minutes };
  if (entry.custom) {
    const saved = (state.customMountains || []).find((c) => c.id === entry.mountainId);
    ref = saved ? { id: saved.id, custom: true, params: saved.params } : { id: entry.mountainId, custom: true, params: { name: entry.name, height: entry.elevation, minutes: entry.minutes } };
  }
  const m = await resolveMountain(ref);
  const scene = sceneIn('summit', $('summit-scene'), m, 1);
  scene.celebrate();
  $('summit-where').textContent = [entry.country, fmt.m(entry.elevation) + ' m'].filter(Boolean).join(' · ');
  $('summit-title').textContent = entry.name + '.';
  $('summit-task').textContent = entry.task || '';
  $('summit-text').textContent = 'You reached the top' + (entry.gameTime ? ' at ' + entry.gameTime + ' local time' : '') + ', after ' + fmt.min(entry.minutes) + ' of focus. The climb is stamped in your logbook.';
  try {
    const { stampSVG } = await import('../lib/stamps.js');
    $('summit-stamp').innerHTML = stampSVG(entry, { size: 170 });
  } catch (e) {
    $('summit-stamp').textContent = '';
  }
}

// ---------------- sketch (custom) ----------------
function customParams() {
  if (!ui.custom) ui.custom = Object.assign(defaultParams(Math.floor(Math.random() * 1e6)), { id: 'custom-' + Date.now().toString(36) });
  return ui.custom;
}

async function showCustom() {
  const p = customParams();
  const form = $('custom-form');
  if (!ui.customBuilt) {
    ui.customBuilt = true;
    const segs = { shape: SHAPES, biome: LANDSCAPES, summitAt: SUMMIT_TIMES };
    for (const name in segs) {
      const box = form.querySelector('.circle-choice[data-name="' + name + '"]');
      for (const o of segs[name]) {
        box.appendChild(h('button', { type: 'button', 'data-value': o.id, 'aria-pressed': 'false', onclick: () => { ui.custom[name] = o.id; updateCustom(); } }, o.label));
      }
    }
    form.addEventListener('input', (e) => {
      const t = e.target;
      if (t.name === 'name') ui.custom.name = t.value;
      if (t.name === 'minutes') ui.custom.minutes = Math.max(1, Math.min(600, Number(t.value) || 1));
      if (t.name === 'height') ui.custom.height = Number(t.value);
      if (t.name === 'water') ui.custom.water = t.checked;
      if (t.name === 'village') ui.custom.village = t.checked;
      updateCustom(t.name === 'name' || t.name === 'minutes');
    });
    $('custom-reroll').addEventListener('click', () => { ui.custom.seed = Math.floor(Math.random() * 1e6); updateCustom(); });
    $('custom-surprise').addEventListener('click', () => {
      // a brand-new mountain (new id too, so saving it never overwrites the last one)
      ui.custom = Object.assign(randomParams(Math.floor(Math.random() * 1e9), { minutes: ui.custom.minutes }),
        { id: 'custom-' + Date.now().toString(36) });
      showCustom();
    });
    $('custom-scrub').addEventListener('input', scrubCustom);
    const save = async () => {
      const m = generateMountain(ui.custom);
      await send('saveCustom', { mountain: { id: ui.custom.id, name: m.name, minutes: m.minutes, elevation: m.elevation, params: ui.custom } });
      return m;
    };
    $('custom-save').addEventListener('click', async () => {
      await save();
      $('custom-save').textContent = 'Saved';
      setTimeout(() => { $('custom-save').textContent = 'Save it'; }, 1400);
      await refresh();
    });
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (state.session) { location.hash = '#climb'; return; }
      const m = await save();
      const r = await startClimb(m, m.minutes, ui.plan.task);
      if (r && r.ok) { location.hash = '#climb'; await refresh(); }
    });
  }
  form.elements.name.value = p.name;
  form.elements.minutes.value = p.minutes;
  form.elements.height.value = p.height;
  form.elements.water.checked = !!p.water;
  form.elements.village.checked = !!p.village;
  $('custom-begin').textContent = state.session ? 'Climb in progress' : 'Begin the climb';
  renderSaved();
  updateCustom();
}

function updateCustom(textOnly) {
  const p = ui.custom;
  saveJSON('summit.custom', p);
  $('custom-form').querySelectorAll('.circle-choice').forEach((box) => {
    box.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.value === p[box.dataset.name])));
  });
  $('custom-height-out').textContent = fmt.m(p.height) + ' m';
  const m = generateMountain(p);
  const clock = m.trail.clock;
  $('custom-times').textContent = m.name + ': ' + fmt.min(m.minutes) + ', set off at ' + fmt.clock(clock[0][1]) + ' and reach the top at ' + fmt.clock(clock[1][1]) + '.';
  if (textOnly && ui.scenes.custom) return;
  if (!ui.scenes.custom) { sceneIn('custom', $('custom-scene'), m, Number($('custom-scrub').value) / 1000); scrubCustom(); return; }
  cancelAnimationFrame(ui.customRaf);
  ui.customRaf = requestAnimationFrame(() => {
    sceneIn('custom', $('custom-scene'), m, Number($('custom-scrub').value) / 1000);
    scrubCustom();
  });
}

function scrubCustom() {
  const scene = ui.scenes.custom;
  if (!scene) return;
  const st = scene.setProgress(Number($('custom-scrub').value) / 1000);
  $('custom-scrub-clock').textContent = st.clock;
}

function renderSaved() {
  const box = $('custom-saved');
  box.textContent = '';
  const list = state.customMountains || [];
  if (!list.length) return;
  box.appendChild(h('h3', { class: 'lab' }, 'Your mountains'));
  box.appendChild(h('ul', null, list.map((c) => h('li', null,
    h('b', null, c.name),
    h('span', null, fmt.min(c.minutes) + ' · ' + fmt.m(c.elevation) + ' m'),
    h('span', { class: 'row' },
      h('button', { type: 'button', class: 'pencil-btn', onclick: () => { ui.custom = Object.assign({}, c.params, { id: c.id }); showCustom(); } }, 'Edit'),
      h('button', { type: 'button', class: 'pencil-btn', onclick: async () => { await send('deleteCustom', { id: c.id }); await refresh(); } }, 'Delete'))))));
}

// ---------------- logbook ----------------
async function showLogbook() {
  const root = $('logbook-root');
  try {
    const mod = await import('../lib/logbook.js');
    if (!ui.logbook) ui.logbook = mod.renderLogbook(root, { entries: state.logbook });
    else ui.logbook.update(state.logbook);
  } catch (e) {
    root.textContent = '';
    root.appendChild(h('ul', null, state.logbook.map((x) => h('li', null, x.name + ' · ' + x.status))));
  }
}

// ---------------- rules (settings) ----------------
function setBlocked(domains, on) {
  // The background applies the delta (add/remove) to the stored list, so two
  // pages editing at once never overwrite each other; the full list is kept
  // for the mock in app-state.js, which only reads `blocklist`.
  let next = state.blocklist.slice();
  if (on) for (const d of domains) { if (!next.includes(d)) next.push(d); }
  else next = next.filter((d) => !domains.includes(d));
  const delta = on ? { add: domains.slice() } : { remove: domains.slice() };
  return send('setBlocklist', Object.assign({ blocklist: next }, delta)).then(refresh);
}

function showSettings() {
  const locked = !!state.session;
  const bl = new Set(state.blocklist);
  $('settings-lock').textContent = locked
    ? 'You are on the trail: you can add rules now, and take them away at the summit.'
    : 'Everything ticked is unreachable while you climb.';
  $('site-groups').textContent = '';
  $('site-groups-2').textContent = '';
  C.SITE_GROUPS.forEach((g, gi) => {
    const groups = $(gi < 2 ? 'site-groups' : 'site-groups-2');
    const domains = g.sites.map((s) => s[0]);
    const on = domains.filter((d) => bl.has(d)).length;
    const all = on === domains.length;
    const head = h('label', { class: all ? 'is-on' : '' },
      h('input', { type: 'checkbox', class: 'sr', checked: all, disabled: locked && on > 0, onchange: (e) => setBlocked(domains, e.target.checked) }),
      h('span', { class: 'box', 'aria-hidden': 'true' }), g.label, h('small', null, on + ' of ' + domains.length));
    const sites = h('div', { class: 'sites' }, g.sites.map(([d, name]) => {
      const isOn = bl.has(d);
      return h('label', { class: (isOn ? 'is-on' : '') + (locked && isOn ? ' is-locked' : ''), title: d },
        h('input', { type: 'checkbox', class: 'sr', checked: isOn, disabled: locked && isOn, onchange: (e) => setBlocked([d], e.target.checked) }),
        h('span', { class: 'box', 'aria-hidden': 'true' }), name);
    }));
    groups.appendChild(h('div', { class: 'site-group checklist' }, head, sites));
  });
  const known = new Set([].concat(...C.SITE_GROUPS.map((g) => g.sites.map((s) => s[0]))));
  const own = state.blocklist.filter((d) => !known.has(d));
  const ul = $('own-sites');
  ul.textContent = '';
  for (const d of own) {
    ul.appendChild(h('li', null, h('label', { class: 'is-on' }, h('span', { class: 'box', 'aria-hidden': 'true' }), d,
      locked ? h('span', { class: 'lock-badge' }, 'Locked until the summit')
        : h('button', { type: 'button', class: 'remove', onclick: () => setBlocked([d], false) }, 'Remove'))));
  }
  if (!own.length) ul.appendChild(h('li', { class: 'pencil-note' }, 'None yet.'));
  $('opt-open-tab').checked = !!state.settings.openTabOnSummit;
  if (!ui.settingsBuilt) {
    ui.settingsBuilt = true;
    $('add-site').addEventListener('submit', async (e) => {
      e.preventDefault();
      const input = e.target.elements.site;
      const d = C.normalizeDomain(input.value);
      $('add-site-error').textContent = d ? '' : 'That does not look like a website address.';
      if (!d) return;
      input.value = '';
      await setBlocked([d], true);
    });
    $('opt-open-tab').addEventListener('change', (e) => send('setSettings', { settings: { openTabOnSummit: e.target.checked } }));
    renderCredits();
  }
}

async function renderCredits() {
  const lines = new Set(['World map: Natural Earth (public domain)', 'Handwriting: Caveat by Pablo Impallari (SIL Open Font License)']);
  for (const c of catalog) {
    try { (await loadMountain(c.id)).attribution.forEach((a) => lines.add(a)); } catch (e) { /* not built yet */ }
  }
  $('credits').replaceChildren(...[...lines].map((l) => h('li', null, l)));
}

// ---------------- wiring ----------------
async function refresh() {
  state = await getState();
  await render();
}

function setupIdle() {
  const wake = () => {
    document.body.classList.remove('is-idle');
    clearTimeout(ui.idleTimer);
    ui.idleTimer = setTimeout(() => { if (ui.view === 'climb') document.body.classList.add('is-idle'); }, 6000);
  };
  ['mousemove', 'keydown', 'pointerdown'].forEach((e) => window.addEventListener(e, wake, { passive: true }));
  wake();
}

function buildMiniTabs() {
  const nav = h('nav', { class: 'mini-tabs', 'aria-label': 'Notebook sections' },
    [['climb', 'Climb'], ['map', 'Map'], ['logbook', 'Logbook'], ['settings', 'Rules']].map(([t, label]) => h('a', { href: '#' + t, 'data-tab': t }, label)));
  $('masthead').insertBefore(nav, $('status'));
}

async function init() {
  catalog = await loadCatalog();
  state = await getState();
  ui.plan.minutes = C.durationCategory(ui.plan.minutes || 45);   // plans saved before the six categories
  ui.plan.id = entryFor(ui.plan.id) ? entryFor(ui.plan.id).id : null;
  buildMiniTabs();
  holdButton($('climb-turnback'), 1600, async () => {
    const st = ui.climbState || {};
    await send('turnBack', { reachedElevation: st.elevation, gameTime: st.clock });
    await refresh();
  });
  $('summit-next').addEventListener('click', async () => { await send('clearCelebrate'); location.hash = '#climb'; await refresh(); });
  $('summit-log').addEventListener('click', () => { send('clearCelebrate'); });
  onStateChange(() => refresh());
  window.addEventListener('hashchange', render);
  setInterval(() => { tickClimb(); renderStatus(ui.view); }, 1000);
  setupIdle();
  await render();
  document.body.dataset.ready = '1';
}

init();
