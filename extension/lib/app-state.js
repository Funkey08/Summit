// Page-side state access: messaging with the background worker, storage change
// subscriptions, and mountain loading. Outside Safari (dev pages, snapshots)
// it falls back to an in-memory mock driven by URL parameters.
import './core.js';
import { generateMountain } from './procedural.js';

const C = globalThis.SummitCore;
const ext = globalThis.browser && globalThis.browser.runtime && globalThis.browser.runtime.id ? globalThis.browser : null;

export const isExtension = !!ext;

// Dev snapshots: ?static disables transitions so offscreen renders show final states.
if (!ext && new URLSearchParams(location.search).has('static')) document.documentElement.classList.add('static');

// ---------- mock (dev only) ----------
function createMock() {
  const q = new URLSearchParams(location.search);
  const now = Date.now();
  const listeners = [];
  const state = {
    session: null,
    logbook: [],
    blocklist: C.DEFAULT_BLOCKLIST.slice(),
    settings: { openTabOnSummit: true },
    customMountains: [],
    celebrate: null,
  };
  const mountain = q.get('mountain') || 'fuji';
  if (q.get('mock') === 'climbing') {
    const minutes = Number(q.get('minutes') || 45);
    const p = Number(q.get('p') || 0.6);
    state.session = {
      id: 'mock-' + mountain,
      mountain: { id: mountain, name: q.get('name') || 'Mt. Fuji', country: 'Japan', elevation: 3776, startElevation: 2305, trail: 'Yoshida Trail', clockEnd: 28.7 },
      task: q.get('task') == null ? 'Finish the STAT139 problem set' : q.get('task'),
      minutes,
      startedAt: now - p * minutes * 60000,
      endsAt: now + (1 - p) * minutes * 60000,
    };
  }
  if (q.get('mock') === 'summit' || q.get('logbook')) {
    const peaks = [
      ['fuji', 'Mt. Fuji', 'Japan', 3776, 2305, 'Yoshida Trail', 45, '04:41'],
      ['table-mountain', 'Table Mountain', 'South Africa', 1086, 360, 'Platteklip Gorge', 15, '18:52'],
      ['matterhorn', 'Matterhorn', 'Switzerland', 4478, 3260, 'Hörnli Ridge', 50, '09:12'],
    ];
    state.logbook = peaks.map((x, i) => ({
      id: 'e' + i, mountainId: x[0], name: x[1], country: x[2], elevation: x[3], startElevation: x[4], trail: x[5],
      minutes: x[6], startedAt: now - (i + 1) * 86400000, endedAt: now - (i + 1) * 86400000 + x[6] * 60000,
      status: 'summited', reachedElevation: x[3], gameTime: x[7], custom: false,
      task: ['Finish the STAT139 problem set', 'Read chapter 4', 'Draft the cover letter'][i],
    }));
    if (q.get('mock') === 'summit') state.celebrate = 'e0';
  }
  const emit = (changes) => listeners.forEach((f) => f(changes));
  const set = (patch) => {
    const changes = {};
    for (const k in patch) { changes[k] = { newValue: patch[k], oldValue: state[k] }; state[k] = patch[k]; }
    emit(changes);
  };
  return {
    async send(msg) {
      const t = Date.now();
      // fill the mock climb's labels from the real catalogue (was hard-wired to Fuji)
      if (state.session && !state.session.filled) {
        const e = (await loadCatalog()).find((x) => x.id === state.session.mountain.id);
        if (e) Object.assign(state.session.mountain, { name: e.name, country: e.country, region: e.region, elevation: e.elevation, startElevation: e.startElevation, trail: e.trail, clockStart: e.clockStart, clockEnd: e.clockEnd });
        state.session.filled = true;
      }
      switch (msg.type) {
        case 'getState': return { ok: true, state: JSON.parse(JSON.stringify(state)), now: t };
        case 'start': {
          const session = { id: 'mock-' + t, mountain: msg.mountain, task: C.cleanTask(msg.task) || undefined, minutes: msg.minutes, startedAt: t, endsAt: t + msg.minutes * 60000 };
          set({ session, celebrate: null });
          return { ok: true, session };
        }
        case 'turnBack': {
          const entry = C.makeLogEntry(state.session, t, 'turned-back', msg);
          set({ session: null, logbook: [entry].concat(state.logbook) });
          return { ok: true, entry };
        }
        case 'setBlocklist': {
          let next = (msg.blocklist || []).map(C.normalizeDomain).filter(Boolean);
          if (state.session) next = C.mergeBlocklistDuringClimb(state.blocklist, next);
          set({ blocklist: next });
          return { ok: true, blocklist: next, locked: !!state.session };
        }
        case 'setSettings': set({ settings: Object.assign({}, state.settings, msg.settings) }); return { ok: true };
        case 'clearCelebrate': set({ celebrate: null }); return { ok: true };
        case 'saveCustom': set({ customMountains: [msg.mountain].concat(state.customMountains.filter((x) => x.id !== msg.mountain.id)) }); return { ok: true };
        case 'deleteCustom': set({ customMountains: state.customMountains.filter((x) => x.id !== msg.id) }); return { ok: true };
        default: return { ok: true };
      }
    },
    onChanged(f) { listeners.push(f); },
  };
}

