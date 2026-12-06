// Regression tests for the blocking audit of background.js: stale rules after a
// climb, reconcile on every wake, corrupt sessions, failed starts, races and
// clock skew. Uses a stricter fake of the WebExtension API than
// background.test.mjs:
//  - updateDynamicRules rejects duplicate ids (as WebKit and Chrome do) and can
//    be made to fail; storage.set can be made to fail too,
//  - storage and rules survive a "restart" (a new background context), alarms
//    may not,
//  - every await yields to the macrotask queue, so concurrent handlers would
//    interleave without the background's lock.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'extension');
// alarm infos are created inside the VM context; compare them as plain data
const plain = (v) => JSON.parse(JSON.stringify(v));
const tick = () => new Promise((r) => setImmediate(r));
const MIN = 60000;
const fuji = { id: 'fuji', name: 'Mt. Fuji', country: 'Japan', elevation: 3776, startElevation: 2305, trail: 'Yoshida Trail', clockEnd: 28.75 };

function makeWorld(startNow) {
  return {
    now: startNow, store: {}, rules: [], alarms: new Map(),
    failRuleUpdates: 0, failStorageSets: 0, staleRuleReads: 0,
    ruleErrors: [], onSet: null,
  };
}

/** Load core.js + background.js into a fresh context (Safari's background.scripts form). */
function boot(world) {
  const listeners = { message: [], alarm: [], startup: [], installed: [] };
  const badge = { text: '' };
  const tabsCreated = [];
  const browser = {
    storage: { local: {
      async get(keys) {
        await tick();
        const ks = Array.isArray(keys) ? keys : [keys];
        const o = {};
        for (const k of ks) if (k in world.store) o[k] = structuredClone(world.store[k]);
        return o;
      },
      async set(obj) {
        await tick();
        if (world.failStorageSets > 0) { world.failStorageSets--; throw new Error('injected storage failure'); }
        if (world.onSet) world.onSet(obj);
        Object.assign(world.store, structuredClone(obj));
      },
      async remove(keys) {
        await tick();
        for (const k of Array.isArray(keys) ? keys : [keys]) delete world.store[k];
      },
    } },
    declarativeNetRequest: {
      async getDynamicRules() {
        await tick();
        if (world.staleRuleReads > 0) { world.staleRuleReads--; return []; }
        return structuredClone(world.rules);
      },
      async updateDynamicRules({ removeRuleIds, addRules }) {
        await tick();
        if (world.failRuleUpdates > 0) { world.failRuleUpdates--; throw new Error('injected rule failure'); }
        const kept = world.rules.filter((r) => !(removeRuleIds || []).includes(r.id));
        const ids = new Set(kept.map((r) => r.id));
        for (const r of addRules || []) {
          if (ids.has(r.id)) { const e = new Error('Rule with id ' + r.id + ' does not have a unique ID.'); world.ruleErrors.push(e.message); throw e; }
          ids.add(r.id);
        }
        world.rules = kept.concat(structuredClone(addRules || []));
      },
    },
    alarms: {
      create(name, info) { world.alarms.set(name, info); },
      async clear(name) { await tick(); return world.alarms.delete(name); },
      async get(name) { await tick(); return world.alarms.get(name); },
      onAlarm: { addListener(f) { listeners.alarm.push(f); } },
    },
    action: { async setBadgeText({ text }) { badge.text = text; }, async setBadgeBackgroundColor() {} },
    runtime: {
      getURL: (p) => 'safari-web-extension://abc/' + p,
      onMessage: { addListener(f) { listeners.message.push(f); } },
      onStartup: { addListener(f) { listeners.startup.push(f); } },
      onInstalled: { addListener(f) { listeners.installed.push(f); } },
    },
    tabs: { async query() { return []; }, async create(o) { tabsCreated.push(o); }, async update() {} },
  };
  const FakeDate = class extends Date {
    constructor(...a) { super(...(a.length ? a : [world.now])); }
    static now() { return world.now; }
  };
  const quiet = { log() {}, warn() {}, error() {} };
  const ctx = { browser, structuredClone, console: quiet, Date: FakeDate };
  ctx.self = ctx; ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(root, 'lib/core.js'), 'utf8'), ctx);
  vm.runInContext(fs.readFileSync(path.join(root, 'background.js'), 'utf8'), ctx);
  const send = (msg) => new Promise((resolve) => listeners.message[0](msg, {}, resolve));
  return {
    send, badge, tabsCreated,
    // a no-op message goes through the lock, so it resolves once every
    // earlier handler (including the load-time reconcile) has finished
    idle: () => send({ type: 'noop' }),
    fireAlarm: async (name) => { for (const f of listeners.alarm) await f({ name }); },
    install: async () => { for (const f of listeners.installed) await f(); },
    startup: async () => { for (const f of listeners.startup) await f(); },
  };
}

