// Golden fixtures for SummitCore: runs the JavaScript modules in extension/lib
// and writes their outputs as JSON next to this script. The Swift tests load
// these files and must reproduce them.
//
//   node Packages/SummitKit/Tests/fixtures/make_golden.mjs
//
// Regenerate whenever extension/lib/{core,sky,palette,noise,procedural,names}.js
// or extension/data changes, then run `swift test` in Packages/SummitKit.
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '..', '..', '..', '..');
const lib = path.join(repo, 'extension', 'lib');
const dataDir = path.join(repo, 'extension', 'data');
const require = createRequire(import.meta.url);
const C = require(path.join(lib, 'core.js'));
const imp = (f) => import(path.join(lib, f));
const sky = await imp('sky.js');
const palette = await imp('palette.js');
const noise = await imp('noise.js');
const proc = await imp('procedural.js');
const names = await imp('names.js');

const readJson = (p) => JSON.parse(fs.readFileSync(p, 'utf8'));
const write = (name, obj) => {
  const p = path.join(here, name + '.json');
  fs.writeFileSync(p, JSON.stringify(obj) + '\n');
  console.log('wrote', path.relative(repo, p), (fs.statSync(p).size / 1024).toFixed(0) + ' KB');
};
const range = (a, b, step) => { const out = []; for (let i = 0; a + i * step <= b + 1e-9; i++) out.push(+(a + i * step).toFixed(10)); return out; };
const bits = (v) => { const dv = new DataView(new ArrayBuffer(8)); dv.setFloat64(0, v); return dv.getBigUint64(0).toString(16).padStart(16, '0'); };

const catalog = readJson(path.join(dataDir, 'catalog.json'));
const mountains = catalog.mountains.map((e) => readJson(path.join(dataDir, 'mountains', e.id + '.json')));

// ---------------------------------------------------------------- trail
{
  const ts = range(-0.05, 1.05, 0.01).concat([0.0001, 0.12345, 0.5, 0.99999, 1e-7]);
  const peaks = mountains.map((m) => ({
    id: m.id,
    samples: ts.map((t) => {
      const p = C.trailPointAt(m.trail.points, t);
      const nc = C.nextCamp(m.trail.camps, t);
      const lc = C.lastCamp(m.trail.camps, t);
      return { t, x: p.x, y: p.y, elevation: p.elevation, visible: p.visible, index: p.index,
        hour: C.clockHourAt(m.trail.clock, t), clock: C.formatClock(C.clockHourAt(m.trail.clock, t)),
        next: nc ? nc.name : null, nextT: nc ? nc.t : null, last: lc ? lc.name : null };
    }),
  }));
  const clocks = [[], [[0, 8]], [[0, 8], [0.45, 14], [0.46, 24.5], [1, 30.5]], [[0.2, 5], [0.2, 9], [0.8, 10]], [[0, 22], [1, 22]]];
  const clockCases = [];
  for (const clock of clocks) for (const t of range(-0.1, 1.1, 0.05)) clockCases.push({ clock, t, hour: C.clockHourAt(clock, t) });
  write('trail', { count: mountains.length, peaks, clockCases });
}

// ---------------------------------------------------------------- session engine and formatting
{
  const sessions = [
    { startedAt: 1000, endsAt: 1000 + 45 * 60000 },
    { startedAt: 1700000000000, endsAt: 1700000000000 + 25 * 60000 },
    { startedAt: 5000, endsAt: 5000 },
    { startedAt: 5000, endsAt: 4000 },
  ];
  const engine = [];
  for (const s of sessions) {
    const span = s.endsAt - s.startedAt;
    for (const k of [-0.5, -0.01, 0, 0.1, 1 / 3, 0.5, 0.999, 1, 1.5]) {
      const now = s.startedAt + Math.round(Math.max(span, 60000) * k);
      engine.push({ session: s, now, progress: C.progressAt(s, now), remaining: C.remainingMs(s, now), due: C.isDue(s, now) });
    }
  }
  const msValues = [-5000, 0, 1, 999, 1000, 1001, 30000, 59999, 60000, 60001, 44 * 60000 + 1, 45 * 60000, 3599999,
    3600000, 3600001, 90 * 60000 + 5000, 99 * 60000, 99 * 60000 + 1, 119 * 60000, 120 * 60000, 125 * 60000 + 1, 10 * 3600000 + 1234];
  const remaining = msValues.map((ms) => ({ ms, text: C.formatRemaining(ms), badge: C.badgeText(ms) }));
  const hours = range(-30, 54, 0.137).concat([28.75, 23.999, 23.9917, 21.5, 30.5, 0, 24, -0.0001, 12.0083333]);
  const clocks = hours.map((h) => ({ hour: h, text: C.formatClock(h) }));
  const elevations = [0, 1, 230, 999.4, 999.5, 1000, 3776, 8848.86, 12345.5, 1234567, -0.4, -1234.6, -2.5]
    .map((m) => ({ m, text: C.formatElevation(m) }));
  const minutes = [0, 1, 15, 25, 45, 59, 60, 61, 90, 120, 135, 600].map((min) => ({ min, text: C.formatMinutes(min) }));
  write('engine', { engine, remaining, clocks, elevations, minutes });
}