const mock = ext ? null : createMock();

export async function send(type, payload) {
  const msg = Object.assign({ type }, payload || {});
  if (mock) return mock.send(msg);
  return ext.runtime.sendMessage(msg);
}

export async function getState() {
  const r = await send('getState');
  return r && r.state ? r.state : null;
}

/** Call `cb()` whenever stored state changes. */
export function onStateChange(cb) {
  if (mock) mock.onChanged(cb);
  else ext.storage.onChanged.addListener((changes, area) => { if (area === 'local') cb(changes); });
}

// ---------- mountains ----------
let catalogPromise = null;
const mountainCache = new Map();

// Used only until data/catalog.json has been built by tools/mountains.
const FALLBACK_CATALOG = [
  { id: 'table-mountain', name: 'Table Mountain', country: 'South Africa', region: 'Africa', lat: -33.9668, lon: 18.4256, elevation: 1086, minutes: 15, trail: 'Platteklip Gorge', startElevation: 360, biome: 'fynbos' },
  { id: 'half-dome', name: 'Half Dome', country: 'United States', region: 'North America', lat: 37.7459, lon: -119.5332, elevation: 2694, minutes: 25, trail: 'Half Dome Trail', startElevation: 1230, biome: 'granite' },
  { id: 'fuji', name: 'Mt. Fuji', country: 'Japan', region: 'Asia', lat: 35.3606, lon: 138.7274, elevation: 3776, minutes: 45, trail: 'Yoshida Trail', startElevation: 2305, biome: 'conifer' },
  { id: 'matterhorn', name: 'Matterhorn', country: 'Switzerland', region: 'Europe', lat: 45.97639, lon: 7.65861, elevation: 4478, minutes: 50, trail: 'Hörnli Ridge', startElevation: 3260, biome: 'alpine' },
  { id: 'rainier', name: 'Mount Rainier', country: 'United States', region: 'North America', lat: 46.8529, lon: -121.7604, elevation: 4392, minutes: 60, trail: 'Disappointment Cleaver', startElevation: 1646, biome: 'conifer' },
  { id: 'robson', name: 'Mount Robson', country: 'Canada', region: 'North America', lat: 53.1105, lon: -119.1566, elevation: 3954, minutes: 75, trail: 'South Face', startElevation: 850, biome: 'conifer' },
  { id: 'kilimanjaro', name: 'Kilimanjaro', country: 'Tanzania', region: 'Africa', lat: -3.0758, lon: 37.3533, elevation: 5895, minutes: 90, trail: 'Machame Route', startElevation: 1800, biome: 'savanna' },
  { id: 'everest', name: 'Mount Everest', country: 'Nepal', region: 'Asia', lat: 27.9881, lon: 86.925, elevation: 8849, minutes: 120, trail: 'South Col Route', startElevation: 5364, biome: 'glacier' },
];

