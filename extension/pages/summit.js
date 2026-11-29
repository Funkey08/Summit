// Summit full-tab app: plan a climb, climb it, celebrate, build custom
// mountains, read the logbook, manage the blocklist.
import '../lib/core.js';
import { createScene } from '../lib/scene.js';
import { generateMountain, defaultParams, SHAPES, LANDSCAPES, SUMMIT_TIMES } from '../lib/procedural.js';
import { getState, send, onStateChange, loadCatalog, loadMountain, resolveMountain, startClimb } from '../lib/app-state.js';
import { createWorldMap } from '../lib/worldmap.js';
import { holdButton, h, fmt, timelapse, DURATIONS } from '../lib/ui.js';

const C = globalThis.SummitCore;
const $ = (id) => document.getElementById(id);

let state = null;
let catalog = [];
const views = ['plan', 'climb', 'summit', 'custom', 'logbook', 'settings'];
const ui = {
  scenes: {},
  stopLapse: null,
  map: null,
  plan: loadJSON('summit.plan', { minutes: 45, id: null }),
  custom: loadJSON('summit.custom', null),
  climbMountain: null,
  logbook: null,
  idleTimer: 0,
};

function loadJSON(key, fallback) {
  try { const v = JSON.parse(localStorage.getItem(key)); return v == null ? fallback : v; } catch (e) { return fallback; }
}
function saveJSON(key, value) {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* private mode */ }
}

function sceneIn(key, container, mountain, progress, mode) {
  const s = ui.scenes[key];
  if (s && s.mountain === mountain) return s;
  if (s && s.mountain && mountain && s.mountain.id === mountain.id && !mountain.custom) return s;
  if (s) { s.setMountain(mountain, progress); return s; }
  ui.scenes[key] = createScene(container, { mountain, progress, mode });
  return ui.scenes[key];
}

function show(view) {
  for (const v of views) $('view-' + v).hidden = v !== view;
  document.body.classList.toggle('on-scene', view === 'plan' || view === 'climb' || view === 'summit');
  document.body.dataset.view = view;
  if (view !== 'plan' && ui.stopLapse) { ui.stopLapse(); ui.stopLapse = null; }
}

function setActiveTab(tab) {
  document.querySelectorAll('.tabs a').forEach((a) => a.classList.toggle('is-active', a.dataset.tab === tab));
}

async function render() {
  const route = (location.hash || '#climb').slice(1);
  const tab = ['custom', 'logbook', 'settings'].includes(route) ? route : 'climb';
  setActiveTab(tab);
  renderStatus(route);
  if (tab === 'climb') {
    if (state.session) await showClimb();
    else if (state.celebrate) await showSummit();
    else await showPlan();
  } else if (tab === 'custom') {
    show('custom');
    await showCustom();
  } else if (tab === 'logbook') {
    show('logbook');
    await showLogbook();
  } else {
    show('settings');
    showSettings();
  }
}

function renderStatus(route) {
  const el = $('status');
  el.textContent = '';
  if (state.session && route !== 'climb' && route !== '') {
    const left = C.remainingMs(state.session, Date.now());
    el.appendChild(h('a', { href: '#climb' }, 'Climbing ' + state.session.mountain.name + ' · ' + fmt.remaining(left)));
  }
}

// ---------------- plan ----------------
async function showPlan() {
  show('plan');
  if (!ui.planBuilt) buildPlan();
  await selectPeak(ui.plan.id, false);
}

function buildPlan() {
  ui.planBuilt = true;
  const chips = $('plan-durations');
  for (const d of DURATIONS) {
    chips.appendChild(h('button', {
      class: 'chip', role: 'radio', 'aria-checked': String(d === ui.plan.minutes), 'data-min': d,
      onclick: () => {
        ui.plan.minutes = d;
        const best = C.rankByDuration(catalog, d)[0];
        selectPeak(best && best.id, true);
      },
    }, String(d), h('small', null, 'min')));
  }
  $('plan-begin').addEventListener('click', async () => {
    const m = ui.planMountain;
    if (!m) return;
    $('plan-begin').disabled = true;
    const r = await startClimb(m, m.minutes);
    $('plan-begin').disabled = false;
    if (r && r.ok) { location.hash = '#climb'; await refresh(); }
  });
  createWorldMap($('plan-map'), { mountains: catalog, onSelect: (id) => selectPeak(id, true) }).then((map) => {
    ui.map = map;
    map.update(ui.plan.id, ui.plan.minutes);
  });
}

