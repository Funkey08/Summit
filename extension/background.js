/*
 * Summit background worker. Owns the session state, the block rules, the
 * end-of-climb alarm and the toolbar badge. Pages talk to it with
 * runtime.sendMessage({ type: ... }).
 *
 * Runs in two environments: Safari loads it as a non-persistent background
 * page (manifest `background.scripts`, after lib/core.js), other browsers as a
 * service worker that pulls core.js in with importScripts.
 */
if (typeof importScripts === 'function' && !self.SummitCore) importScripts('lib/core.js');

const C = self.SummitCore;
const api = self.browser || self.chrome;

const END_ALARM = 'summit-end';
const TICK_ALARM = 'summit-tick';
const DEFAULT_SETTINGS = { openTabOnSummit: true };

async function readState() {
  const s = await api.storage.local.get(['session', 'logbook', 'blocklist', 'settings', 'customMountains', 'celebrate']);
  return {
    session: s.session || null,
    logbook: Array.isArray(s.logbook) ? s.logbook : [],
    blocklist: Array.isArray(s.blocklist) ? s.blocklist : C.DEFAULT_BLOCKLIST.slice(),
    settings: Object.assign({}, DEFAULT_SETTINGS, s.settings || {}),
    customMountains: Array.isArray(s.customMountains) ? s.customMountains : [],
    celebrate: s.celebrate || null,
  };
}

async function applyRules(active, blocklist) {
  const existing = await api.declarativeNetRequest.getDynamicRules();
  await api.declarativeNetRequest.updateDynamicRules({
    removeRuleIds: existing.map((r) => r.id),
    addRules: active ? C.buildBlockRules(blocklist) : [],
  });
}

async function updateBadge(session) {
  try {
    const text = session ? C.badgeText(C.remainingMs(session, Date.now())) : '';
    await api.action.setBadgeText({ text });
    if (text) await api.action.setBadgeBackgroundColor({ color: '#ff6b3d' });
  } catch (e) {
    /* badge support varies; never let it break a climb */
  }
}

async function startClimb(msg) {
  const state = await readState();
  if (state.session && !C.isDue(state.session, Date.now())) {
    return { ok: false, error: 'already-climbing', state };
  }
  const minutes = Math.round(Number(msg.minutes));
  if (!msg.mountain || !msg.mountain.id || !(minutes >= 1 && minutes <= 600)) {
    return { ok: false, error: 'bad-request' };
  }
  const now = Date.now();
  const session = {
    id: new Date(now).toISOString() + '-' + msg.mountain.id,
    mountain: msg.mountain,
    task: C.cleanTask(msg.task) || undefined,
    minutes,
    startedAt: now,
    endsAt: now + minutes * 60000,
  };
  await api.storage.local.set({ session, celebrate: null });
  await applyRules(true, state.blocklist);
  await api.alarms.clear(END_ALARM);
  await api.alarms.clear(TICK_ALARM);
  api.alarms.create(END_ALARM, { when: session.endsAt });
  api.alarms.create(TICK_ALARM, { periodInMinutes: 1 });
  await updateBadge(session);
  return { ok: true, session };
}

async function endClimb(status, extra) {
  const state = await readState();
  const session = state.session;
  if (!session) return { ok: false, error: 'not-climbing' };
  const now = Date.now();
  const entry = C.makeLogEntry(session, Math.min(now, session.endsAt), status, extra);
  const logbook = [entry].concat(state.logbook);
  await api.storage.local.set({
    session: null,
    logbook,
    celebrate: status === 'summited' ? entry.id : null,
  });
  await applyRules(false, state.blocklist);
  await api.alarms.clear(END_ALARM);
  await api.alarms.clear(TICK_ALARM);
  await updateBadge(null);
  if (status === 'summited' && state.settings.openTabOnSummit) await showSummitTab();
  return { ok: true, entry };
}

async function showSummitTab() {
  const url = api.runtime.getURL('pages/summit.html');
  try {
    const tabs = await api.tabs.query({});
    const open = tabs.find((t) => t.url && t.url.startsWith(url));
    if (open) {
      await api.tabs.update(open.id, { active: true });
      return;
    }
  } catch (e) { /* fall through to a new tab */ }
  try { await api.tabs.create({ url: url + '#summit' }); } catch (e) { /* ignore */ }
}

