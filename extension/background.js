/*
 * Summit background worker. Owns the session state, the block rules, the
 * end-of-climb alarm and the toolbar badge. Pages talk to it with
 * runtime.sendMessage({ type: ... }).
 *
 * Runs in two environments: Safari loads it as a non-persistent background
 * page (manifest `background.scripts`, after lib/core.js), other browsers as a
 * service worker that pulls core.js in with importScripts.
 *
 * Invariants:
 *  - Every handler that reads or writes state runs through one promise-chain
 *    lock (`locked`), so concurrent messages and alarms never interleave.
 *  - Block rules exist only while a valid, unfinished session is stored.
 *    Rules go on before a session is stored and come off before it is cleared,
 *    so an interrupted update errs toward a stored session that the next
 *    wake-up finalises, never toward rules with no climb behind them.
 *  - Every wake-up (script load, startup, install, alarm, getState) runs
 *    `reconcile`, which brings rules, alarms and badge in line with storage.
 */
if (typeof importScripts === 'function' && !self.SummitCore) importScripts('lib/core.js');

const C = self.SummitCore;
const api = self.browser || self.chrome;

const END_ALARM = 'summit-end';
const TICK_ALARM = 'summit-tick';
const DEFAULT_SETTINGS = { openTabOnSummit: true };
const MAX_MINUTES = 600;
const MIN_MS = 60000;
const SLACK_MS = 2 * MIN_MS; // tolerance for timer rounding and small clock drift

// ---------------- lock ----------------
let chain = Promise.resolve();
/** Run `fn` after every earlier locked call has settled; returns its result. */
function locked(fn) {
  const run = chain.then(() => fn());
  chain = run.catch(() => {});
  return run;
}

// ---------------- state ----------------
const isPlainObject = (v) => !!v && typeof v === 'object' && Object.prototype.toString.call(v) === '[object Object]';

/**
 * Check a stored session. Returns `{ session, clamped }` (the session pulled
 * in for clock skew when `clamped`), or null when it is not a usable session.
 */
function checkSession(s, now) {
  if (!isPlainObject(s)) return null;
  if (typeof s.id !== 'string' || !s.id) return null;
  if (!Number.isFinite(s.startedAt) || !Number.isFinite(s.endsAt)) return null;
  const span = s.endsAt - s.startedAt;
  if (!(span > 0 && span <= MAX_MINUTES * MIN_MS + SLACK_MS)) return null;
  if (s.endsAt > now + MAX_MINUTES * MIN_MS + SLACK_MS) return null;
  if (!isPlainObject(s.mountain) || typeof s.mountain.id !== 'string' || !s.mountain.id) return null;
  // Clock skew: the time left can never exceed the climb's own length. If the
  // wall clock went backwards, pull the end in so the climb lasts at most its
  // planned length from now.
  const planned = Number.isFinite(s.minutes) && s.minutes > 0 ? Math.min(span, s.minutes * MIN_MS) : span;
  if (s.endsAt - now > planned + SLACK_MS) {
    const endsAt = now + planned;
    return { session: Object.assign({}, s, { endsAt, startedAt: endsAt - span }), clamped: true };
  }
  return { session: s, clamped: false };
}

/** Rules off, alarms off, badge off: the state for no session. */
async function clearBlocking() {
  await applyRules(false);
  await api.alarms.clear(END_ALARM);
  await api.alarms.clear(TICK_ALARM);
  await updateBadge(null);
}

/** Read stored state. An unusable session is removed and its rules lifted. Call inside the lock. */
async function readState() {
  const s = await api.storage.local.get(['session', 'logbook', 'blocklist', 'settings', 'customMountains', 'celebrate']);
  let session = null;
  if (s.session != null) {
    const checked = checkSession(s.session, Date.now());
    if (!checked) {
      if (api.storage.local.remove) await api.storage.local.remove('session');
      else await api.storage.local.set({ session: null });
      await clearBlocking();
    } else {
      session = checked.session;
      if (checked.clamped) await api.storage.local.set({ session });
    }
  }
  return {
    session,
    logbook: Array.isArray(s.logbook) ? s.logbook : [],
    blocklist: Array.isArray(s.blocklist) ? s.blocklist : C.DEFAULT_BLOCKLIST.slice(),
    settings: Object.assign({}, DEFAULT_SETTINGS, isPlainObject(s.settings) ? s.settings : {}),
    customMountains: Array.isArray(s.customMountains) ? s.customMountains : [],
    celebrate: s.celebrate || null,
  };
}