async function selectPeak(id, userAction) {
  if (!catalog.length) return;
  let entry = catalog.find((m) => m.id === id) || C.rankByDuration(catalog, ui.plan.minutes)[0];
  ui.plan.id = entry.id;
  saveJSON('summit.plan', ui.plan);

  document.querySelectorAll('#plan-durations .chip').forEach((c) => c.setAttribute('aria-checked', String(Number(c.dataset.min) === ui.plan.minutes)));
  if (ui.map) ui.map.update(entry.id, ui.plan.minutes);

  const list = $('plan-peaks');
  list.textContent = '';
  for (const m of C.rankByDuration(catalog, ui.plan.minutes)) {
    list.appendChild(h('li', null, h('button', {
      class: 'peak' + (m.id === entry.id ? ' is-selected' : '') + (Math.abs(m.minutes - ui.plan.minutes) > 15 ? ' is-far' : ''),
      'aria-pressed': String(m.id === entry.id),
      onclick: () => selectPeak(m.id, true),
    },
    h('span', { class: 'peak-min' }, String(m.minutes), h('small', null, 'min')),
    h('span', null, h('span', { class: 'peak-name' }, m.name), h('span', { class: 'peak-where' }, m.country + ' · ' + m.trail)),
    h('span', { class: 'peak-elev' }, fmt.m(m.elevation) + ' m'))));
  }

  const m = await resolveMountain(entry);
  ui.planMountain = m;
  const clock = m.trail.clock;
  $('plan-where').textContent = [m.country, m.region].filter(Boolean).join(' · ');
  $('plan-name').textContent = m.name;
  const startEl = m.trail.points[0][2];
  $('plan-sub').textContent = m.trail.name + ' · ' + fmt.m(startEl) + ' → ' + fmt.m(m.elevation) + ' m';
  $('plan-times').textContent = 'Set off ' + fmt.clock(clock[0][1]) + ' · Summit ' + fmt.clock(clock[clock.length - 1][1]) + ' local time';
  $('plan-begin').textContent = 'Begin ' + m.minutes + '-min climb';
  const bl = state.blocklist || [];
  $('plan-note').textContent = bl.length ? bl.slice(0, 2).join(', ') + (bl.length > 2 ? ' and ' + (bl.length - 2) + ' more' : '') + ' will be blocked' : 'Nothing is on your blocklist yet';

  const scene = sceneIn('plan', $('plan-scene'), m, 0.15, 'full');
  if (ui.stopLapse) ui.stopLapse();
  ui.stopLapse = timelapse((p) => scene.setProgress(p), 28, 0.15);
  if (userAction) $('plan-scene').animate([{ opacity: 0.4 }, { opacity: 1 }], { duration: 700, easing: 'ease-out' });
}

// ---------------- climb ----------------
async function showClimb() {
  show('climb');
  const s = state.session;
  if (!ui.climbMountain || ui.climbMountain.id !== s.mountain.id) ui.climbMountain = await resolveMountain(s.mountain);
  sceneIn('climb', $('climb-scene'), ui.climbMountain, C.progressAt(s, Date.now()), 'full');
  $('climb-route').textContent = s.mountain.name + ' · ' + (ui.climbMountain.trail.name || '');
  $('climb-summit').textContent = fmt.m(ui.climbMountain.elevation) + ' m';
  const bl = state.blocklist || [];
  $('climb-blocked').textContent = bl.length ? bl[0] + (bl.length > 1 ? ' +' + (bl.length - 1) : '') : 'none';
  tickClimb();
}

function tickClimb() {
  const s = state && state.session;
  const scene = ui.scenes.climb;
  if (!s || !scene || $('view-climb').hidden) return;
  const now = Date.now();
  const p = C.progressAt(s, now);
  const st = scene.setProgress(p);
  ui.climbState = st;
  $('climb-alt').textContent = fmt.m(st.elevation);
  $('climb-left').textContent = fmt.remaining(C.remainingMs(s, now));
  $('climb-clock').textContent = st.clock;
  $('climb-camp').textContent = st.nextCamp ? 'Next: ' + st.nextCamp.name + ' · ' + fmt.m(st.nextCamp.elevation) + ' m' : 'Final push to the summit';
  $('view-climb').classList.toggle('is-night', st.level < 0.5);
  if (p >= 1 && !ui.finishing) {
    ui.finishing = true;
    send('getState').then(refresh).finally(() => { ui.finishing = false; });
  }
}