async function climbing(minutes, blocklist) {
  const w = makeWorld(1e12);
  if (blocklist) Object.assign(w.store, { blocklist, blocklistVersion: 2 });
  const bg = boot(w);
  await bg.install();
  const r = await bg.send({ type: 'start', mountain: fuji, minutes });
  assert.equal(r.ok, true);
  return { w, bg, session: r.session };
}

// ---------------- 1. endClimb: rules off before the session is cleared ----------------

test('summit: a failed rule removal keeps the session, and the next wake finishes the job', async () => {
  const { w, bg } = await climbing(15);
  w.now += 16 * MIN;
  w.failRuleUpdates = 1;
  await bg.fireAlarm('summit-end');
  assert.ok(w.store.session, 'session kept while its rules are still on');
  assert.ok(w.rules.length > 0);
  const st = await bg.send({ type: 'getState' });
  assert.equal(st.state.session, null);
  assert.equal(w.rules.length, 0, 'no stale rules');
  assert.equal(w.store.logbook.length, 1);
  assert.equal(w.store.logbook[0].status, 'summited');
  assert.equal(w.alarms.size, 0);
});

test('summit: rules and alarms are gone before session:null is written', async () => {
  const { w, bg } = await climbing(15);
  const seen = [];
  w.onSet = (obj) => { if ('session' in obj && obj.session === null) seen.push({ rules: w.rules.length, alarms: w.alarms.size }); };
  w.now += 15 * MIN;
  await bg.fireAlarm('summit-end');
  assert.deepEqual(seen, [{ rules: 0, alarms: 0 }]);
});

test('turn back: a failed rule removal reports an error and keeps the climb; a retry ends it', async () => {
  const { w, bg } = await climbing(45);
  w.now += 5 * MIN;
  w.failRuleUpdates = 1;
  const r = await bg.send({ type: 'turnBack', reachedElevation: 2500 });
  assert.equal(r.ok, false);
  assert.ok(w.store.session && w.rules.length > 0, 'still a consistent climb');
  const again = await bg.send({ type: 'turnBack', reachedElevation: 2500 });
  assert.equal(again.ok, true);
  assert.equal(w.rules.length, 0);
  assert.equal(w.store.session, null);
  assert.equal(w.store.logbook.length, 1);
});

test('compare-and-clear: end alarm and getState racing at the end time log one summit, one tab', async () => {
  for (let k = 0; k < 8; k++) {
    const { w, bg } = await climbing(15);
    w.now += 15 * MIN;
    const delayed = async (n, f) => { for (let i = 0; i < n; i++) await tick(); return f(); };
    await Promise.all([bg.fireAlarm('summit-end'), delayed(k, () => bg.send({ type: 'getState' })), bg.fireAlarm('summit-tick')]);
    assert.equal(w.store.logbook.length, 1, 'k=' + k);
    assert.equal(bg.tabsCreated.length, 1, 'k=' + k);
    assert.equal(w.rules.length, 0);
    assert.equal(w.ruleErrors.length, 0);
  }
});

test('compare-and-clear: turnBack naming an older climb does not end the current one', async () => {
  const { w, bg } = await climbing(45);
  const r = await bg.send({ type: 'turnBack', id: 'some-older-climb' });
  assert.equal(r.ok, false);
  assert.ok(w.store.session);
  assert.ok(w.rules.length > 0);
});

// ---------------- 2. reconcile on every wake ----------------

