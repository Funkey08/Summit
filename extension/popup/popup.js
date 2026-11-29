// Toolbar popover: pick and start a climb, watch it, or celebrate one.
import '../lib/core.js';
import { createScene } from '../lib/scene.js';
import { getState, send, onStateChange, loadCatalog, resolveMountain, startClimb, openPage } from '../lib/app-state.js';
import { holdButton, h, fmt } from '../lib/ui.js';

const C = globalThis.SummitCore;
const $ = (id) => document.getElementById(id);
const CHOICES = [15, 25, 45, 60, 90, 120];

let state = null;
let catalog = [];
let scene = null;
let sceneKey = null;
let plan = { minutes: 45, id: null };
try { plan = Object.assign(plan, JSON.parse(localStorage.getItem('summit.plan')) || {}); } catch (e) { /* ignore */ }

async function showMountain(ref, progress, key) {
  if (sceneKey !== key) {
    sceneKey = key;
    const m = await resolveMountain(ref);
    if (scene) scene.setMountain(m, progress); else scene = createScene($('scene'), { mountain: m, progress, mode: 'compact', zoom: 1.35 });
  }
  return scene.setProgress(progress);
}

function section(id) {
  for (const s of ['idle', 'climbing', 'celebrate']) $(s).hidden = s !== id;
}

async function render() {
  if (state.session) return renderClimbing();
  if (state.celebrate) return renderCelebrate();
  return renderIdle();
}

async function renderIdle() {
  section('idle');
  const box = $('durations');
  if (!box.children.length) {
    for (const d of CHOICES) {
      box.appendChild(h('button', {
        class: 'chip', role: 'radio', 'data-min': d,
        onclick: () => { plan.minutes = d; plan.id = C.rankByDuration(catalog, d)[0].id; save(); renderIdle(); },
      }, String(d)));
    }
  }
  box.querySelectorAll('.chip').forEach((c) => c.setAttribute('aria-checked', String(Number(c.dataset.min) === plan.minutes)));
  const ranked = C.rankByDuration(catalog, plan.minutes);
  if (!ranked.find((m) => m.id === plan.id)) plan.id = ranked[0] && ranked[0].id;
  const top = ranked.slice(0, 3);
  if (!top.find((m) => m.id === plan.id)) top[2] = ranked.find((m) => m.id === plan.id);
  const ul = $('peaks');
  ul.textContent = '';
  for (const m of top) {
    ul.appendChild(h('li', null, h('button', {
      class: 'peak' + (m.id === plan.id ? ' is-selected' : ''), 'aria-pressed': String(m.id === plan.id),
      onclick: () => { plan.id = m.id; save(); renderIdle(); },
    }, h('span', { class: 'min' }, String(m.minutes), h('small', null, 'MIN')),
    h('span', null, h('span', { class: 'nm' }, m.name), h('span', { class: 'wh' }, m.country + ' · ' + m.trail)),
    h('span', { class: 'el' }, fmt.m(m.elevation) + ' m'))));
  }
  const entry = catalog.find((m) => m.id === plan.id);
  if (!entry) return;
  $('where').textContent = entry.country;
  $('name').textContent = entry.name;
  $('begin').textContent = 'Begin ' + entry.minutes + '-min climb';
  const bl = state.blocklist || [];
  $('note').textContent = bl.length ? bl.slice(0, 2).join(', ') + (bl.length > 2 ? ' +' + (bl.length - 2) : '') + ' will be blocked until the summit' : '';
  await showMountain(entry, 0.94, 'plan:' + entry.id);
}

async function renderClimbing() {
  section('climbing');
  const s = state.session;
  $('where').textContent = s.mountain.trail || s.mountain.country || '';
  $('name').textContent = s.mountain.name;
  $('summit').textContent = fmt.m(s.mountain.elevation) + ' m';
  await tick();
}

async function tick() {
  const s = state && state.session;
  if (!s) return;
  const now = Date.now();
  const p = C.progressAt(s, now);
  const st = await showMountain(s.mountain, p, 'climb:' + s.id);
  window.__climbState = st;
  $('alt').textContent = fmt.m(st.elevation);
  $('left').textContent = fmt.remaining(C.remainingMs(s, now));
  $('clock').textContent = st.clock;
  $('camp').textContent = st.nextCamp ? 'Next: ' + st.nextCamp.name : 'Final push';
  if (p >= 1) refresh();
}

async function renderCelebrate() {
  section('celebrate');
  const e = state.logbook.find((x) => x.id === state.celebrate) || state.logbook[0];
  if (!e) return;
  $('where').textContent = e.country;
  $('name').textContent = e.name;
  $('cele-text').textContent = 'You topped out at ' + fmt.m(e.elevation) + ' m' + (e.gameTime ? ' at ' + e.gameTime + ' local time' : '') + ' after ' + fmt.min(e.minutes) + ' of focus.';
  try {
    const { stampSVG } = await import('../lib/stamps.js');
    $('stamp').innerHTML = stampSVG(e, { size: 112 });
  } catch (err) {
    $('stamp').innerHTML = '<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="44" fill="none" stroke="#a8322d" stroke-width="3"/></svg>';
  }
  const ref = e.custom ? ((state.customMountains || []).find((c) => c.id === e.mountainId) || { id: e.mountainId, custom: true, params: { name: e.name, height: e.elevation } }) : { id: e.mountainId, name: e.name, elevation: e.elevation };
  if (ref.params) ref.custom = true;
  await showMountain(ref, 1, 'done:' + e.id);
}

function save() {
  try { localStorage.setItem('summit.plan', JSON.stringify(plan)); } catch (e) { /* ignore */ }
}

async function refresh() {
  state = await getState();
  await render();
}

async function init() {
  catalog = await loadCatalog();
  state = await getState();
  $('begin').addEventListener('click', async () => {
    const entry = catalog.find((m) => m.id === plan.id);
    if (!entry) return;
    $('begin').disabled = true;
    const m = await resolveMountain(entry);
    const r = await startClimb(m, m.minutes);
    $('begin').disabled = false;
    if (r && r.ok) await refresh();
  });
  $('open-climb').addEventListener('click', () => openPage('climb'));
  holdButton($('turnback'), 1600, async () => {
    const st = window.__climbState || {};
    await send('turnBack', { reachedElevation: st.elevation, gameTime: st.clock });
    await refresh();
  });
  $('cele-log').addEventListener('click', async () => { await send('clearCelebrate'); openPage('logbook'); });
  $('cele-done').addEventListener('click', async () => { await send('clearCelebrate'); await refresh(); });
  document.querySelectorAll('[data-open]').forEach((a) => a.addEventListener('click', (e) => { e.preventDefault(); openPage(a.dataset.open); }));
  onStateChange(() => refresh());
  setInterval(tick, 1000);
  await render();
  document.body.dataset.ready = '1';
}

init();
