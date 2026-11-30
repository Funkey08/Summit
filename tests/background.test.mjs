// Runs background.js inside a VM with a fake WebExtension API, to check the
// session lifecycle: start -> rules on -> alarm -> summit -> rules off -> logbook.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { fileURLToPath } from 'node:url';

const root = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'extension');

function makeEnv(startNow) {
  let now = startNow;
  const store = {};
  let rules = [];
  const alarms = new Map();
  const listeners = { message: [], alarm: [], startup: [], installed: [] };
  const badge = { text: '' };
  const tabsCreated = [];
  const browser = {
    storage: { local: {
      async get(keys) {
        const ks = Array.isArray(keys) ? keys : [keys];
        const o = {};
        for (const k of ks) if (k in store) o[k] = structuredClone(store[k]);
        return o;
      },
      async set(obj) { Object.assign(store, structuredClone(obj)); },
    } },
    declarativeNetRequest: {
      async getDynamicRules() { return rules.slice(); },
      async updateDynamicRules({ removeRuleIds, addRules }) {
        rules = rules.filter((r) => !removeRuleIds.includes(r.id)).concat(addRules || []);
      },
    },
    alarms: {
      create(name, info) { alarms.set(name, info); },
      async clear(name) { return alarms.delete(name); },
      async get(name) { return alarms.get(name); },
      onAlarm: { addListener(f) { listeners.alarm.push(f); } },
    },
    action: {
      async setBadgeText({ text }) { badge.text = text; },
      async setBadgeBackgroundColor() {},
    },
    runtime: {
      getURL: (p) => 'safari-web-extension://abc/' + p,
      onMessage: { addListener(f) { listeners.message.push(f); } },
      onStartup: { addListener(f) { listeners.startup.push(f); } },
      onInstalled: { addListener(f) { listeners.installed.push(f); } },
    },
    tabs: {
      async query() { return []; },
      async create(o) { tabsCreated.push(o); },
      async update() {},
    },
  };
  const FakeDate = class extends Date {
    constructor(...a) { super(...(a.length ? a : [now])); }
    static now() { return now; }
  };
  const ctx = {
    browser, structuredClone, console, Date: FakeDate,
    importScripts: (...files) => { for (const f of files) vm.runInContext(fs.readFileSync(path.join(root, f), 'utf8'), ctx); },
  };
  ctx.self = ctx;
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(root, 'background.js'), 'utf8'), ctx);
  const send = (msg) => new Promise((resolve) => listeners.message[0](msg, {}, resolve));
  return {
    send, store, badge, alarms, tabsCreated,
    get rules() { return rules; },
    advance(ms) { now += ms; },
    fireAlarm: async (name) => { for (const f of listeners.alarm) await f({ name }); },
    install: async () => { for (const f of listeners.installed) await f(); },
    seed(obj) { Object.assign(store, structuredClone(obj)); },
  };
}

const fuji = { id: 'fuji', name: 'Mt. Fuji', country: 'Japan', elevation: 3776, startElevation: 2305, trail: 'Yoshida Trail', clockEnd: 28.75 };

test('install seeds the social-media blocklist and no rules', async () => {
  const env = makeEnv(1_000_000);
  await env.install();
  for (const d of ['instagram.com', 'tiktok.com', 'x.com', 'facebook.com', 'reddit.com', 'youtube.com']) {
    assert.ok(env.store.blocklist.includes(d), d);
  }
  assert.equal(env.store.blocklistVersion, 2);
  assert.equal(env.rules.length, 0);
});

test('an untouched version-1 install moves to the social-media default', async () => {
  const env = makeEnv(1_000_000);
  env.seed({ blocklist: ['youtube.com'] });
  await env.install();
  assert.ok(env.store.blocklist.includes('instagram.com'));
  assert.equal(env.store.blocklistVersion, 2);
});