test('wake after the end time with alarms lost and no onStartup: summit logged, rules lifted', async () => {
  const { w } = await climbing(25);
  w.alarms.clear(); // Safari quit: storage and dynamic rules persist, alarms do not
  w.now += 3 * 60 * MIN;
  const bg = boot(w); // the background page loads; onStartup is not delivered
  await bg.idle();
  assert.equal(w.rules.length, 0);
  assert.equal(w.store.session, null);
  assert.equal(w.store.logbook.length, 1);
  assert.equal(w.store.logbook[0].status, 'summited');
});

test('wake mid-climb with alarms lost: alarms recreated, rules kept', async () => {
  const { w, session } = await climbing(60);
  const n = w.rules.length;
  w.alarms.clear();
  w.now += 10 * MIN;
  const bg = boot(w);
  await bg.idle();
  assert.equal(w.rules.length, n);
  assert.deepEqual(plain(w.alarms.get('summit-end')), { when: session.endsAt });
  assert.deepEqual(plain(w.alarms.get('summit-tick')), { periodInMinutes: 1 });
  assert.equal(bg.badge.text, '50');
});

test('wake with rules but no session lifts the rules', async () => {
  const w = makeWorld(1e12);
  w.rules = [{ id: 1, priority: 1, action: { type: 'block' }, condition: { urlFilter: '||youtube.com^' } }];
  const bg = boot(w);
  await bg.idle();
  assert.equal(w.rules.length, 0);
});

test('getState re-applies missing rules for an active climb', async () => {
  const { w, bg } = await climbing(45);
  const n = w.rules.length;
  w.rules = [];
  await bg.send({ type: 'getState' });
  assert.equal(w.rules.length, n);
});

test('the tick alarm runs the full reconcile: rules restored, end alarm recreated', async () => {
  const { w, bg, session } = await climbing(45);
  const n = w.rules.length;
  w.rules = [];
  w.alarms.delete('summit-end');
  await bg.fireAlarm('summit-tick');
  assert.equal(w.rules.length, n);
  assert.deepEqual(plain(w.alarms.get('summit-end')), { when: session.endsAt });
});

test('reconcile is idempotent: an active climb with correct rules causes no rule update', async () => {
  const { w, bg } = await climbing(45);
  w.failRuleUpdates = 1; // would throw if reconcile touched the rules
  await bg.fireAlarm('summit-tick');
  await bg.send({ type: 'getState' });
  assert.equal(w.failRuleUpdates, 1);
});

// ---------------- 3. session validation ----------------

const now0 = Date.parse('2026-12-07T00:00:00Z');
const corrupt = {
  'ISO-string times': { id: 'x', mountain: fuji, minutes: 45, startedAt: '2026-12-06T10:00:00Z', endsAt: '2026-12-06T10:45:00Z' },
  'missing times': { id: 'y', mountain: fuji },
  'a string': 'garbage',
  'an array': [1, 2, 3],
  'no mountain': { id: 'z', minutes: 45, startedAt: now0, endsAt: now0 + 45 * MIN },
  'mountain without id': { id: 'z', mountain: { name: 'Fuji' }, minutes: 45, startedAt: now0, endsAt: now0 + 45 * MIN },
  'longer than 600 min': { id: 'z', mountain: fuji, minutes: 45, startedAt: now0, endsAt: now0 + 900 * MIN },
  'ends before it starts': { id: 'z', mountain: fuji, minutes: 45, startedAt: now0, endsAt: now0 - MIN },
  'ends a day from now': { id: 'z', mountain: fuji, minutes: 45, startedAt: now0 + 24 * 60 * MIN, endsAt: now0 + 24 * 60 * MIN + 45 * MIN },
  'NaN end': { id: 'z', mountain: fuji, minutes: 45, startedAt: now0, endsAt: NaN },
};

for (const [label, bad] of Object.entries(corrupt)) {
  test('a corrupt session (' + label + ') is dropped: no rules, no session, new climbs allowed', async () => {
    const w = makeWorld(now0);
    Object.assign(w.store, { session: bad, blocklist: ['youtube.com'], blocklistVersion: 2 });
    w.rules = [{ id: 1, priority: 1, action: { type: 'block' }, condition: { urlFilter: '||youtube.com^' } }];
    const bg = boot(w);
    await bg.install();
    assert.equal(w.rules.length, 0, 'rules lifted');
    assert.ok(!('session' in w.store), 'session key removed');
    assert.equal(w.alarms.size, 0);
    const st = await bg.send({ type: 'getState' });
    assert.equal(st.state.session, null);
    const s = await bg.send({ type: 'start', mountain: fuji, minutes: 15 });
    assert.equal(s.ok, true);
    assert.ok(w.rules.length > 0);
  });
}