// ---------------- summit ----------------
async function showSummit() {
  show('summit');
  const entry = state.logbook.find((e) => e.id === state.celebrate) || state.logbook[0];
  if (!entry) { location.hash = '#climb'; return; }
  let ref = { id: entry.mountainId, name: entry.name, elevation: entry.elevation, minutes: entry.minutes };
  if (entry.custom) {
    const saved = (state.customMountains || []).find((c) => c.id === entry.mountainId);
    ref = saved ? { id: saved.id, custom: true, params: saved.params } : { id: entry.mountainId, custom: true, params: { name: entry.name, height: entry.elevation, minutes: entry.minutes } };
  }
  const m = await resolveMountain(ref);
  const scene = sceneIn('summit', $('summit-scene'), m, 1, 'full');
  scene.setProgress(1);
  scene.celebrate();
  $('summit-where').textContent = [entry.country, fmt.m(entry.elevation) + ' m'].filter(Boolean).join(' · ');
  $('summit-title').textContent = entry.name + '.';
  $('summit-text').textContent = 'You reached the top' + (entry.gameTime ? ' at ' + entry.gameTime + ' local time' : '') + ', after ' + fmt.min(entry.minutes) + ' of focus. It is stamped in your logbook.';
  const stampBox = $('summit-stamp');
  stampBox.textContent = '';
  try {
    const { stampSVG } = await import('../lib/stamps.js');
    stampBox.innerHTML = stampSVG(entry, { size: 180 });
  } catch (e) {
    stampBox.innerHTML = '<svg viewBox="0 0 100 100"><circle cx="50" cy="50" r="44" fill="none" stroke="#a8322d" stroke-width="3"/><text x="50" y="56" text-anchor="middle" font-size="14" fill="#a8322d" font-family="Avenir Next Condensed">SUMMIT</text></svg>';
  }
}

// ---------------- custom ----------------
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
      const box = form.querySelector('.seg[data-name="' + name + '"]');
      for (const o of segs[name]) {
        box.appendChild(h('button', {
          type: 'button', 'data-value': o.id, 'aria-pressed': 'false',
          onclick: () => { ui.custom[name] = o.id; updateCustom(); },
        }, o.label));
      }
    }
    form.addEventListener('input', (e) => {
      const t = e.target;
      if (t.name === 'name') ui.custom.name = t.value;
      if (t.name === 'minutes') ui.custom.minutes = Math.max(1, Math.min(600, Number(t.value) || 1));
      if (t.name === 'height') ui.custom.height = Number(t.value);
      if (t.name === 'water') ui.custom.water = t.checked;
      updateCustom(t.name === 'name' || t.name === 'minutes');
    });
    $('custom-reroll').addEventListener('click', () => { ui.custom.seed = Math.floor(Math.random() * 1e6); updateCustom(); });
    $('custom-scrub').addEventListener('input', () => scrubCustom());
    $('custom-save').addEventListener('click', async () => {
      const m = generateMountain(ui.custom);
      await send('saveCustom', { mountain: { id: ui.custom.id, name: m.name, minutes: m.minutes, elevation: m.elevation, params: ui.custom } });
      $('custom-save').textContent = 'Saved';
      setTimeout(() => { $('custom-save').textContent = 'Save mountain'; }, 1400);
      await refresh();
    });
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      if (state.session) { location.hash = '#climb'; return; }
      const m = generateMountain(ui.custom);
      await send('saveCustom', { mountain: { id: ui.custom.id, name: m.name, minutes: m.minutes, elevation: m.elevation, params: ui.custom } });
      const r = await startClimb(m, m.minutes);
      if (r && r.ok) { location.hash = '#climb'; await refresh(); }
    });
  }
  form.elements.name.value = p.name;
  form.elements.minutes.value = p.minutes;
  form.elements.height.value = p.height;
  form.elements.water.checked = !!p.water;
  $('custom-begin').textContent = state.session ? 'Climb in progress' : 'Begin climb';
  renderSaved();
  updateCustom();
}

