// Toolbar popover: a pocket version of today's notebook entry. Plan and start a
// climb (task, time, peak), watch it, or celebrate it. Shares the plan with the
// full notebook through localStorage ('summit.plan').
import '../lib/core.js';
import { createScene } from '../lib/scene.js';
import { getState, send, onStateChange, loadCatalog, resolveMountain, startClimb, openPage } from '../lib/app-state.js';
import { holdButton, h, fmt, DURATIONS } from '../lib/ui.js';

const C = globalThis.SummitCore;
const $ = (id) => document.getElementById(id);

let state = null;
let catalog = [];
let scene = null;
let sceneKey = null;
let plan = { minutes: 45, id: null, task: '' };
try { plan = Object.assign(plan, JSON.parse(localStorage.getItem('summit.plan')) || {}); } catch (e) { /* ignore */ }
const save = () => { try { localStorage.setItem('summit.plan', JSON.stringify(plan)); } catch (e) { /* ignore */ } };

async function showMountain(ref, progress, key) {
  if (sceneKey !== key) {
    sceneKey = key;
    const m = await resolveMountain(ref);
    if (scene) scene.setMountain(m, progress); else scene = createScene($('scene'), { mountain: m, progress, mode: 'compact', zoom: 1.25, label: true });
  }
  return scene.setProgress(progress);
}

function section(id) {
  for (const s of ['idle', 'climbing', 'celebrate']) $(s).hidden = s !== id;
}

const blockedSummary = () => {
  const names = new Map();
  for (const g of C.SITE_GROUPS) for (const [d, n] of g.sites) names.set(d, n);
  const bl = (state.blocklist || []).map((d) => names.get(d) || d);
  if (!bl.length) return 'Nothing is on your rules list yet.';
  return (bl.length <= 3 ? bl.join(', ') : bl.slice(0, 2).join(', ') + ' and ' + (bl.length - 2) + ' more') + ' will be unreachable until the summit.';
};

async function render() {
  if (state.session) return renderClimbing();
  if (state.celebrate) return renderCelebrate();
  return renderIdle();
}

async function renderIdle() {
  section('idle');
  const box = $('durations');
  if (!box.children.length) {
    for (const d of DURATIONS) {
      box.appendChild(h('button', { type: 'button', role: 'radio', 'data-min': d, onclick: () => {
        plan.minutes = d;
        const inCat = C.peaksForDuration(catalog, d);
        if (!inCat.find((m) => m.id === plan.id)) plan.id = inCat[0] ? inCat[0].id : null;
        save(); renderIdle();
      } }, String(d)));
    }
    $('task').value = plan.task || '';
    $('task').addEventListener('input', (e) => { plan.task = e.target.value; save(); });
  }
  box.querySelectorAll('button').forEach((c) => c.setAttribute('aria-checked', String(Number(c.dataset.min) === plan.minutes)));
  plan.minutes = C.durationCategory(plan.minutes || 45);
  const inCat = C.peaksForDuration(catalog, plan.minutes);
  if (!inCat.find((m) => m.id === plan.id)) plan.id = inCat[0] ? inCat[0].id : null;
  const ul = $('peaks');
  ul.textContent = '';
  for (const m of inCat) {
    // picking a peak keeps the chosen time
    ul.appendChild(h('li', null, h('button', { type: 'button', 'aria-pressed': String(m.id === plan.id), onclick: () => { plan.id = m.id; save(); renderIdle(); } },
      h('span', { class: 'box', 'aria-hidden': 'true' }), h('span', { class: 'flag', role: 'img', 'aria-label': m.country }, C.flagEmoji(m.countryCode)), m.name)));
  }
  const entry = catalog.find((m) => m.id === plan.id);
  if (!entry) return;
  const facts = [fmt.m(entry.elevation) + ' m'];
  if (entry.clockStart != null) facts.push('set off ' + fmt.clock(entry.clockStart), 'top at ' + fmt.clock(entry.clockEnd));
  $('facts').textContent = facts.join(' · ');
  $('note').textContent = blockedSummary();
  await showMountain(entry, 0.97, 'plan:' + entry.id);
}

async function renderClimbing() {
  section('climbing');
  const s = state.session;
  const m = s.mountain || {};
  $('route').textContent = (m.name || 'Your climb') + (m.trail ? ' · ' + m.trail : '');
  $('climb-task').textContent = s.task || '';
  $('summit').textContent = m.elevation != null ? fmt.m(m.elevation) + ' m' : '';
  await tick();
}

async function tick() {
  const s = state && state.session;
  if (!s) return;
  const now = Date.now();
  const p = C.progressAt(s, now);
  const ref = s.mountain && s.mountain.id ? s.mountain : { id: 'unknown', name: 'Your climb' };
  const st = await showMountain(ref, p, 'climb:' + s.id);
  window.__climbState = st;
  $('alt').textContent = fmt.m(st.elevation);
  $('left').textContent = fmt.remaining(C.remainingMs(s, now));
  $('clock').textContent = st.clock;
  $('camp').textContent = st.nextCamp ? 'Next: ' + st.nextCamp.name : 'The final push';
  if (p >= 1) refresh();
}

async function renderCelebrate() {
  section('celebrate');
  const e = state.logbook.find((x) => x.id === state.celebrate) || state.logbook[0];
  if (!e) return;
  $('cele-name').textContent = e.name + '.';
  $('cele-task').textContent = e.task || '';
  $('cele-text').textContent = 'Topped out at ' + fmt.m(e.elevation) + ' m' + (e.gameTime ? ' at ' + e.gameTime + ' local time' : '') + ', after ' + fmt.min(e.minutes) + ' of focus.';
  try {
    const { stampSVG } = await import('../lib/stamps.js');
    $('stamp').innerHTML = stampSVG(e, { size: 112 });
  } catch (err) {
    $('stamp').textContent = '';
  }
  const ref = e.custom ? ((state.customMountains || []).find((c) => c.id === e.mountainId) || { id: e.mountainId, custom: true, params: { name: e.name, height: e.elevation } }) : { id: e.mountainId, name: e.name, elevation: e.elevation };
  if (ref.params) ref.custom = true;
  await showMountain(ref, 1, 'done:' + e.id);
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
    const r = await startClimb(m, m.minutes, plan.task);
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
