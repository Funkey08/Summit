// Product rules for picking a climb: six time categories, every shipped peak in
// exactly one, flags from country codes, and the sketchbook's "Surprise me".
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const C = require('../extension/lib/core.js');
const here = path.dirname(fileURLToPath(import.meta.url));
const catalog = JSON.parse(fs.readFileSync(path.join(here, '..', 'extension', 'data', 'catalog.json'), 'utf8')).mountains;

test('durations: six categories, and any minute count maps to the nearest', () => {
  assert.deepEqual(C.DURATIONS, [15, 25, 45, 60, 90, 120]);
  assert.equal(C.durationCategory(50), 45);
  assert.equal(C.durationCategory(75), 60);
  assert.equal(C.durationCategory(500), 120);
  assert.equal(C.durationCategory(1), 15);
});

test('every catalog peak sits in a category and carries a country code', () => {
  for (const m of catalog) {
    assert.ok(C.DURATIONS.includes(m.minutes), m.id + ' minutes ' + m.minutes);
    assert.match(m.countryCode, /^[A-Z]{2}$/, m.id);
  }
});

test('peaksForDuration keeps to one category, shortest climb first', () => {
  const list = C.peaksForDuration(catalog, 45);
  assert.ok(list.length >= 1);
  assert.ok(list.every((m) => m.minutes === 45));
  for (let i = 1; i < list.length; i++) {
    const gain = (m) => m.elevation - m.startElevation;
    assert.ok(gain(list[i - 1]) <= gain(list[i]));
  }
  assert.deepEqual(C.peaksForDuration(catalog, 33), []);
});

test('flagEmoji builds regional-indicator pairs and refuses bad codes', () => {
  assert.equal(C.flagEmoji('NP'), '\u{1F1F3}\u{1F1F5}');
  assert.equal(C.flagEmoji('aq'), '\u{1F1E6}\u{1F1F6}');
  assert.equal(C.flagEmoji(''), '');
  assert.equal(C.flagEmoji('USA'), '');
});

test('mountain names are deterministic, varied and built from real words', async () => {
  const { mountainName } = await import('../extension/lib/names.js');
  assert.equal(mountainName(42, { shape: 'horn', biome: 'alpine' }), mountainName(42, { shape: 'horn', biome: 'alpine' }));
  const names = new Set();
  for (let i = 0; i < 200; i++) names.add(mountainName(i, { shape: ['horn', 'cone', 'ridge', 'mesa'][i % 4], biome: 'alpine' }));
  assert.ok(names.size > 120, 'only ' + names.size + ' distinct names in 200');
  for (const n of names) assert.match(n, /^[A-ZÀ-Ý][\p{L}' -]+$/u, n);
});

test('Surprise me changes everything except the session length, and the result builds', async () => {
  const { randomParams, generateMountain, SHAPES, LANDSCAPES, SUMMIT_TIMES } = await import('../extension/lib/procedural.js');
  const a = randomParams(1, { minutes: 37 });
  const b = randomParams(2, { minutes: 37 });
  assert.equal(a.minutes, 37);
  assert.notDeepEqual(a, b);
  assert.deepEqual(randomParams(1, { minutes: 37 }), a, 'seeded');
  const seen = { shape: new Set(), biome: new Set(), summitAt: new Set() };
  for (let i = 0; i < 300; i++) {
    const p = randomParams(i, { minutes: 25 });
    seen.shape.add(p.shape); seen.biome.add(p.biome); seen.summitAt.add(p.summitAt);
    assert.ok(p.height >= 500 && p.height <= 8849, 'height ' + p.height);
    assert.ok(p.name.length > 2);
  }
  assert.equal(seen.shape.size, SHAPES.length);
  assert.equal(seen.biome.size, LANDSCAPES.length);
  assert.equal(seen.summitAt.size, SUMMIT_TIMES.length);
  const m = generateMountain(Object.assign({ id: 'custom-test' }, a));
  assert.equal(m.name, a.name);
  assert.equal(m.minutes, 37);
  assert.equal(m.layers[m.peakLayer].ridge.length, 401);
});
