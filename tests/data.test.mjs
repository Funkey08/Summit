// Shipped mountain data must follow docs/mountain-schema.md (the renderer's contract).
// tools/mountains/validate.py is the full check; this keeps the main invariants under `node --test tests/`.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const dataDir = path.join(here, '..', 'extension', 'data');
const mountainDir = path.join(dataDir, 'mountains');
const N = 401;

const readJson = (p) => JSON.parse(readFileSync(p, 'utf8'));
const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
const files = existsSync(mountainDir) ? readdirSync(mountainDir).filter((f) => f.endsWith('.json')).sort() : [];

test('catalog lists every shipped mountain and agrees with the files', () => {
  const catalog = readJson(path.join(dataDir, 'catalog.json'));
  assert.equal(catalog.schema, 1);
  assert.ok(Array.isArray(catalog.mountains) && catalog.mountains.length > 0);
  const ids = catalog.mountains.map((e) => e.id);
  assert.equal(new Set(ids).size, ids.length, 'catalog ids are unique');
  assert.deepEqual([...ids].sort(), files.map((f) => f.replace(/\.json$/, '')).sort());
  for (const e of catalog.mountains) {
    const m = readJson(path.join(mountainDir, e.id + '.json'));
    for (const k of ['name', 'country', 'region', 'lat', 'lon', 'elevation', 'minutes', 'biome']) {
      assert.equal(e[k], m[k], `${e.id}.${k}`);
    }
    assert.equal(e.trail, m.trail.name, `${e.id}.trail`);
    assert.equal(e.view, m.view.name, `${e.id}.view`);
    assert.equal(e.startElevation, m.trail.camps[0].elevation, `${e.id}.startElevation`);
    assert.equal(e.clockStart, m.trail.clock[0][1], `${e.id}.clockStart`);
    assert.equal(e.clockEnd, m.trail.clock[m.trail.clock.length - 1][1], `${e.id}.clockEnd`);
  }
});

test('the eight starter peaks are shipped', () => {
  const ids = files.map((f) => f.replace(/\.json$/, ''));
  for (const id of ['table-mountain', 'half-dome', 'fuji', 'matterhorn', 'rainier', 'robson', 'kilimanjaro', 'everest']) {
    assert.ok(ids.includes(id), `missing ${id}`);
  }
});

for (const file of files) {
  test(`mountain ${file} follows the schema`, () => {
    const m = readJson(path.join(mountainDir, file));
    assert.equal(m.schema, 1);
    assert.equal(m.id + '.json', file);
    assert.equal(m.custom, false);
    assert.ok(isNum(m.elevation) && m.elevation > 0);

    // projection and layout targets
    const p = m.projection;
    assert.ok(Math.abs(p.pxPerDegX - 1600 / p.fov) < 0.02, 'pxPerDegX = 1600 / fov');
    const ex = p.pxPerDegY / p.pxPerDegX;
    assert.ok(ex >= 1 - 1e-6 && ex <= 2.2 + 1e-6, `exaggeration ${ex}`);
    assert.ok(p.horizonY >= 600 && p.horizonY <= 700, `horizonY ${p.horizonY}`);
    assert.ok(m.summit.x >= 560 && m.summit.x <= 1040, `summit.x ${m.summit.x}`);
    assert.ok(m.summit.y >= 230 && m.summit.y <= 320, `summit.y ${m.summit.y}`);

    // layers: 3-5, far to near, 401 finite samples inside the frame
    assert.ok(m.layers.length >= 3 && m.layers.length <= 5);
    m.layers.forEach((L, i) => {
      assert.equal(L.ridge.length, N, `layer ${i} length`);
      assert.ok(L.ridge.every((y) => isNum(y) && y >= 0 && y <= 900), `layer ${i} values`);
      if (i > 0) assert.ok(m.layers[i - 1].km[0] >= L.km[1] - 1e-9, 'layers run far to near');
    });
    assert.ok(Number.isInteger(m.peakLayer) && m.peakLayer >= 0 && m.peakLayer < m.layers.length);
    const peakMin = Math.min(...m.layers[m.peakLayer].ridge);
    assert.ok(Math.abs(peakMin - m.summit.y) <= 20, `peak ridge min ${peakMin} vs summit ${m.summit.y}`);
    const near = m.layers[m.layers.length - 1].ridge;
    assert.ok(near.some((y) => y < 899), 'nearest layer enters the frame and fills to the bottom edge');

    if (m.snow) {
      assert.equal(m.snow.lower.length, N);
      assert.ok(m.snow.lower.every((y) => y === null || isNum(y)));
    }
    if (m.water) assert.ok(isNum(m.water.y) && m.water.y > 0 && m.water.y < 900);

    // trail
    const pts = m.trail.points;
    assert.ok(pts.length >= 120 && pts.length <= 400, `points ${pts.length}`);
    assert.ok(['OpenStreetMap', 'waypoints'].includes(m.trail.source));
    for (const q of pts) {
      assert.equal(q.length, 5);
      assert.ok(q.every(isNum));
      assert.ok(q[3] === 0 || q[3] === 1);
    }
    assert.equal(pts[0][4], 0);
    assert.equal(pts[pts.length - 1][4], 1);
    for (let k = 1; k < pts.length; k++) assert.ok(pts[k][4] >= pts[k - 1][4], 't never decreases');
    const last = pts[pts.length - 1];
    assert.ok(Math.hypot(last[0] - m.summit.x, last[1] - m.summit.y) <= 25, 'trail ends at the summit');
    assert.ok(Math.abs(last[2] - m.elevation) <= 0.015 * m.elevation, 'trail ends at the summit height');

    const camps = m.trail.camps;
    assert.equal(camps[0].t, 0);
    for (let k = 1; k < camps.length; k++) assert.ok(camps[k].t >= camps[k - 1].t && camps[k].t <= 1);
    const c0 = camps[0].elevation;
    assert.ok(Math.abs(pts[0][2] - c0) <= Math.max(60, 0.05 * c0), `trail starts at ${pts[0][2]} m, camp ${c0} m`);

    const clock = m.trail.clock;
    assert.equal(clock[0][0], 0);
    assert.equal(clock[clock.length - 1][0], 1);
    for (let k = 1; k < clock.length; k++) {
      assert.ok(clock[k][0] >= clock[k - 1][0], 'clock t non-decreasing');
      assert.ok(clock[k][1] >= clock[k - 1][1], 'clock hours non-decreasing');
    }
    assert.match(m.trail.date, /^(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/);
    assert.ok(Array.isArray(m.attribution) && m.attribution.length > 0);
  });
}