// ---------------------------------------------------------------- durations
{
  const categories = range(-10, 200, 0.5).map((m) => ({ minutes: m, category: C.durationCategory(m) }));
  const byDuration = C.DURATIONS.concat([33]).map((d) => ({ minutes: d, ids: C.peaksForDuration(catalog.mountains, d).map((m) => m.id) }));
  const ranked = [0, 10, 20, 30, 50, 75, 100, 200].map((d) => ({ minutes: d, ids: C.rankByDuration(catalog.mountains, d).map((m) => m.id) }));
  write('durations', { durations: C.DURATIONS, categories, byDuration, ranked });
}

// ---------------------------------------------------------------- blocklist
{
  const domains = ['https://www.YouTube.com/watch?v=1', 'm.youtube.com:443/feed', '*.reddit.com', '  news.ycombinator.com  ',
    'not a domain', 'localhost', '', '   ', 'http://user:pw@Example.co.uk:8080/x', 'ftp://files.example.org', 'example.com.',
    'www.example.com', 'www.www.example.com', '*.www.example.com', 'a.b', 'a.bc', '-a.com', 'a-.com', 'a--b.com', '1.2.3.4',
    'xn--bcher-kva.example', 'example.c0m', 'example.' + 'c'.repeat(63), 'example.' + 'c'.repeat(64), 'a'.repeat(63) + '.com',
    'a'.repeat(64) + '.com', ('abc.'.repeat(62)) + 'com', ('abc.'.repeat(63)) + 'com', 'example.com:abc', 'example.com:1:2',
    'example.com#frag', 'example.com?q=1', 'EXAMPLE.COM', '\texample.com\n', '\u00a0example.com\u3000', 'bücher.de', 'exa mple.com',
    'example..com', '.example.com', 'mailto:me@x.com', '1http://x.com', 'h+t.p-x://x.com', '//x.com', 'x.com/a@b.com',
    'a@b@c.com', 'www.', 'twitter.com', 'X.com', 'threads.net', 'example.com..', 'ex_ample.com'];
  const normalize = domains.map((input) => ({ input, output: C.normalizeDomain(input) }));
  const lists = [['youtube.com', 'https://youtube.com', 'example.org'], ['threads.net'], [], ['bad domain', 'x.com', 'twitter.com', 't.co'],
    C.DEFAULT_BLOCKLIST, C.SITE_GROUPS.flatMap((g) => g.sites.map((s) => s[0])), ['www.reddit.com', 'reddit.com', 'REDD.IT']];
  const expand = lists.map((list) => ({ list, output: C.expandBlocklist(list) }));
  const migrate = [[undefined, 0], [['youtube.com'], undefined], [['youtube.com'], 2], [['reddit.com'], 1], [[], 1], [['youtube.com'], 1],
    [undefined, undefined], [['youtube.com', 'cnn.com'], 1], [['youtube.com'], 0], [['youtube.com'], 3], [['YouTube.com'], 1], [null, 2]]
    .map(([stored, version]) => ({ stored: stored === undefined ? null : stored, version: version === undefined ? null : version, output: C.migrateBlocklist(stored, version) }));
  const tasks = ['  read   ch. 4 \n notes ', '  Finish   the\nSTAT139 set  ', '', '   ', 'x'.repeat(300), 'a\u00a0b\u2003c\u3000d\ufeffe\u2028f',
    'emoji 🏔️  climb', '\t\ttabs\t', 'é'.repeat(150), 'mixed\r\nline\vbreaks\f'].map((input) => ({ input, output: C.cleanTask(input) }));
  const merge = [[['youtube.com'], []], [['youtube.com'], ['reddit.com']], [['youtube.com', 'reddit.com'], ['reddit.com']],
    [['YouTube.com', 'bad', 'youtube.com'], ['https://www.youtube.com/x', 'cnn.com', 'cnn.com', 'nope']], [[], ['a.com']], [null, ['a.com']], [['a.com'], null]]
    .map(([current, proposed]) => ({ current, proposed, output: C.mergeBlocklistDuringClimb(current, proposed) }));
  write('blocklist', {
    siteGroups: C.SITE_GROUPS, defaultBlocklist: C.DEFAULT_BLOCKLIST, legacyDefault: C.LEGACY_DEFAULT_BLOCKLIST,
    version: C.BLOCKLIST_VERSION, aliases: C.ALIASES, normalize, expand, migrate, tasks, merge,
  });
}

