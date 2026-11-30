/*
 * Summit core: pure logic shared by the background worker (importScripts),
 * extension pages (import '../lib/core.js' then globalThis.SummitCore) and
 * Node tests (require). No DOM, no browser APIs.
 */
(function (root) {
  'use strict';

  /**
   * Sites offered in Settings, grouped. A group with `defaultOn` is blocked on a
   * fresh install. Users can toggle any site and add their own.
   */
  const SITE_GROUPS = [
    { id: 'social', label: 'Social media', defaultOn: true, sites: [
      ['instagram.com', 'Instagram'], ['tiktok.com', 'TikTok'], ['x.com', 'X (Twitter)'],
      ['facebook.com', 'Facebook'], ['reddit.com', 'Reddit'], ['youtube.com', 'YouTube'],
      ['snapchat.com', 'Snapchat'], ['threads.net', 'Threads'], ['pinterest.com', 'Pinterest'],
      ['linkedin.com', 'LinkedIn'], ['tumblr.com', 'Tumblr'], ['bsky.app', 'Bluesky'],
      ['mastodon.social', 'Mastodon'], ['discord.com', 'Discord'],
    ] },
    { id: 'video', label: 'Video and streaming', sites: [
      ['netflix.com', 'Netflix'], ['twitch.tv', 'Twitch'], ['primevideo.com', 'Prime Video'],
      ['disneyplus.com', 'Disney+'], ['max.com', 'Max'], ['hulu.com', 'Hulu'],
    ] },
    { id: 'news', label: 'News', sites: [
      ['news.ycombinator.com', 'Hacker News'], ['nytimes.com', 'New York Times'], ['cnn.com', 'CNN'],
      ['bbc.com', 'BBC'], ['theguardian.com', 'The Guardian'], ['cbc.ca', 'CBC'],
    ] },
    { id: 'shopping', label: 'Shopping', sites: [
      ['amazon.com', 'Amazon'], ['ebay.com', 'eBay'], ['etsy.com', 'Etsy'],
      ['temu.com', 'Temu'], ['shein.com', 'Shein'], ['aliexpress.com', 'AliExpress'],
    ] },
  ];

  const DEFAULT_BLOCKLIST = [].concat(...SITE_GROUPS.filter((g) => g.defaultOn).map((g) => g.sites.map((s) => s[0])));
  /** Version 1 shipped with YouTube alone as the default. */
  const LEGACY_DEFAULT_BLOCKLIST = ['youtube.com'];
  const BLOCKLIST_VERSION = 2;

  /** Domains that must be blocked together for a site to be truly unreachable. */
  const ALIASES = {
    'youtube.com': ['youtube.com', 'youtu.be', 'youtube-nocookie.com', 'googlevideo.com'],
    'twitter.com': ['twitter.com', 'x.com', 't.co'],
    'x.com': ['x.com', 'twitter.com', 't.co'],
    'reddit.com': ['reddit.com', 'redd.it', 'redditmedia.com'],
    'instagram.com': ['instagram.com', 'cdninstagram.com'],
    'facebook.com': ['facebook.com', 'fb.com', 'fbcdn.net', 'messenger.com'],
    'tiktok.com': ['tiktok.com', 'tiktokcdn.com', 'tiktokv.com'],
    'threads.net': ['threads.net', 'threads.com'],
    'pinterest.com': ['pinterest.com', 'pinimg.com'],
    'bsky.app': ['bsky.app', 'bsky.social'],
    'discord.com': ['discord.com', 'discord.gg', 'discordapp.com'],
    'twitch.tv': ['twitch.tv', 'ttvnw.net'],
  };

  /**
   * Upgrade a stored blocklist to the current defaults. Untouched installs of
   * version 1 (YouTube only) move to the social-media default; anything the
   * user edited is kept as it is.
   */
  function migrateBlocklist(stored, version) {
    if (!Array.isArray(stored)) return DEFAULT_BLOCKLIST.slice();
    if ((version || 1) < 2 && stored.length === LEGACY_DEFAULT_BLOCKLIST.length
      && stored.every((d, i) => d === LEGACY_DEFAULT_BLOCKLIST[i])) return DEFAULT_BLOCKLIST.slice();
    return stored.slice();
  }

  /** A short, single-line task for the notebook entry ('' when absent). */
  function cleanTask(task) {
    if (typeof task !== 'string') return '';
    return task.replace(/\s+/g, ' ').trim().slice(0, 140);
  }

  const RESOURCE_TYPES = [
    'main_frame', 'sub_frame', 'stylesheet', 'script', 'image', 'font',
    'xmlhttprequest', 'ping', 'media', 'websocket', 'other',
  ];

  /**
   * Turn user input ("https://www.YouTube.com/watch?v=1") into a bare domain
   * ("youtube.com"). Returns null when the input is not a plausible domain.
   */
  function normalizeDomain(input) {
    if (typeof input !== 'string') return null;
    let s = input.trim().toLowerCase();
    if (!s) return null;
    s = s.replace(/^[a-z][a-z0-9+.-]*:\/\//, '');
    s = s.split(/[/?#]/)[0];
    s = s.split('@').pop();
    s = s.replace(/:\d+$/, '');
    s = s.replace(/^\*\./, '').replace(/^www\./, '').replace(/\.$/, '');
    if (!/^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(s)) return null;
    return s;
  }

  /** Expand a blocklist with aliases, normalised and de-duplicated. */
  function expandBlocklist(list) {
    const out = [];
    const seen = new Set();
    for (const raw of list || []) {
      const d = normalizeDomain(raw);
      if (!d) continue;
      for (const a of ALIASES[d] || [d]) {
        if (!seen.has(a)) { seen.add(a); out.push(a); }
      }
    }
    return out;
  }

  /** declarativeNetRequest dynamic rules that block every listed domain outright. */
  function buildBlockRules(list, firstId) {
    const start = firstId || 1;
    return expandBlocklist(list).map((domain, i) => ({
      id: start + i,
      priority: 1,
      action: { type: 'block' },
      condition: { urlFilter: '||' + domain + '^', resourceTypes: RESOURCE_TYPES.slice() },
    }));
  }

  /** During a climb the blocklist may grow but never shrink (hard stop). */
  function mergeBlocklistDuringClimb(current, proposed) {
    const cur = (current || []).map(normalizeDomain).filter(Boolean);
    const next = (proposed || []).map(normalizeDomain).filter(Boolean);
    const out = cur.slice();
    for (const d of next) if (!out.includes(d)) out.push(d);
    return out;
  }

  function clamp(v, lo, hi) { return Math.min(hi, Math.max(lo, v)); }

  function progressAt(session, now) {
    if (!session) return 0;
    const span = session.endsAt - session.startedAt;
    if (span <= 0) return 1;
    return clamp((now - session.startedAt) / span, 0, 1);
  }

  function remainingMs(session, now) {
    if (!session) return 0;
    return Math.max(0, session.endsAt - now);
  }

  function isDue(session, now) {
    return !!session && now >= session.endsAt;
  }

  /** "mm:ss" under an hour, "h:mm:ss" above. */
  function formatRemaining(ms) {
    const total = Math.max(0, Math.ceil(ms / 1000));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    const pad = (n) => String(n).padStart(2, '0');
    return h > 0 ? h + ':' + pad(m) + ':' + pad(s) : pad(m) + ':' + pad(s);
  }

  /** Badge text: whole minutes left, rounded up ("1" in the final minute). */
  function badgeText(ms) {
    if (ms <= 0) return '';
    const min = Math.ceil(ms / 60000);
    return min >= 100 ? Math.floor(min / 60) + 'h' : String(min);
  }

  /** In-game hour (may exceed 24) for trail fraction t from [t, hour] keyframes. */
  function clockHourAt(clock, t) {
    if (!clock || !clock.length) return 12;
    const tt = clamp(t, 0, 1);
    if (tt <= clock[0][0]) return clock[0][1];
    for (let i = 1; i < clock.length; i++) {
      const [t1, h1] = clock[i];
      const [t0, h0] = clock[i - 1];
      if (tt <= t1) {
        const f = t1 === t0 ? 1 : (tt - t0) / (t1 - t0);
        return h0 + (h1 - h0) * f;
      }
    }
    return clock[clock.length - 1][1];
  }

  /** 28.75 -> "04:45" */
  function formatClock(hour) {
    let mins = Math.round((((hour % 24) + 24) % 24) * 60);
    if (mins >= 1440) mins -= 1440;
    const pad = (n) => String(n).padStart(2, '0');
    return pad(Math.floor(mins / 60)) + ':' + pad(mins % 60);
  }

  /**
   * Position on a schema trail at fraction t: interpolated x, y, elevation,
   * visibility and the index of the segment start.
   */
  function trailPointAt(points, t) {
    if (!points || !points.length) return null;
    const tt = clamp(t, 0, 1);
    let lo = 0;
    let hi = points.length - 1;
    if (tt <= points[0][4]) return { x: points[0][0], y: points[0][1], elevation: points[0][2], visible: !!points[0][3], index: 0 };
    if (tt >= points[hi][4]) return { x: points[hi][0], y: points[hi][1], elevation: points[hi][2], visible: !!points[hi][3], index: hi };
    while (hi - lo > 1) {
      const mid = (lo + hi) >> 1;
      if (points[mid][4] <= tt) lo = mid; else hi = mid;
    }
    const a = points[lo];
    const b = points[hi];
    const f = b[4] === a[4] ? 0 : (tt - a[4]) / (b[4] - a[4]);
    return {
      x: a[0] + (b[0] - a[0]) * f,
      y: a[1] + (b[1] - a[1]) * f,
      elevation: a[2] + (b[2] - a[2]) * f,
      visible: f < 0.5 ? !!a[3] : !!b[3],
      index: lo,
    };
  }

  /** The next camp strictly ahead of t (null once all are passed). */
  function nextCamp(camps, t) {
    if (!camps) return null;
    for (const c of camps) if (c.t > t + 1e-6) return c;
    return null;
  }

  /** The last camp at or behind t. */
  function lastCamp(camps, t) {
    let out = null;
    if (!camps) return out;
    for (const c of camps) if (c.t <= t + 1e-6) out = c;
    return out;
  }

  /** Logbook entry for a finished or abandoned session. */
  function makeLogEntry(session, now, status, extra) {
    const m = session.mountain || {};
    const x = extra || {};
    const summited = status === 'summited';
    return {
      id: session.id,
      mountainId: m.id,
      name: m.name,
      localName: m.localName || undefined,
      country: m.country,
      region: m.region,
      elevation: m.elevation,
      trail: m.trail,
      startElevation: m.startElevation,
      minutes: session.minutes,
      startedAt: session.startedAt,
      endedAt: now,
      status: summited ? 'summited' : 'turned-back',
      reachedElevation: summited ? m.elevation : Math.round(x.reachedElevation != null ? x.reachedElevation : m.startElevation),
      gameTime: x.gameTime || (summited && m.clockEnd != null ? formatClock(m.clockEnd) : undefined),
      custom: !!m.custom,
      task: session.task || undefined,
    };
  }

  /** Totals for the logbook header. */
  function logbookStats(entries) {
    let peaks = 0;
    let metres = 0;
    let minutes = 0;
    for (const e of entries || []) {
      if (e.status === 'summited') peaks++;
      metres += Math.max(0, (e.reachedElevation || 0) - (e.startElevation || 0));
      minutes += Math.max(0, Math.round((e.endedAt - e.startedAt) / 60000));
    }
    return { peaks, metres, minutes };
  }

  /** Catalog entries sorted by how close their session length is to `minutes`. */
  /** Focus-session lengths. Every shipped peak belongs to exactly one. */
  const DURATIONS = [15, 25, 45, 60, 90, 120];

  /** The category nearest to any number of minutes. */
  function durationCategory(minutes) {
    let best = DURATIONS[0];
    for (const d of DURATIONS) if (Math.abs(d - minutes) < Math.abs(best - minutes)) best = d;
    return best;
  }

  /** The peaks of one category, shortest climb first (by height gained, then height). */
  function peaksForDuration(mountains, minutes) {
    return (mountains || []).filter((m) => m.minutes === minutes).sort((a, b) =>
      ((a.elevation - (a.startElevation || 0)) - (b.elevation - (b.startElevation || 0))) || a.elevation - b.elevation);
  }

  /**
   * A flag emoji from an ISO 3166-1 alpha-2 code ('NP' gives the Nepal flag).
   * Presentation layers may draw their own flags from the same code instead.
   */
  function flagEmoji(code) {
    if (!/^[A-Za-z]{2}$/.test(code || '')) return '';
    return String.fromCodePoint(...code.toUpperCase().split('').map((c) => 0x1f1e6 + c.charCodeAt(0) - 65));
  }

  function rankByDuration(mountains, minutes) {
    return (mountains || []).slice().sort((a, b) => {
      const da = Math.abs(a.minutes - minutes);
      const db = Math.abs(b.minutes - minutes);
      return da - db || a.minutes - b.minutes;
    });
  }

  function formatElevation(m) {
    return Math.round(m).toLocaleString('en-US');
  }

  function formatMinutes(min) {
    if (min < 60) return min + ' min';
    const h = Math.floor(min / 60);
    const r = min % 60;
    return r ? h + ' h ' + r + ' min' : h + ' h';
  }

  const api = {
    DEFAULT_BLOCKLIST, LEGACY_DEFAULT_BLOCKLIST, BLOCKLIST_VERSION, SITE_GROUPS, ALIASES, RESOURCE_TYPES,
    migrateBlocklist, cleanTask,
    normalizeDomain, expandBlocklist, buildBlockRules, mergeBlocklistDuringClimb,
    clamp, progressAt, remainingMs, isDue, formatRemaining, badgeText,
    clockHourAt, formatClock, trailPointAt, nextCamp, lastCamp,
    makeLogEntry, logbookStats, rankByDuration, formatElevation, formatMinutes,
    DURATIONS, durationCategory, peaksForDuration, flagEmoji,
  };

  root.SummitCore = api;
  if (typeof module === 'object' && module.exports) module.exports = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