test('an edited version-1 blocklist is kept as the user left it', async () => {
  const env = makeEnv(1_000_000);
  env.seed({ blocklist: ['youtube.com', 'news.ycombinator.com'] });
  await env.install();
  assert.deepEqual(env.store.blocklist, ['youtube.com', 'news.ycombinator.com']);
  // and a later update does not touch it again
  env.seed({ blocklist: ['youtube.com'] });
  await env.install();
  assert.deepEqual(env.store.blocklist, ['youtube.com']);
});

test('a full climb blocks social media, then summits into the logbook', async () => {
  const env = makeEnv(1_000_000);
  await env.install();
  env.seed({ blocklist: ['youtube.com'] });
  const r = await env.send({ type: 'start', mountain: fuji, minutes: 45, task: '  Finish the   problem set  ' });
  assert.equal(r.ok, true);
  assert.equal(r.session.task, 'Finish the problem set');
  assert.ok(env.rules.some((x) => x.condition.urlFilter === '||youtube.com^' && x.action.type === 'block'));
  assert.ok(env.rules.some((x) => x.condition.urlFilter === '||googlevideo.com^'));
  assert.equal(env.badge.text, '45');
  assert.ok(env.alarms.has('summit-end'));

  // a second start while climbing is refused
  const again = await env.send({ type: 'start', mountain: fuji, minutes: 15 });
  assert.equal(again.ok, false);

  // the blocklist cannot shrink mid-climb, but can grow
  const shrink = await env.send({ type: 'setBlocklist', blocklist: [] });
  assert.deepEqual(shrink.blocklist, ['youtube.com']);
  const grow = await env.send({ type: 'setBlocklist', blocklist: ['youtube.com', 'reddit.com'] });
  assert.deepEqual(grow.blocklist, ['youtube.com', 'reddit.com']);
  assert.ok(env.rules.some((x) => x.condition.urlFilter === '||reddit.com^'));

  env.advance(20 * 60000);
  await env.fireAlarm('summit-tick');
  assert.equal(env.badge.text, '25');

  env.advance(25 * 60000);
  await env.fireAlarm('summit-end');
  assert.equal(env.store.session, null);
  assert.equal(env.rules.length, 0);
  assert.equal(env.badge.text, '');
  assert.equal(env.store.logbook.length, 1);
  assert.equal(env.store.logbook[0].status, 'summited');
  assert.equal(env.store.logbook[0].gameTime, '04:45');
  assert.equal(env.store.logbook[0].task, 'Finish the problem set');
  assert.equal(env.store.celebrate, env.store.logbook[0].id);
  assert.equal(env.tabsCreated.length, 1);
});

test('turning back ends the climb without a stamp and lifts the block', async () => {
  const env = makeEnv(5_000_000);
  await env.install();
  await env.send({ type: 'start', mountain: fuji, minutes: 45 });
  env.advance(10 * 60000);
  const r = await env.send({ type: 'turnBack', reachedElevation: 2650, gameTime: '23:10' });
  assert.equal(r.ok, true);
  assert.equal(r.entry.status, 'turned-back');
  assert.equal(r.entry.reachedElevation, 2650);
  assert.equal(env.rules.length, 0);
  assert.equal(env.store.celebrate, null);
});

test('getState after the end time finalises a climb the alarm missed', async () => {
  const env = makeEnv(9_000_000);
  await env.install();
  await env.send({ type: 'start', mountain: fuji, minutes: 15 });
  env.advance(16 * 60000);
  const r = await env.send({ type: 'getState' });
  assert.equal(r.state.session, null);
  assert.equal(r.state.logbook[0].status, 'summited');
  assert.equal(env.rules.length, 0);
});

test('bad start requests are rejected', async () => {
  const env = makeEnv(1);
  assert.equal((await env.send({ type: 'start', mountain: fuji, minutes: 0 })).ok, false);
  assert.equal((await env.send({ type: 'start', minutes: 30 })).ok, false);
  assert.equal((await env.send({ type: 'nope' })).ok, false);
});