// ---------------------------------------------------------------- logbook
{
  const fuji = { id: 'fuji', name: 'Mt. Fuji', country: 'Japan', region: 'Asia', elevation: 3776, startElevation: 2305, trail: 'Yoshida Trail', clockStart: 21.5, clockEnd: 28.75, minutes: 45, custom: false };
  const custom = { id: 'custom-7', name: 'Morning Ridge', localName: 'Morgenkamm', country: 'Custom', region: 'Custom', elevation: 3400, startElevation: 1220, trail: 'Morning Ridge Route', minutes: 30, custom: true };
  const noClock = { id: 'x', name: 'X', country: 'Nowhere', region: 'Europe', elevation: 1000, startElevation: 400.6, trail: 'T', minutes: 15, custom: false };
  const s = (id, mountain, minutes, startedAt, task) => ({ id, mountain, minutes, startedAt, endsAt: startedAt + minutes * 60000, task });
  const cases = [
    [s('s1', fuji, 45, 0), 45 * 60000, 'summited', undefined],
    [s('s1', fuji, 45, 0), 20 * 60000, 'turned-back', { reachedElevation: 2890.4, gameTime: '01:10' }],
    [s('s2', custom, 30, 1700000000000, 'write the essay'), 1700000000000 + 30 * 60000, 'summited', undefined],
    [s('s3', custom, 30, 1700000000000, ''), 1700000000000 + 61000, 'turned-back', undefined],
    [s('s4', noClock, 15, 1000), 1000 + 15 * 60000, 'summited', { gameTime: '12:00' }],
    [s('s5', noClock, 15, 1000), 1000 + 7 * 60000 + 29999, 'turned-back', { reachedElevation: 700.5 }],
    [s('s6', noClock, 15, 1000), 1000 + 7 * 60000 + 30000, 'whatever', {}],
  ];
  const entries = cases.map(([session, now, status, extra]) => ({ session, now, status, extra: extra === undefined ? null : extra,
    entry: JSON.parse(JSON.stringify(C.makeLogEntry(session, now, status, extra))) }));
  const all = entries.map((e) => e.entry);
  const statsCases = [all, [], all.slice(0, 2), [{ status: 'summited', startedAt: 0, endedAt: 89999, reachedElevation: 10, startElevation: 50 }]]
    .map((list) => ({ entries: list, stats: C.logbookStats(list) }));
  write('logbook', { entries, stats: statsCases });
}

// ---------------------------------------------------------------- sky
{
  const doys = ['01-01', '02-28', '03-01', '06-21', '08-10', '12-31', '13-40', '00-00', '7-4', '', null, 'x', '06'].map((s) => ({ input: s, doy: sky.dayOfYear(s === null ? undefined : s) }));
  const solar = [];
  for (const lat of range(-80, 80, 20).concat([0.5, 35.3606, -77.85212, 89.9])) {
    for (const doy of [1, 31, 80, 172, 222, 266, 355, 365]) {
      for (const hour of range(0, 24, 0.75)) {
        const p = sky.solarPosition(lat, doy, hour);
        solar.push([lat, doy, hour, p.elevation, p.azimuth]);
      }
    }
  }
  const sunrise = [];
  for (const lat of range(-89, 89, 4).concat([42, 66.6, -66.6])) {
    for (const doy of [1, 80, 172, 201, 266, 355]) sunrise.push([lat, doy, sky.sunriseHour(lat, doy), sky.sunsetHour(lat, doy)]);
  }
  write('solar', { doys, solar, sunrise });
}