/** Bring rules, alarms and badge in line with stored state after any wake-up. */
async function reconcile() {
  const state = await readState();
  const s = state.session;
  if (s && C.isDue(s, Date.now())) return endClimb('summited');
  if (s) {
    await applyRules(true, state.blocklist);
    const end = await api.alarms.get(END_ALARM);
    if (!end) api.alarms.create(END_ALARM, { when: s.endsAt });
    const tick = await api.alarms.get(TICK_ALARM);
    if (!tick) api.alarms.create(TICK_ALARM, { periodInMinutes: 1 });
  } else {
    await applyRules(false, state.blocklist);
  }
  await updateBadge(s);
  return { ok: true };
}

async function setBlocklist(list) {
  const state = await readState();
  let next = (list || []).map(C.normalizeDomain).filter(Boolean);
  next = next.filter((d, i) => next.indexOf(d) === i);
  const climbing = state.session && !C.isDue(state.session, Date.now());
  if (climbing) next = C.mergeBlocklistDuringClimb(state.blocklist, next);
  await api.storage.local.set({ blocklist: next });
  if (climbing) await applyRules(true, next);
  return { ok: true, blocklist: next, locked: !!climbing };
}

async function handle(msg) {
  switch (msg && msg.type) {
    case 'getState': {
      await reconcileIfDue();
      return { ok: true, state: await readState(), now: Date.now() };
    }
    case 'start': return startClimb(msg);
    case 'turnBack': return endClimb('turned-back', { reachedElevation: msg.reachedElevation, gameTime: msg.gameTime });
    case 'setBlocklist': return setBlocklist(msg.blocklist);
    case 'setSettings': {
      const state = await readState();
      const settings = Object.assign({}, state.settings, msg.settings || {});
      await api.storage.local.set({ settings });
      return { ok: true, settings };
    }
    case 'clearCelebrate': {
      await api.storage.local.set({ celebrate: null });
      return { ok: true };
    }
    case 'saveCustom': {
      const state = await readState();
      const m = msg.mountain;
      if (!m || !m.id) return { ok: false, error: 'bad-request' };
      const list = [m].concat(state.customMountains.filter((x) => x.id !== m.id)).slice(0, 50);
      await api.storage.local.set({ customMountains: list });
      return { ok: true, customMountains: list };
    }
    case 'deleteCustom': {
      const state = await readState();
      const list = state.customMountains.filter((x) => x.id !== msg.id);
      await api.storage.local.set({ customMountains: list });
      return { ok: true, customMountains: list };
    }
    case 'reconcile': return reconcile();
    default: return { ok: false, error: 'unknown-message' };
  }
}

async function reconcileIfDue() {
  const { session } = await api.storage.local.get('session');
  if (session && C.isDue(session, Date.now())) await endClimb('summited');
}

api.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  handle(msg).then(sendResponse, (err) => sendResponse({ ok: false, error: String(err && err.message || err) }));
  return true; // keep the channel open for the async response
});

api.alarms.onAlarm.addListener(async (alarm) => {
  if (alarm.name === END_ALARM) {
    await reconcileIfDue();
  } else if (alarm.name === TICK_ALARM) {
    const { session } = await api.storage.local.get('session');
    if (session && C.isDue(session, Date.now())) await endClimb('summited');
    else await updateBadge(session || null);
  }
});

api.runtime.onStartup.addListener(() => { reconcile(); });
api.runtime.onInstalled.addListener(async () => {
  // Seed the default blocklist on a fresh install, and move untouched version-1
  // installs (YouTube only) to the social-media default.
  const { blocklist, blocklistVersion } = await api.storage.local.get(['blocklist', 'blocklistVersion']);
  if ((blocklistVersion || 0) < C.BLOCKLIST_VERSION) {
    await api.storage.local.set({ blocklist: C.migrateBlocklist(blocklist, blocklistVersion), blocklistVersion: C.BLOCKLIST_VERSION });
  }
  await reconcile();
});
