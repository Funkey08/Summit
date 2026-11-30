import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const C = require('../extension/lib/core.js');

test('normalizeDomain strips scheme, www, path, port and case', () => {
  assert.equal(C.normalizeDomain('https://www.YouTube.com/watch?v=1'), 'youtube.com');
  assert.equal(C.normalizeDomain('m.youtube.com:443/feed'), 'm.youtube.com');
  assert.equal(C.normalizeDomain('*.reddit.com'), 'reddit.com');
  assert.equal(C.normalizeDomain('  news.ycombinator.com  '), 'news.ycombinator.com');
  assert.equal(C.normalizeDomain('not a domain'), null);
  assert.equal(C.normalizeDomain('localhost'), null);
  assert.equal(C.normalizeDomain(''), null);
});

test('expandBlocklist adds aliases once', () => {
  const out = C.expandBlocklist(['youtube.com', 'https://youtube.com', 'example.org']);
  assert.deepEqual(out, ['youtube.com', 'youtu.be', 'youtube-nocookie.com', 'googlevideo.com', 'example.org']);
});

test('buildBlockRules makes hard block rules for every resource type', () => {
  const rules = C.buildBlockRules(['youtube.com']);
  assert.equal(rules.length, 4);
  assert.deepEqual(rules.map((r) => r.id), [1, 2, 3, 4]);
  for (const r of rules) {
    assert.equal(r.action.type, 'block');
    assert.ok(r.condition.resourceTypes.includes('main_frame'));
    assert.ok(r.condition.resourceTypes.includes('media'));
    assert.match(r.condition.urlFilter, /^\|\|[a-z0-9.-]+\^$/);
  }
});

test('blocklist can grow but not shrink during a climb', () => {
  assert.deepEqual(C.mergeBlocklistDuringClimb(['youtube.com'], []), ['youtube.com']);
  assert.deepEqual(C.mergeBlocklistDuringClimb(['youtube.com'], ['reddit.com']), ['youtube.com', 'reddit.com']);
});

test('progress, remaining time and badge text', () => {
  const s = { startedAt: 1000, endsAt: 1000 + 45 * 60000 };
  assert.equal(C.progressAt(s, 1000), 0);
  assert.equal(C.progressAt(s, s.endsAt + 5), 1);
  assert.ok(Math.abs(C.progressAt(s, 1000 + 15 * 60000) - 1 / 3) < 1e-9);
  assert.equal(C.formatRemaining(C.remainingMs(s, 1000)), '45:00');
  assert.equal(C.formatRemaining(90 * 60000 + 5000), '1:30:05');
  assert.equal(C.badgeText(44 * 60000 + 1), '45');
  assert.equal(C.badgeText(30000), '1');
  assert.equal(C.badgeText(0), '');
  assert.equal(C.badgeText(119 * 60000), '1h');
});

test('clock keyframes interpolate and handle camp nights', () => {
  const clock = [[0, 8], [0.45, 14], [0.46, 24.5], [1, 30.5]];
  assert.equal(C.clockHourAt(clock, 0), 8);
  assert.equal(C.clockHourAt(clock, 0.45), 14);
  assert.ok(Math.abs(C.clockHourAt(clock, 0.455) - 19.25) < 1e-9);
  assert.equal(C.clockHourAt(clock, 1), 30.5);
  assert.equal(C.formatClock(30.5), '06:30');
  assert.equal(C.formatClock(23.999), '00:00');
  assert.equal(C.formatClock(21.5), '21:30');
});

test('trailPointAt interpolates position and elevation', () => {
  const pts = [[0, 100, 1000, 1, 0], [10, 50, 2000, 0, 0.5], [20, 0, 3000, 1, 1]];
  const p = C.trailPointAt(pts, 0.25);
  assert.equal(p.x, 5);
  assert.equal(p.y, 75);
  assert.equal(p.elevation, 1500);
  assert.equal(C.trailPointAt(pts, 1).elevation, 3000);
  assert.equal(C.trailPointAt(pts, -1).elevation, 1000);
});

test('camps ahead and behind', () => {
  const camps = [{ name: 'A', t: 0 }, { name: 'B', t: 0.4 }, { name: 'C', t: 0.8 }];
  assert.equal(C.nextCamp(camps, 0).name, 'B');
  assert.equal(C.nextCamp(camps, 0.5).name, 'C');
  assert.equal(C.nextCamp(camps, 0.9), null);
  assert.equal(C.lastCamp(camps, 0.5).name, 'B');
});