// ---------------------------------------------------------------- sky phases (palette.js)
// palette.js returns colours, not phase names. This mirrors its stop table to name
// the phases, then checks the mirror against paletteAt: every numeric ink weight
// (tintAmt, litAmt, stars) must equal a + (b - a) * t for the named pair, and night,
// level and the sun position are copied from paletteAt itself.
{
  const NUM = { blue: [0.66, 0.08, 0.5], goldenAM: [0.2, 0.24, 0], goldenPM: [0.22, 0.27, 0], night: [0.8, 0.05, 1], dawn: [0.42, 0.2, 0.12], day: [0.1, 0.22, 0], dusk: [0.48, 0.18, 0.18] };
  const stops = (evening) => evening
    ? [[-99, 'night'], [-11, 'night'], [-9, 'blue'], [-5, 'blue'], [-3, 'dusk'], [2, 'dusk'], [5, 'goldenPM'], [12, 'goldenPM'], [17, 'day'], [99, 'day']]
    : [[-99, 'night'], [-11, 'night'], [-9, 'blue'], [-5, 'blue'], [-3, 'dawn'], [2, 'dawn'], [5, 'goldenAM'], [12, 'goldenAM'], [17, 'day'], [99, 'day']];
  const SMOOTH = new Set(['night:blue', 'blue:night', 'goldenAM:day', 'day:goldenAM', 'goldenPM:day', 'day:goldenPM']);
  const smooth = (t) => t * t * (3 - 2 * t);
  const phaseOf = (m, hour) => {
    const solar = ((hour % 24) + 24) % 24;
    const sun = sky.solarPosition(m.lat == null ? 40 : m.lat, sky.dayOfYear(m.trail && m.trail.date), solar);
    const e = sun.elevation;
    const st = stops(solar >= 12);
    for (let i = 1; i < st.length; i++) {
      if (e <= st[i][0]) {
        const [e0, k0] = st[i - 1];
        const [e1, k1] = st[i];
        const t = k0 === k1 ? 0 : smooth((e - e0) / (e1 - e0));
        return { from: k0, to: k1, t, mode: k0 === k1 ? 'hold' : SMOOTH.has(k0 + ':' + k1) ? 'blend' : 'sweep' };
      }
    }
    return { from: 'day', to: 'day', t: 0, mode: 'hold' };
  };
  const close = (a, b) => Math.abs(a - b) < 1e-12;
  const custom = proc.generateMountain(proc.defaultParams(3));
  const subjects = mountains.concat([custom, { id: 'no-date', lat: null, trail: {} }]);
  const hours = range(-2, 30, 0.25).concat([5.13, 5.37, 18.71, 19.02, 19.2]);
  const peaks = subjects.map((m) => ({
    id: m.id, lat: m.lat, date: m.trail && m.trail.date ? m.trail.date : null,
    samples: hours.map((hour) => {
      const P = palette.paletteAt(m, hour);
      const ph = phaseOf(m, hour);
      const a = NUM[ph.from];
      const b = NUM[ph.to];
      for (const [k, i] of [['tintAmt', 0], ['litAmt', 1], ['stars', 2]]) {
        if (!close(P[k], a[i] + (b[i] - a[i]) * ph.t)) throw new Error(`phase mirror disagrees with paletteAt: ${m.id} ${hour} ${k}`);
      }
      return { hour, solar: P.solar, evening: P.evening, elevation: P.sunPos.elevation, azimuth: P.sunPos.azimuth,
        from: ph.from, to: ph.to, t: ph.t, mode: ph.mode, night: P.night, level: P.level };
    }),
  }));
  write('skyphase', { peaks });
}