export function loadCatalog() {
  if (!catalogPromise) {
    catalogPromise = fetch(new URL('../data/catalog.json', import.meta.url))
      .then((r) => (r.ok ? r.json() : { mountains: [] }))
      .then((c) => (c.mountains && c.mountains.length ? c.mountains : FALLBACK_CATALOG))
      .catch(() => FALLBACK_CATALOG);
  }
  return catalogPromise;
}

let landscapesPromise = null;
/** Hand-placed landscape details for the real peaks (data/landscapes.json). */
export function loadLandscapes() {
  if (!landscapesPromise) {
    landscapesPromise = fetch(new URL('../data/landscapes.json', import.meta.url))
      .then((r) => (r.ok ? r.json() : { peaks: {} }))
      .then((d) => d.peaks || {})
      .catch(() => ({}));
  }
  return landscapesPromise;
}

export async function loadMountain(id) {
  if (mountainCache.has(id)) return mountainCache.get(id);
  const p = Promise.all([
    fetch(new URL('../data/mountains/' + id + '.json', import.meta.url)).then((r) => {
      if (!r.ok) throw new Error('missing mountain ' + id);
      return r.json();
    }),
    loadLandscapes(),
  ]).then(([m, lands]) => {
    if (lands[id]) m.landscape = lands[id];
    return m;
  });
  mountainCache.set(id, p);
  try { return await p; } catch (e) { mountainCache.delete(id); throw e; }
}

/** Full scene data for whatever a session (or catalog/custom entry) refers to. */
export async function resolveMountain(ref) {
  if (ref && ref.custom && ref.params) return generateMountain(Object.assign({ id: ref.id }, ref.params));
  try {
    return await loadMountain(ref.id);
  } catch (e) {
    // data not built yet: show a stand-in so the UI still works
    return generateMountain({ id: ref.id, name: ref.name || 'Unknown peak', minutes: ref.minutes || 30, height: ref.elevation || 3000, biome: ref.biome || 'alpine', water: false, summitAt: 'sunrise', seed: (ref.id || 'x').length * 97 });
  }
}

/** The compact snapshot stored on a session and copied into the logbook. */
export function snapshotOf(m) {
  const clock = m.trail && m.trail.clock;
  return {
    id: m.id,
    name: m.name,
    localName: m.localName,
    country: m.country,
    region: m.region,
    elevation: m.elevation,
    startElevation: m.startElevation != null ? m.startElevation : (m.trail && m.trail.points[0] ? m.trail.points[0][2] : undefined),
    trail: m.trail ? m.trail.name : undefined,
    minutes: m.minutes,
    clockStart: clock ? clock[0][1] : undefined,
    clockEnd: clock ? clock[clock.length - 1][1] : undefined,
    custom: !!m.custom,
    params: m.custom ? m.params : undefined,
  };
}

export async function startClimb(mountain, minutes, task) {
  return send('start', { mountain: snapshotOf(mountain), minutes: minutes || mountain.minutes, task: C.cleanTask(task) });
}

export function openPage(hash) {
  const url = new URL('../pages/summit.html' + (hash ? '#' + hash : ''), import.meta.url).href;
  if (ext && ext.tabs) {
    ext.tabs.query({}).then((tabs) => {
      const base = url.split('#')[0];
      const open = tabs.find((t) => t.url && t.url.split('#')[0] === base);
      if (open) ext.tabs.update(open.id, { active: true, url });
      else ext.tabs.create({ url });
      window.close();
    });
  } else {
    location.href = url;
  }
}