function updateCustom(textOnly) {
  const p = ui.custom;
  saveJSON('summit.custom', p);
  const form = $('custom-form');
  form.querySelectorAll('.seg').forEach((box) => {
    const name = box.dataset.name;
    box.querySelectorAll('button').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.value === p[name])));
  });
  $('custom-height-out').textContent = fmt.m(p.height) + ' m';
  const m = generateMountain(p);
  ui.customMountain = m;
  $('custom-title').textContent = m.name;
  $('custom-where').textContent = 'Custom mountain · ' + fmt.m(m.elevation) + ' m';
  const clock = m.trail.clock;
  $('custom-times').textContent = fmt.min(m.minutes) + ' · Set off ' + fmt.clock(clock[0][1]) + ' · Summit ' + fmt.clock(clock[1][1]);
  if (textOnly && ui.scenes.custom) return;
  if (!ui.scenes.custom) {
    ui.scenes.custom = createScene($('custom-scene'), { mountain: m, progress: Number($('custom-scrub').value) / 1000 });
    scrubCustom();
    return;
  }
  cancelAnimationFrame(ui.customRaf);
  ui.customRaf = requestAnimationFrame(() => {
    const scene = ui.scenes.custom;
    if (scene) scene.setMountain(m, Number($('custom-scrub').value) / 1000);
    else ui.scenes.custom = createScene($('custom-scene'), { mountain: m, progress: Number($('custom-scrub').value) / 1000 });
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
  box.appendChild(h('h3', null, 'Your mountains'));
  const ul = h('ul');
  for (const c of list) {
    ul.appendChild(h('li', null,
      h('b', null, c.name),
      h('span', null, fmt.min(c.minutes) + ' · ' + fmt.m(c.elevation) + ' m'),
      h('span', { class: 'row' },
        h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: () => { ui.custom = Object.assign({}, c.params, { id: c.id }); showCustom(); } }, 'Edit'),
        h('button', { type: 'button', class: 'btn btn-ghost btn-sm', onclick: async () => { await send('deleteCustom', { id: c.id }); await refresh(); } }, 'Delete'))));
  }
  box.appendChild(ul);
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

// ---------------- settings ----------------
function showSettings() {
  const locked = !!state.session;
  const ul = $('blocklist');
  ul.textContent = '';
  for (const d of state.blocklist) {
    ul.appendChild(h('li', null, h('span', null, d), locked
      ? h('span', { class: 'lock', title: 'Locked until you reach the summit' }, 'Locked')
      : h('button', { class: 'btn btn-ghost btn-sm', onclick: () => send('setBlocklist', { blocklist: state.blocklist.filter((x) => x !== d) }).then(refresh) }, 'Remove')));
  }
  if (!state.blocklist.length) ul.appendChild(h('li', null, h('span', { class: 'muted' }, 'Nothing blocked yet.')));
  $('opt-open-tab').checked = !!state.settings.openTabOnSummit;
  if (!ui.settingsBuilt) {
    ui.settingsBuilt = true;
    $('add-site').addEventListener('submit', async (e) => {
      e.preventDefault();
      const input = e.target.elements.site;
      const d = C.normalizeDomain(input.value);
      $('add-site-error').textContent = d ? '' : 'That does not look like a website address.';
      if (!d) return;
      await send('setBlocklist', { blocklist: state.blocklist.concat([d]) });
      input.value = '';
      await refresh();
    });
    $('opt-open-tab').addEventListener('change', (e) => send('setSettings', { settings: { openTabOnSummit: e.target.checked } }));
    renderCredits();
  }
}

async function renderCredits() {
  const lines = new Set(['World map: Natural Earth (public domain)']);
  for (const c of catalog) {
    try { (await loadMountain(c.id)).attribution.forEach((a) => lines.add(a)); } catch (e) { /* not built yet */ }
  }
  const ul = $('credits');
  ul.textContent = '';
  lines.forEach((l) => ul.appendChild(h('li', null, l)));
}

// ---------------- wiring ----------------
async function refresh() {
  state = await getState();
  await render();
}

function setupIdle() {
  const wake = () => {
    document.body.classList.remove('is-idle');
    $('view-climb').classList.remove('is-idle');
    clearTimeout(ui.idleTimer);
    ui.idleTimer = setTimeout(() => {
      if (document.body.dataset.view === 'climb') {
        document.body.classList.add('is-idle');
        $('view-climb').classList.add('is-idle');
      }
    }, 6000);
  };
  ['mousemove', 'keydown', 'pointerdown'].forEach((e) => window.addEventListener(e, wake, { passive: true }));
  wake();
}

async function init() {
  catalog = await loadCatalog();
  state = await getState();
  holdButton($('climb-turnback'), 1600, async () => {
    const st = ui.climbState || {};
    await send('turnBack', { reachedElevation: st.elevation, gameTime: st.clock });
    await refresh();
  });
  $('summit-next').addEventListener('click', async () => { await send('clearCelebrate'); location.hash = '#climb'; await refresh(); });
  $('summit-log').addEventListener('click', () => { send('clearCelebrate'); });
  onStateChange(() => refresh());
  window.addEventListener('hashchange', render);
  setInterval(() => {
    tickClimb();
    renderStatus((location.hash || '#climb').slice(1));
  }, 1000);
  setupIdle();
  await render();
  document.body.dataset.ready = '1';
}

init();