test('a valid stored session survives validation', async () => {
  const w = makeWorld(now0);
  const good = { id: 'g', mountain: fuji, minutes: 45, startedAt: now0 - 5 * MIN, endsAt: now0 + 40 * MIN };
  Object.assign(w.store, { session: good, blocklist: ['youtube.com'], blocklistVersion: 2 });
  const bg = boot(w);
  await bg.idle();
  assert.deepEqual(w.store.session, good);
  assert.ok(w.rules.length > 0);
});

// ---------------- 4. startClimb: rules first, roll back on failure ----------------

test('start: a failed rule update stores no session and leaves nothing behind; a retry works', async () => {
  const w = makeWorld(1e12);
  const bg = boot(w);
  await bg.install();
  w.failRuleUpdates = 1;
  const r = await bg.send({ type: 'start', mountain: fuji, minutes: 45 });
  assert.equal(r.ok, false);
  assert.ok(!w.store.session, 'no session stored');
  assert.equal(w.rules.length, 0);
  assert.equal(w.alarms.size, 0);
  const again = await bg.send({ type: 'start', mountain: fuji, minutes: 45 });
  assert.equal(again.ok, true);
  assert.ok(w.rules.length > 0);
});

test('start: a failed session write rolls the rules and alarms back', async () => {
  const w = makeWorld(1e12);
  const bg = boot(w);
  await bg.install();
  w.failStorageSets = 1;
  const r = await bg.send({ type: 'start', mountain: fuji, minutes: 45 });
  assert.equal(r.ok, false);
  assert.ok(!w.store.session);
  assert.equal(w.rules.length, 0);
  assert.equal(w.alarms.size, 0);
});

test('start: rules and alarms exist by the time the session is stored', async () => {
  const w = makeWorld(1e12);
  const bg = boot(w);
  await bg.install();
  const seen = [];
  w.onSet = (obj) => { if (obj.session) seen.push({ rules: w.rules.length, end: w.alarms.has('summit-end') }); };
  await bg.send({ type: 'start', mountain: fuji, minutes: 45 });
  assert.equal(seen.length, 1);
  assert.ok(seen[0].rules > 0 && seen[0].end);
});

// ---------------- 5. serialisation, idempotent rules, blocklist deltas ----------------

test('two full-list blocklist additions at once during a climb both land, without rule errors', async () => {
  const { w, bg } = await climbing(45, ['youtube.com']);
  await Promise.all([
    bg.send({ type: 'setBlocklist', blocklist: ['youtube.com', 'netflix.com'] }),
    bg.send({ type: 'setBlocklist', blocklist: ['youtube.com', 'twitch.tv'] }),
  ]);
  assert.ok(w.store.blocklist.includes('netflix.com') && w.store.blocklist.includes('twitch.tv'));
  const filters = w.rules.map((r) => r.condition.urlFilter);
  assert.ok(filters.includes('||netflix.com^') && filters.includes('||twitch.tv^'));
  assert.equal(w.ruleErrors.length, 0);
});

test('blocklist deltas from two pages at once merge against fresh storage', async () => {
  const w = makeWorld(1e12);
  Object.assign(w.store, { blocklist: ['youtube.com', 'reddit.com'], blocklistVersion: 2 });
  const bg = boot(w);
  await bg.install();
  await Promise.all([
    bg.send({ type: 'setBlocklist', add: ['netflix.com'] }),
    bg.send({ type: 'setBlocklist', remove: ['reddit.com'] }),
    bg.send({ type: 'setBlocklist', add: ['Twitch.tv'] }),
  ]);
  assert.deepEqual(w.store.blocklist, ['youtube.com', 'netflix.com', 'twitch.tv']);
  assert.equal(w.rules.length, 0, 'no climb, no rules');
});