// ---------------- rules, alarms, badge ----------------
const ruleKey = (r) => r.id + '|' + (r.action && r.action.type) + '|' + (r.condition && r.condition.urlFilter);

/**
 * Make the dynamic rules exactly the block rules for `blocklist` (or none).
 * Idempotent: skips the update when the rules already match, and removes the
 * union of existing and new ids so a stale read never causes a duplicate id.
 */
async function applyRules(active, blocklist) {
  const existing = await api.declarativeNetRequest.getDynamicRules();
  const addRules = active ? C.buildBlockRules(blocklist || []) : [];
  const have = existing.map(ruleKey).sort().join('\n');
  const want = addRules.map(ruleKey).sort().join('\n');
  if (have === want) return;
  const removeRuleIds = Array.from(new Set(existing.map((r) => r.id).concat(addRules.map((r) => r.id))));
  await api.declarativeNetRequest.updateDynamicRules({ removeRuleIds, addRules });
}

/** Recreate missing alarms, and move the end alarm if the end time changed. */
async function ensureAlarms(session) {
  const end = await api.alarms.get(END_ALARM);
  const when = end && (end.scheduledTime != null ? end.scheduledTime : end.when);
  if (!end || when !== session.endsAt) api.alarms.create(END_ALARM, { when: session.endsAt });
  const tick = await api.alarms.get(TICK_ALARM);
  if (!tick) api.alarms.create(TICK_ALARM, { periodInMinutes: 1 });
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

// ---------------- handlers (call inside the lock) ----------------
async function startClimb(msg) {
  await reconcile(); // finalise (and log) an expired climb first
  const state = await readState();
  if (state.session) return { ok: false, error: 'already-climbing', state };
  const minutes = Math.round(Number(msg.minutes));
  if (!isPlainObject(msg.mountain) || typeof msg.mountain.id !== 'string' || !msg.mountain.id || !(minutes >= 1 && minutes <= MAX_MINUTES)) {
    return { ok: false, error: 'bad-request' };
  }
  const now = Date.now();
  const session = {
    id: new Date(now).toISOString() + '-' + msg.mountain.id,
    mountain: msg.mountain,
    task: C.cleanTask(msg.task) || undefined,
    minutes,
    startedAt: now,
    endsAt: now + minutes * MIN_MS,
  };
  try {
    // rules and alarms first: a stored session must always be blocking
    await applyRules(true, state.blocklist);
    api.alarms.create(END_ALARM, { when: session.endsAt });
    api.alarms.create(TICK_ALARM, { periodInMinutes: 1 });
    await api.storage.local.set({ session, celebrate: null });
  } catch (err) {
    try { await clearBlocking(); } catch (e) { /* the next reconcile retries */ }
    return { ok: false, error: 'start-failed: ' + String(err && err.message || err) };
  }
  await updateBadge(session);
  return { ok: true, session };
}

/**
 * End the stored climb. With `expectId`, only that climb (compare-and-clear),
 * so a late alarm never ends a newer climb. Rules and alarms go first; the
 * session is cleared only once nothing blocks any more, so a failure here
 * leaves a stored session for the next wake-up to finish.
 */
async function endClimb(status, extra, expectId) {
  const state = await readState();
  const session = state.session;
  if (!session || (expectId && session.id !== expectId)) return { ok: false, error: 'not-climbing' };
  await applyRules(false);
  await api.alarms.clear(END_ALARM);
  await api.alarms.clear(TICK_ALARM);
  const now = Date.now();
  const entry = C.makeLogEntry(session, Math.min(now, session.endsAt), status, extra);
  const logbook = [entry].concat(state.logbook);
  await api.storage.local.set({
    session: null,
    logbook,
    celebrate: status === 'summited' ? entry.id : null,
  });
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

/**
 * Bring rules, alarms and badge in line with stored state after any wake-up:
 * finalise a due climb, re-apply rules and alarms for an active one, and lift
 * any rules left with no climb.
 */
async function reconcile() {
  const state = await readState();
  const s = state.session;
  if (s && C.isDue(s, Date.now())) return endClimb('summited', undefined, s.id);
  if (s) {
    await applyRules(true, state.blocklist);
    await ensureAlarms(s);
    await updateBadge(s);
  } else {
    await clearBlocking();
  }
  return { ok: true };
}

const domains = (v) => (Array.isArray(v) ? v : []).map(C.normalizeDomain).filter(Boolean);

/**
 * Change the blocklist. Preferred form: deltas `{ add: [...], remove: [...] }`
 * applied to the stored list, so two pages never overwrite each other; the
 * older `{ blocklist: [...] }` full-list form still works. Mid-climb the list
 * can only grow.
 */
async function setBlocklist(msg) {
  await reconcile(); // finalise an expired climb so the list unlocks and stale rules go
  const state = await readState();
  let next;
  if (Array.isArray(msg.add) || Array.isArray(msg.remove)) {
    const drop = new Set(domains(msg.remove));
    next = domains(state.blocklist).filter((d) => !drop.has(d)).concat(domains(msg.add));
  } else {
    next = domains(msg.blocklist);
  }
  next = next.filter((d, i) => next.indexOf(d) === i);
  const climbing = !!state.session;
  if (climbing) {
    next = C.mergeBlocklistDuringClimb(state.blocklist, next);
    await applyRules(true, next);
  }
  await api.storage.local.set({ blocklist: next });
  return { ok: true, blocklist: next, locked: climbing };
}

async function handle(msg) {
  switch (msg && msg.type) {
    case 'getState': {
      try { await reconcile(); } catch (e) { report('getState')(e); /* the next wake-up retries */ }
      return { ok: true, state: await readState(), now: Date.now() };
    }
    case 'start': return startClimb(msg);
    case 'turnBack': return endClimb('turned-back', { reachedElevation: msg.reachedElevation, gameTime: msg.gameTime }, typeof msg.id === 'string' ? msg.id : undefined);
    case 'setBlocklist': return setBlocklist(msg);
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

function report(where) {
  return (err) => { try { console.warn('Summit ' + where + ':', err); } catch (e) { /* ignore */ } };
}

api.runtime.onMessage.addListener((msg, sender, sendResponse) => {
  locked(() => handle(msg)).then(sendResponse, (err) => sendResponse({ ok: false, error: String(err && err.message || err) }));
  return true; // keep the channel open for the async response
});

api.alarms.onAlarm.addListener((alarm) => {
  if (alarm.name === END_ALARM || alarm.name === TICK_ALARM) return locked(reconcile).catch(report('alarm'));
});

api.runtime.onStartup.addListener(() => locked(reconcile).catch(report('startup')));
api.runtime.onInstalled.addListener(() => locked(async () => {
  // Seed the default blocklist on a fresh install, and move untouched version-1
  // installs (YouTube only) to the social-media default.
  const { blocklist, blocklistVersion } = await api.storage.local.get(['blocklist', 'blocklistVersion']);
  if ((blocklistVersion || 0) < C.BLOCKLIST_VERSION) {
    await api.storage.local.set({ blocklist: C.migrateBlocklist(blocklist, blocklistVersion), blocklistVersion: C.BLOCKLIST_VERSION });
  }
  await reconcile();
}).catch(report('install')));

// Every load of the background page or worker is a wake-up: Safari may start
// it again without onStartup, after its alarms were lost, or long after a
// climb ended.
locked(reconcile).catch(report('wake'));