test('log entries and stats', () => {
  const session = {
    id: 's1', minutes: 45, startedAt: 0, endsAt: 45 * 60000,
    mountain: { id: 'fuji', name: 'Mt. Fuji', country: 'Japan', elevation: 3776, startElevation: 2305, trail: 'Yoshida Trail', clockEnd: 28.75 },
  };
  const done = C.makeLogEntry(session, 45 * 60000, 'summited');
  assert.equal(done.status, 'summited');
  assert.equal(done.reachedElevation, 3776);
  assert.equal(done.gameTime, '04:45');
  const back = C.makeLogEntry(session, 20 * 60000, 'turned-back', { reachedElevation: 2890.4, gameTime: '01:10' });
  assert.equal(back.status, 'turned-back');
  assert.equal(back.reachedElevation, 2890);
  const stats = C.logbookStats([done, back]);
  assert.equal(stats.peaks, 1);
  assert.equal(stats.metres, (3776 - 2305) + (2890 - 2305));
  assert.equal(stats.minutes, 65);
});

test('rankByDuration orders by closeness', () => {
  const list = [{ id: 'a', minutes: 15 }, { id: 'b', minutes: 45 }, { id: 'c', minutes: 60 }];
  assert.deepEqual(C.rankByDuration(list, 50).map((m) => m.id), ['b', 'c', 'a']);
});

test('site groups: social media is the default, every site normalises', () => {
  const social = C.SITE_GROUPS.find((g) => g.id === 'social');
  assert.ok(social.defaultOn);
  assert.deepEqual(C.DEFAULT_BLOCKLIST, social.sites.map((s) => s[0]));
  for (const g of C.SITE_GROUPS) for (const [d] of g.sites) assert.equal(C.normalizeDomain(d), d);
  assert.ok(C.expandBlocklist(['threads.net']).includes('threads.com'));
});

test('migrateBlocklist upgrades only the untouched version-1 default', () => {
  assert.deepEqual(C.migrateBlocklist(undefined, 0), C.DEFAULT_BLOCKLIST);
  assert.deepEqual(C.migrateBlocklist(['youtube.com'], undefined), C.DEFAULT_BLOCKLIST);
  assert.deepEqual(C.migrateBlocklist(['youtube.com'], 2), ['youtube.com']);
  assert.deepEqual(C.migrateBlocklist(['reddit.com'], 1), ['reddit.com']);
  assert.deepEqual(C.migrateBlocklist([], 1), []);
});

test('cleanTask trims, collapses spaces and caps the length', () => {
  assert.equal(C.cleanTask('  read   ch. 4 \n notes '), 'read ch. 4 notes');
  assert.equal(C.cleanTask(42), '');
  assert.equal(C.cleanTask('x'.repeat(300)).length, 140);
});

test('site groups: social media is on by default and every domain is normalized', () => {
  const social = C.SITE_GROUPS.find((g) => g.id === 'social');
  assert.ok(social && social.defaultOn);
  assert.deepEqual(C.DEFAULT_BLOCKLIST, social.sites.map((s) => s[0]));
  for (const g of C.SITE_GROUPS) for (const [d] of g.sites) assert.equal(C.normalizeDomain(d), d);
  const all = C.SITE_GROUPS.flatMap((g) => g.sites.map((s) => s[0]));
  assert.equal(new Set(all).size, all.length, 'no domain in two groups');
});

test('migrateBlocklist upgrades only an untouched old default', () => {
  assert.deepEqual(C.migrateBlocklist(['youtube.com'], 1), C.DEFAULT_BLOCKLIST);
  assert.deepEqual(C.migrateBlocklist(undefined, undefined), C.DEFAULT_BLOCKLIST);
  assert.deepEqual(C.migrateBlocklist(['youtube.com', 'cnn.com'], 1), ['youtube.com', 'cnn.com']);
  assert.deepEqual(C.migrateBlocklist(['youtube.com'], C.BLOCKLIST_VERSION), ['youtube.com']);
});

test('cleanTask collapses whitespace and caps the length', () => {
  assert.equal(C.cleanTask('  Finish   the\nSTAT139 set  '), 'Finish the STAT139 set');
  assert.equal(C.cleanTask(undefined), '');
  assert.equal(C.cleanTask('x'.repeat(300)).length, 140);
});