// ---------------------------------------------------------------- noise
{
  const seeds = [0, 1, 7, 42, 12345, 4294967295, 4294967296, -1, -64, 3.7, 1e9 + 7, 'surprise:1', 'name:42', 'custom:7:horn:alpine', '', 'ünïcødé 🏔'];
  const rngs = seeds.map((seed) => { const r = noise.rng(seed); const out = []; for (let i = 0; i < 64; i++) out.push(Math.round(r() * 4294967296)); return { seed, values: out }; });
  const hashes = ['', 'a', 'abc', 'surprise:1', 'custom:7:horn:alpine', 'ünïcødé 🏔', 'x'.repeat(1000)].map((s) => ({ s, h: noise.hashString(s) }));
  const xs = range(-20, 60, 0.731).concat([0, 511.5, 512, 1023.99, -512.25, 1e5 + 0.3]);
  const vseeds = [1, 2, 7 * 13 + 1, 7 * 13 + 5, 999999, 3.7 * 13 + 1, -12];
  const values = vseeds.map((seed) => {
    const n = noise.valueNoise(seed);
    return {
      seed,
      value: xs.map((x) => bits(n(x))),
      fbm: xs.map((x) => bits(noise.fbm(n, x, 5))),
      fbm3: xs.map((x) => bits(noise.fbm(n, x / 120 + 40, 3))),
      fbmCustom: xs.map((x) => bits(noise.fbm(n, x, 4, 0.6, 2.3))),
      ridged: xs.map((x) => bits(noise.ridged(n, x, 5))),
      ridged4: xs.map((x) => bits(noise.ridged(n, x / 70, 4))),
    };
  });
  write('noise', { rngs, hashes, xs, values });
}

// ---------------------------------------------------------------- names and random params
{
  const shapes = proc.SHAPES.map((s) => s.id).concat(['blob']);
  const biomes = proc.LANDSCAPES.map((l) => l.id).concat(['fynbos', 'nowhere']);
  const out = [];
  for (const shape of shapes) for (const biome of biomes) out.push({ shape, biome, names: range(0, 299, 1).map((seed) => names.mountainName(seed, { shape, biome })) });
  const big = [123456789, 999999, 4294967296, -3].map((seed) => ({ seed, name: names.mountainName(seed, { shape: 'horn', biome: 'alpine' }) }));
  write('names', { seeds: 300, sets: out, big, noOpts: range(0, 49, 1).map((s) => names.mountainName(s)) });
  const params = range(0, 199, 1).map((seed) => ({ seed, keep: seed % 3 === 0 ? null : 25 + (seed % 7), params: proc.randomParams(seed, seed % 3 === 0 ? undefined : { minutes: 25 + (seed % 7) }) }));
  write('randomparams', {
    shapes: proc.SHAPES, landscapes: proc.LANDSCAPES, summitTimes: proc.SUMMIT_TIMES, defaults: proc.defaultParams(), params,
  });
}

// ---------------------------------------------------------------- generated mountains
{
  const sets = [];
  for (let seed = 1; seed <= 24; seed++) sets.push(proc.randomParams(seed * 7919, { minutes: [10, 25, 45, 60, 90, 120][seed % 6] }));
  for (const shape of ['cone', 'horn', 'ridge', 'mesa']) {
    for (const [biome, water, summitAt] of [['alpine', true, 'sunrise'], ['desert', false, 'sunset'], ['polar', true, 'starlight']]) {
      sets.push({ name: 'Test ' + shape, minutes: 45, height: 5200, shape, biome, water, summitAt, seed: 11 });
    }
  }
  sets.push(proc.defaultParams());
  sets.push({ id: 'custom-fixed', name: 'A very long mountain name that runs past forty characters', minutes: 0, height: 0, seed: 0, summitAt: 'midday' });
  sets.push({ name: '', minutes: 1000, height: 12000, shape: 'blob', biome: 'nowhere', water: false, summitAt: 'noon', seed: 3.7 });
  sets.push({ name: 'Tiny', minutes: 5.4, height: 299, shape: 'cone', biome: 'savanna', water: true, summitAt: 'sunset', seed: -5 });
  sets.push({ name: 'Glacier', minutes: 19.5, height: 8849, shape: 'ridge', biome: 'glacier', water: false, summitAt: 'sunrise', seed: 123456 });
  sets.push({ name: 'Mid', minutes: 40, height: 2401, shape: 'horn', biome: 'temperate', water: true, village: true, summitAt: 'midday', seed: 1e6 - 1 });
  const out = sets.map((params) => ({ params, mountain: JSON.parse(JSON.stringify(proc.generateMountain(params))) }));
  write('generated', { sets: out });
}