test('blocklist deltas during a climb can add but not remove', async () => {
  const { w, bg } = await climbing(45, ['youtube.com', 'reddit.com']);
  const r = await bg.send({ type: 'setBlocklist', remove: ['reddit.com'], add: ['netflix.com'] });
  assert.equal(r.locked, true);
  assert.deepEqual(w.store.blocklist, ['youtube.com', 'reddit.com', 'netflix.com']);
  assert.ok(w.rules.some((x) => x.condition.urlFilter === '||netflix.com^'));
  assert.ok(w.rules.some((x) => x.condition.urlFilter === '||reddit.com^'));
});

test('applyRules survives a stale rule read without duplicate-id errors', async () => {
  const { w, bg } = await climbing(45, ['youtube.com']);
  w.staleRuleReads = 1; // getDynamicRules misses the rules that are installed
  const r = await bg.send({ type: 'setBlocklist', add: ['netflix.com'] });
  assert.equal(r.ok, true);
  assert.equal(w.ruleErrors.length, 0);
  const ids = w.rules.map((x) => x.id);
  assert.equal(new Set(ids).size, ids.length);
  assert.ok(w.rules.some((x) => x.condition.urlFilter === '||netflix.com^'));
});

test('start and turnBack racing leave a consistent state', async () => {
  const w = makeWorld(1e12);
  const bg = boot(w);
  await bg.install();
  await bg.send({ type: 'start', mountain: fuji, minutes: 45 });
  const [tb, st] = await Promise.all([
    bg.send({ type: 'turnBack' }),
    bg.send({ type: 'start', mountain: fuji, minutes: 15 }),
  ]);
  assert.equal(tb.ok, true);
  assert.equal(st.ok, true);
  assert.equal(w.store.session.minutes, 15);
  assert.ok(w.rules.length > 0);
  assert.equal(w.ruleErrors.length, 0);
  assert.equal(w.store.logbook.length, 1);
});

// ---------------- 6. start and setBlocklist finalise an expired climb first ----------------

test('start after a due but unfinalised climb logs its summit first', async () => {
  const { w, bg } = await climbing(15);
  w.alarms.clear();
  w.now += 20 * MIN;
  const r = await bg.send({ type: 'start', mountain: fuji, minutes: 25 });
  assert.equal(r.ok, true);
  assert.equal(w.store.logbook.length, 1);
  assert.equal(w.store.logbook[0].status, 'summited');
  assert.equal(w.store.session.minutes, 25);
});

test('setBlocklist with a due but unfinalised climb finalises it and lifts its rules', async () => {
  const { w, bg } = await climbing(15);
  w.alarms.clear();
  w.now += 30 * MIN;
  const r = await bg.send({ type: 'setBlocklist', blocklist: [] });
  assert.equal(r.locked, false);
  assert.deepEqual(w.store.blocklist, []);
  assert.equal(w.rules.length, 0);
  assert.equal(w.store.session, null);
  assert.equal(w.store.logbook.length, 1);
});

// ---------------- 7. clock skew ----------------

test('a climb whose end is further away than its length (clock went back) is clamped', async () => {
  const w = makeWorld(now0);
  // stored when the clock read one hour ahead
  const skewed = { id: 's', mountain: fuji, minutes: 45, startedAt: now0 + 60 * MIN, endsAt: now0 + 105 * MIN };
  Object.assign(w.store, { session: skewed, blocklist: ['youtube.com'], blocklistVersion: 2 });
  w.alarms.set('summit-end', { when: skewed.endsAt });
  const bg = boot(w);
  await bg.idle();
  assert.equal(w.store.session.endsAt, now0 + 45 * MIN);
  assert.equal(w.store.session.startedAt, now0);
  assert.deepEqual(plain(w.alarms.get('summit-end')), { when: now0 + 45 * MIN });
  assert.ok(w.rules.length > 0);
  w.now += 45 * MIN;
  await bg.fireAlarm('summit-end');
  assert.equal(w.store.session, null);
  assert.equal(w.rules.length, 0);
});

test('a small clock drift inside the slack is left alone', async () => {
  const w = makeWorld(now0);
  const s = { id: 's', mountain: fuji, minutes: 45, startedAt: now0 + 30000, endsAt: now0 + 30000 + 45 * MIN };
  Object.assign(w.store, { session: s, blocklist: ['youtube.com'], blocklistVersion: 2 });
  const bg = boot(w);
  await bg.idle();
  assert.deepEqual(w.store.session, s);
});
