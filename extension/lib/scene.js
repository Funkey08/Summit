// Summit scene renderer, Colour Block style: flat colours, crisp edges, no blur.
// Draws any mountain that follows docs/mountain-schema.md on a <canvas>: the
// in-game sky (flat bands, the sun or moon where they really are, stars), the
// real ridges simplified into poster shapes with one shadow face and a flat
// snow cap, the landscape of the real view (lib/landscape.js), a flat lake that
// mirrors the peak, and the trail with the hiker. Small things move: clouds,
// birds, the snow plume, trains, boats, prayer flags, headlamps.
import './core.js';
import { W, H, hex, mix, css, darken, lighten, clamp, paletteAt, timed } from './palette.js';
import { rng, valueNoise } from './noise.js';
import { paintFeatures, paintMoving, paintBoats, hasMoving, defaultLandscape } from './landscape.js';

const C = globalThis.SummitCore;
const STEP = 4;
const ACCENT = hex('#ff6b3d');
const REDUCED = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;

// ---------------------------------------------------------------------------
// geometry (per mountain, independent of time and size)
// ---------------------------------------------------------------------------

function rdp(pts, eps) {
  if (pts.length < 3) return pts.slice();
  const [ax, ay] = pts[0];
  const [bx, by] = pts[pts.length - 1];
  const dx = bx - ax;
  const dy = by - ay;
  const len = Math.hypot(dx, dy) || 1;
  let dmax = 0;
  let idx = 0;
  for (let i = 1; i < pts.length - 1; i++) {
    const d = Math.abs(dy * pts[i][0] - dx * pts[i][1] + bx * ay - by * ax) / len;
    if (d > dmax) { dmax = d; idx = i; }
  }
  if (dmax <= eps) return [pts[0], pts[pts.length - 1]];
  return rdp(pts.slice(0, idx + 1), eps).slice(0, -1).concat(rdp(pts.slice(idx), eps));
}

function ridgeAt(r, x) {
  const f = clamp(x / STEP, 0, r.length - 1.001);
  const i = Math.floor(f);
  return r[i] + (r[i + 1] - r[i]) * (f - i);
}

function smoothRidge(r, rad) {
  return r.map((_, i) => {
    let a = 0;
    let c = 0;
    for (let k = -rad; k <= rad; k++) { const j = i + k; if (j >= 0 && j < r.length) { a += r[j]; c++; } }
    return a / c;
  });
}

// Faces: split a ridge into alternating lit and shaded slopes below its peaks.
function facets(r, seed, minProm) {
  const n = r.length;
  const s = smoothRidge(r, 3);
  let peaks = [];
  for (let i = 1; i < n - 1; i++) {
    if (!(s[i] <= s[i - 1] && s[i] < s[i + 1])) continue;
    let L = 0; let R = 0; let lb = false; let rb = false;
    for (let j = i - 1; j >= 0; j--) { if (s[j] < s[i]) { lb = true; break; } L = Math.max(L, s[j] - s[i]); }
    for (let j = i + 1; j < n; j++) { if (s[j] < s[i]) { rb = true; break; } R = Math.max(R, s[j] - s[i]); }
    const prom = lb && rb ? Math.min(L, R) : lb ? L : rb ? R : Math.max(L, R);
    if (prom >= minProm) peaks.push(i);
  }
  const merged = [];
  for (const p of peaks) { const k = merged.length - 1; if (k >= 0 && p - merged[k] < 10) { if (s[p] < s[merged[k]]) merged[k] = p; } else merged.push(p); }
  peaks = merged;
  const R_ = rng(seed);
  const nzRaw = valueNoise(seed + 11);
  const nz = (x) => (nzRaw(x) + 1) / 2;
  const valleys = [];
  for (let k = 0; k < peaks.length - 1; k++) { let vi = peaks[k]; let vm = -1; for (let j = peaks[k]; j <= peaks[k + 1]; j++) if (s[j] > vm) { vm = s[j]; vi = j; } valleys.push(vi); }
  const walk = (x0, y0, slant, wig, ph) => { const pts = []; let x = x0; for (let y = y0; y <= H + 6; y += 6) { pts.push(x); x += slant * 6 + (nz(ph + y * 0.02) - 0.5) * wig; } return { y0, pts }; };
  const polys = [];
  for (let k = 0; k < peaks.length; k++) {
    const p = peaks[k];
    const vl = k > 0 ? valleys[k - 1] : 0;
    const vr = k < valleys.length ? valleys[k] : n - 1;
    const slant = 0.45 * ((vr - p) - (p - vl)) / Math.max(1, vr - vl) + (R_() - 0.5) * 0.35;
    if (k > 0) polys.push(walk(valleys[k - 1] * STEP, s[valleys[k - 1]], 0, 2.5, 50 + k * 13));
    polys.push(walk(p * STEP, s[p], slant, 8, k * 17));
  }
  const at = (pl, y) => { if (y <= pl.y0) return pl.pts[0]; const f = (y - pl.y0) / 6; const i = Math.floor(f); if (i >= pl.pts.length - 1) return pl.pts[pl.pts.length - 1]; return pl.pts[i] + (pl.pts[i + 1] - pl.pts[i]) * (f - i); };
  const rows = [];
  for (let y = 0; y <= H; y += 3) { const b = [-2]; for (const pl of polys) b.push(Math.max(b[b.length - 1], at(pl, y))); b.push(W + 2); rows.push(b); }
  const shade = (sunSide) => {
    const want = sunSide < 0 ? 1 : 0;
    const out = [];
    const nb = rows[0].length;
    for (let j = 0; j < nb - 1; j++) {
      if ((j & 1) !== want) continue;
      const poly = [];
      for (let i = 0; i < rows.length; i++) poly.push([rows[i][j], i * 3]);
      for (let i = rows.length - 1; i >= 0; i--) poly.push([rows[i][j + 1], i * 3]);
      out.push(rdp(poly, 6));
    }
    return out;
  };
  return { left: shade(-1), right: shade(1) };
}

// Snow cap from a snowline: deeper on gentle high ground, thin on steep faces,
// with a few short gullies.
function snowPolys(r, frac, top, hz, seed) {
  if (!frac) return [];
  const nzRaw = valueNoise(seed);
  const nz = (x) => (nzRaw(x) + 1) / 2;
  const line = top + frac * (hz - top);
  const lower = [];
  for (let i = 0; i < r.length; i++) {
    const x = i * STEP;
    const yr = r[i];
    if (yr >= line) { lower.push(-1); continue; }
    const slope = Math.abs(ridgeAt(r, x + 8) - ridgeAt(r, x - 8)) / 16;
    const steep = Math.min(1, slope / 1.5);
    let depth = (line - yr) * (0.35 + 0.5 * nz(x * 0.012) + 0.4 * nz(x * 0.045 + 20)) * (1 - 0.6 * steep);
    const gl = nz(x * 0.05 + 50);
    if (gl > 0.7) depth += Math.min(34, (gl - 0.7) * 160) * steep;
    lower.push(depth > 2 ? yr + depth : -1);
  }
  const runs = [];
  let cur = null;
  for (let i = 0; i < r.length; i++) { if (lower[i] > 0) { if (!cur) runs.push(cur = []); cur.push(i); } else cur = null; }
  return runs.filter((run) => run.length > 1).map((run) => rdp(run.map((i) => [i * STEP, r[i]]).concat(run.slice().reverse().map((i) => [i * STEP, lower[i]])), 4));
}

const PREP = new WeakMap();
function prepare(m) {
  if (PREP.has(m)) return PREP.get(m);
  const land = m.landscape || defaultLandscape(m);
  const peak = m.peakLayer;
  const hz = m.projection.horizonY;
  const seedBase = (m.id || 'x').length * 13;
  const layers = m.layers.map((L, i) => {
    const kind = i === peak ? 'hero' : i > peak ? 'near' : i === peak - 1 ? 'mid' : 'far';
    const r = kind === 'near' ? smoothRidge(L.ridge, 2) : L.ridge;
    const top = Math.min.apply(null, r);
    const pts = rdp(r.map((y, k) => [k * STEP, y]), kind === 'hero' ? 4.5 : kind === 'near' ? 5 : 10);
    const relief = Math.min(H, Math.max.apply(null, r)) - top;
    const shaded = kind === 'hero' || (kind === 'near' && relief > 160 && land.nearFacets !== false);
    return { r, kind, top, pts, fac: shaded ? facets(r, 101 + i * 37 + seedBase, kind === 'hero' ? 14 : 12) : null };
  });
  const hero = layers[peak];
  const snowFrac = land.snowline != null ? land.snowline : (m.snow ? 0.3 : 0);
  hero.snow = snowPolys(hero.r, snowFrac, m.summit.y, hz, 77 + peak);
  layers.forEach((L, i) => {
    if (L.kind === 'near' && land.nearSnow) L.snow = snowPolys(L.r, land.nearSnow, L.top, hz, 91 + i);
  });
  const near = layers.length - 1;
  // movers in frame units
  const r = rng('movers:' + m.id);
  const horizon = Math.min(hz, ...layers.slice(0, peak).map((L) => L.top + 120));
  const clouds = [];
  for (let i = 0; i < 3; i++) clouds.push(cloudShape(r, 'back', (i / 3 + r() * 0.2) * W, 30 + r() * Math.max(50, hero.top - 170), 160 + r() * 180, 56 + r() * 36, 4 + r() * 4));
  for (let i = 0; i < 2; i++) clouds.push(cloudShape(r, 'mid', (i / 2 + r() * 0.25) * W, hero.top + 80 + r() * Math.max(40, horizon - hero.top - 120), 220 + r() * 240, 12 + r() * 9, 8 + r() * 7));
  const stars = Array.from({ length: 110 }, () => ({ x: r() * W, y: r() * Math.min(560, horizon), b: r(), ph: r() * 6.28, sp: 0.6 + r() * 1.6 }));
  const prep = { land, layers, hero, heroIdx: peak, nearIdx: near, hz, clouds, stars, moving: hasMoving(land.features || []), snowy: hero.snow.length > 0 };
  PREP.set(m, prep);
  return prep;
}

function cloudShape(r, band, x, y, w, h, v) {
  const path = new Path2D();
  if (band === 'mid') {
    const rr = h / 2;
    path.moveTo(rr, 0); path.lineTo(w - rr, 0); path.arc(w - rr, rr, rr, -Math.PI / 2, Math.PI / 2); path.lineTo(rr, h); path.arc(rr, rr, rr, Math.PI / 2, Math.PI * 1.5);
  } else {
    const n = 3 + Math.floor(r() * 2);
    for (let i = 0; i < n; i++) {
      const u = (i + 0.5) / n;
      const cr = h * (0.3 + 0.32 * Math.sin(Math.PI * u));
      path.moveTo(u * w + cr, h - cr); path.arc(u * w, h - cr, cr, 0, Math.PI * 2);
    }
    path.rect(w * 0.5 / n, h * 0.62, w * (1 - 1 / n), h * 0.38);
  }
  return { band, x, y, w, h, v, path };
}

function wrap180(a) { return ((((a + 180) % 360) + 360) % 360) - 180; }

// ---------------------------------------------------------------------------
// shared animation loop: one rAF for every visible scene
// ---------------------------------------------------------------------------

const live = new Set();
let looping = false;
function loop(now) {
  if (!live.size) { looping = false; return; }
  requestAnimationFrame(loop);
  if (document.hidden) return;
  for (const s of live) s.tick(now);
}
function startLoop() { if (!looping && !REDUCED) { looping = true; requestAnimationFrame(loop); } }

// ---------------------------------------------------------------------------
// the scene
// ---------------------------------------------------------------------------

/**
 * Create a scene in `container`.
 * @param {HTMLElement} container
 * @param {{mountain: object, progress?: number, mode?: 'full'|'compact', zoom?: number,
 *   label?: boolean, animate?: boolean, hour?: number}} opts
 */
export function createScene(container, opts) {
  const compact = opts.mode === 'compact';
  const zoom = opts.zoom || 1;
  const canvas = document.createElement('canvas');
  canvas.className = 'summit-scene' + (compact ? ' is-compact' : '');
  canvas.setAttribute('role', 'img');
  container.appendChild(canvas);
  const ctx = canvas.getContext('2d');
  const layersC = { back: document.createElement('canvas'), far: document.createElement('canvas'), front: document.createElement('canvas'), fore: document.createElement('canvas') };

  let m = opts.mountain;
  let prep = prepare(m);
  let progress = clamp(opts.progress || 0, 0, 1);
  let hourOverride = opts.hour == null ? null : opts.hour;
  let view = null;
  let key = '';
  let P = null;
  let env = null;
  let celebrateAt = -1;
  let visible = true;
  let last = 0;
  const fps = compact ? 12 : 15;
  const t0 = performance.now();
  const animate = !REDUCED && opts.animate !== false;

  const hourNow = () => (hourOverride != null ? hourOverride : C.clockHourAt(m.trail.clock, progress));

  function measure() {
    const rect = container.getBoundingClientRect();
    const cw = Math.max(1, rect.width);
    const ch = Math.max(1, rect.height);
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const pw = Math.round(cw * dpr);
    const ph = Math.round(ch * dpr);
    const aspect = cw / ch;
    let vbW; let vbH;
    if (aspect >= W / H) { vbW = W / zoom; vbH = vbW / aspect; } else { vbH = H / zoom; vbW = vbH * aspect; }
    const vx = clamp(m.summit.x - vbW / 2, 0, W - vbW);
    const vy = clamp(Math.min(m.summit.y - 0.2 * vbH, H - vbH), 0, H - vbH);
    view = { cw, ch, dpr, pw, ph, vbW, vbH, vx, vy, s: pw / vbW, px: vbW / cw };
    for (const c of [canvas, ...Object.values(layersC)]) if (c.width !== pw || c.height !== ph) { c.width = pw; c.height = ph; }
  }

  const toFrame = (g) => g.setTransform(view.s, 0, 0, view.s, -view.vx * view.s, -view.vy * view.s);
  const toScreen = (g) => g.setTransform(1, 0, 0, 1, 0, 0);

  function sunSideOf(P) {
    const rel = wrap180(P.sunPos.azimuth - m.projection.azimuth);
    if (P.night > 0.6) return m.summit.x < W / 2 ? 1 : -1; // moonlight from the moon's side
    return rel >= 0 ? 1 : -1;
  }

  function rebuild() {
    const hour = hourNow();
    P = paletteAt(m, hour);
    const sunSide = sunSideOf(P);
    const land = prep.land;
    env = {
      P, m, prep, px: view.px, detail: compact ? 0.6 : 1, detailX: compact ? 0.65 : 1, sunSide,
      heroIdx: prep.heroIdx, nearIdx: prep.nearIdx, wy: m.water ? m.water.y : null,
      ridge: (i, x) => ridgeAt(prep.layers[i].r, x),
      silhouette: (g, i) => silhouette(g, prep.layers[i].pts),
      facets: (i) => (prep.layers[i].fac ? (sunSide < 0 ? prep.layers[i].fac.left : prep.layers[i].fac.right) : []),
      lampColor: hex('#ffd98a'),
      lights: [],
    };
    const nearMat = timed(P, land.near || 'forest', 0);
    env.nearColor = nearMat;

    // back: sky bands, then the sun or the moon
    let g = layersC.back.getContext('2d');
    toScreen(g); g.clearRect(0, 0, view.pw, view.ph);
    toFrame(g);
    const hz = prep.hz;
    g.fillStyle = css(P.sky); g.fillRect(-2, -2, W + 4, H + 4);
    g.fillStyle = css(P.sky2); g.fillRect(-2, Math.round(hz * 0.5), W + 4, H);
    g.fillStyle = css(P.sky3); g.fillRect(-2, Math.round(hz * 0.8), W + 4, H);
    const proj = m.projection;
    const rel = wrap180(P.sunPos.azimuth - proj.azimuth);
    const sx = W / 2 + rel * proj.pxPerDegX;
    const sy = hz - P.sunPos.elevation * proj.pxPerDegY;
    env.sun = null;
    if (P.sunPos.elevation > -2 && Math.abs(rel) < proj.fov / 2 + 6) {
      g.fillStyle = css(mix(P.sun, P.sky3, 0.0)); g.beginPath(); g.arc(sx, sy, 38, 0, Math.PI * 2); g.fill();
      env.sun = [sx, sy];
    }
    if (P.night > 0.05) {
      const mx = (m.summit.x < W / 2 ? W * 0.78 : W * 0.22) + (((P.solar + 12) % 24) - 12) * 10;
      const my = 120 + Math.abs(((P.solar + 12) % 24) - 12) * 7;
      g.fillStyle = css(mix(P.sky, hex('#f3ecd2'), P.night)); g.beginPath(); g.arc(mx, my, 26, 0, Math.PI * 2); g.fill();
      g.fillStyle = css(P.sky); g.beginPath(); g.arc(mx + 11, my - 5, 22, 0, Math.PI * 2); g.fill();
      if (!env.sun) env.sun = [mx, my, 'moon'];
    }

    // far ranges
    g = layersC.far.getContext('2d');
    toScreen(g); g.clearRect(0, 0, view.pw, view.ph); toFrame(g);
    const farLayers = prep.layers.filter((L) => L.kind === 'far' || L.kind === 'mid');
    farLayers.forEach((L, i) => {
      const k = farLayers.length === 1 ? 1 : i / (farLayers.length - 1);
      g.fillStyle = css(mix(P.far, P.mid, k)); silhouette(g, L.pts); g.fill();
    });

    // the peak, the near ground and the landscape behind the lake
    g = layersC.front.getContext('2d');
    toScreen(g); g.clearRect(0, 0, view.pw, view.ph); toFrame(g);
    const heroL = prep.hero;
    g.fillStyle = css(P.hero); silhouette(g, heroL.pts); g.fill();
    g.save(); silhouette(g, heroL.pts); g.clip();
    g.fillStyle = css(P.heroShade);
    for (const poly of sunSide < 0 ? heroL.fac.left : heroL.fac.right) { polygon(g, poly); g.fill(); }
    for (const sp of heroL.snow) {
      polygon(g, sp); g.fillStyle = css(P.snow); g.fill();
      g.save(); polygon(g, sp); g.clip(); g.fillStyle = css(P.snowShade);
      for (const poly of sunSide < 0 ? heroL.fac.left : heroL.fac.right) { polygon(g, poly); g.fill(); }
      g.restore();
    }
    g.restore();
    prep.layers.forEach((L) => {
      if (L.kind !== 'near') return;
      g.fillStyle = css(nearMat); silhouette(g, L.pts); g.fill();
      if (L.fac) {
        g.save(); silhouette(g, L.pts); g.clip();
        g.fillStyle = css(darken(nearMat, 0.16));
        for (const poly of sunSide < 0 ? L.fac.left : L.fac.right) { polygon(g, poly); g.fill(); }
        for (const sp of L.snow || []) {
          polygon(g, sp); g.fillStyle = css(mix(P.snow, P.snowShade, 0.15)); g.fill();
          g.save(); polygon(g, sp); g.clip(); g.fillStyle = css(P.snowShade);
          for (const poly of sunSide < 0 ? L.fac.left : L.fac.right) { polygon(g, poly); g.fill(); }
          g.restore();
        }
        g.restore();
      }
    });
    paintFeatures(g, env, land.features || [], 'mid');

    // the foreground in front of the lake
    g = layersC.fore.getContext('2d');
    toScreen(g); g.clearRect(0, 0, view.pw, view.ph); toFrame(g);
    paintFeatures(g, env, land.features || [], 'fore');

    canvas.setAttribute('aria-label', m.name + ', seen from ' + (m.view && m.view.name ? m.view.name : 'the valley') + ', at ' + C.formatClock(hour) + ' local time');
  }

  function silhouette(g, pts) {
    g.beginPath(); g.moveTo(-4, H + 4);
    for (const [x, y] of pts) g.lineTo(x, y);
    g.lineTo(W + 4, H + 4); g.closePath();
  }
  function polygon(g, pts) {
    g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath();
  }

  function ensure() {
    if (!view) measure();
    const hour = hourNow();
    const k = [m.id, view.pw, view.ph, Math.round(hour * 20)].join(':');
    if (k !== key) { key = k; rebuild(); }
  }

  // ---------------- per-frame drawing ----------------

  function drawClouds(g, t, band) {
    for (const c of prep.clouds) {
      if (c.band !== band) continue;
      const span = W + c.w;
      const x = (((c.x + (animate ? t * c.v : 0)) % span) + span) % span - c.w;
      g.save(); g.translate(x, c.y);
      g.fillStyle = css(P.cloud); g.fill(c.path);
      g.clip(c.path); g.fillStyle = css(P.cloudShade); g.fillRect(0, c.h * (band === 'mid' ? 0.6 : 0.72), c.w, c.h);
      g.restore();
    }
  }

  function drawStars(g, t) {
    if (P.stars < 0.03) return;
    const s = 1.3 * view.px;
    for (const st of prep.stars) {
      const tw = Math.sin(t * st.sp + st.ph) > 0.4 ? 1 : 0.45;
      g.fillStyle = css(P.label, (P.stars * tw * (0.3 + st.b * 0.7)).toFixed(3));
      const sz = st.b > 0.85 ? s * 1.6 : s;
      g.fillRect(st.x, st.y, sz, sz);
    }
  }

  function drawPlume(g, t) {
    if (!prep.snowy || prep.land.plume === false || !animate) return;
    const [sx, sy] = [m.summit.x, m.summit.y];
    const d = 2 * view.px;
    for (let i = 0; i < 26; i++) {
      const age = ((t * 0.9 + i * 0.137) % 3.2) / 3.2;
      const j = Math.sin(i * 12.9898) * 0.5 + 0.5;
      g.fillStyle = css(P.snow, ((1 - age) * 0.6).toFixed(3));
      g.fillRect(sx + 6 + age * 120, sy + 4 - age * 10 + (j - 0.5) * 16 * age, d, d);
    }
  }

  function drawWater(g, t) {
    if (!m.water) return;
    const wy = m.water.y;
    g.fillStyle = css(P.water); g.fillRect(-4, wy, W + 8, H - wy + 8);
    g.save(); g.beginPath(); g.rect(-4, wy, W + 8, H - wy + 8); g.clip();
    const mirror = (pts) => { g.beginPath(); g.moveTo(-4, wy); for (const [x, y] of pts) g.lineTo(x, 2 * wy - y); g.lineTo(W + 4, wy); g.closePath(); };
    if (prep.land.reflect !== false) {
      g.fillStyle = css(mix(P.water, P.hero, 0.42)); mirror(prep.hero.pts); g.fill();
      const nearL = prep.layers[prep.nearIdx];
      if (nearL.kind === 'near') { g.fillStyle = css(mix(P.water, env.nearColor, 0.55)); mirror(nearL.pts); g.fill(); }
    }
    g.fillStyle = css(P.water);
    for (let i = 0; i < 10; i++) {
      const y = wy + 7 + i * i * 2.4 + (animate ? Math.sin(t + i) * 1.2 : 0);
      g.fillRect(-4, y, W + 8, 1.1 + i * 0.3);
    }
    if (env.sun) {
      const [ox] = env.sun;
      g.fillStyle = css(mix(P.sky3, [255, 255, 255], 0.3));
      for (let i = 0; i < 4; i++) {
        const y = wy + 12 + i * 15;
        const len = 36 + i * 22;
        const x = ox - len / 2 + (animate ? Math.sin(t * 0.8 + i * 2) * 8 : 0);
        g.fillRect(x, y, len, 2);
      }
    }
    if (P.night > 0.35 && env.lights.length) {
      g.fillStyle = css(env.lampColor, 0.8);
      for (const [x] of env.lights) for (let k = 0; k < 3; k++) g.fillRect(x - 0.6, wy + 3 + k * 4 + (animate ? Math.sin(t * 2 + x) * 0.6 : 0), 1.2, 2);
    }
    g.restore();
    g.fillStyle = css(mix(P.sky3, [255, 255, 255], 0.35)); g.fillRect(-4, wy, W + 8, Math.max(0.8, view.px));
    paintBoats(g, env, prep.land.features || [], t);
  }

  function drawTrail(g) {
    const pts = m.trail.points;
    const px = view.px;
    const pos = C.trailPointAt(pts, progress);
    const runs = (upto) => {
      g.beginPath();
      let pen = false;
      for (let i = 0; i < pts.length; i++) {
        const p = pts[i];
        if (p[4] > upto) {
          if (pen && pts[i - 1] && pts[i - 1][3] && p[3]) g.lineTo(pos.x, pos.y);
          break;
        }
        if (!p[3]) { pen = false; continue; }
        if (pen) g.lineTo(p[0], p[1]); else { g.moveTo(p[0], p[1]); pen = true; }
      }
    };
    g.save(); g.lineCap = 'round'; g.lineJoin = 'round';
    // the route behind ridges: sparse dots, so the way to the top reads as one line
    g.fillStyle = css(P.label, 0.4);
    for (let i = 0; i < pts.length; i += 2) if (!pts[i][3]) g.fillRect(pts[i][0] - 0.8 * px, pts[i][1] - 0.8 * px, 1.6 * px, 1.6 * px);
    g.strokeStyle = css(P.label, 0.72); g.lineWidth = 1.4 * px; g.setLineDash([2.5 * px, 3.5 * px]);
    runs(1.01); g.stroke();
    g.setLineDash([]); g.strokeStyle = css(ACCENT); g.lineWidth = 2.2 * px;
    runs(progress); g.stroke();
    // camps: little tents
    const tent = 4.2 * px * (compact ? 1.3 : 1);
    for (const camp of m.trail.camps || []) {
      const cp = C.trailPointAt(pts, camp.t);
      if (!cp || !cp.visible) continue;
      g.fillStyle = css(progress >= camp.t - 1e-6 ? ACCENT : P.label, progress >= camp.t - 1e-6 ? undefined : 0.8);
      g.beginPath(); g.moveTo(cp.x - tent, cp.y); g.lineTo(cp.x, cp.y - tent * 1.5); g.lineTo(cp.x + tent, cp.y); g.closePath(); g.fill();
    }
    // summit flag
    const fs = (compact ? 1.4 : 1) * px;
    const reached = progress >= 1;
    g.strokeStyle = css(P.label); g.lineWidth = 1.2 * fs;
    g.beginPath(); g.moveTo(m.summit.x, m.summit.y); g.lineTo(m.summit.x, m.summit.y - 16 * fs); g.stroke();
    g.fillStyle = reached ? css(ACCENT) : css(P.label, 0.85);
    g.beginPath(); g.moveTo(m.summit.x, m.summit.y - 16 * fs); g.lineTo(m.summit.x + 10 * fs, m.summit.y - 13 * fs); g.lineTo(m.summit.x, m.summit.y - 10 * fs); g.closePath(); g.fill();
    // hiker: a solid dot in view, an outlined dot while behind a ridge
    if (pos) {
      const r = (compact ? 3.6 : 4.4) * px;
      if (pos.visible) {
        if (P.night > 0.4) { g.fillStyle = css(env.lampColor, 0.3); g.beginPath(); g.arc(pos.x, pos.y, r * 2.3, 0, Math.PI * 2); g.fill(); }
        g.fillStyle = css(P.label); g.beginPath(); g.arc(pos.x, pos.y, r + 1.6 * px, 0, Math.PI * 2); g.fill();
        g.fillStyle = css(ACCENT); g.beginPath(); g.arc(pos.x, pos.y, r, 0, Math.PI * 2); g.fill();
      } else {
        g.strokeStyle = css(ACCENT); g.lineWidth = 2 * px; g.setLineDash([]);
        g.beginPath(); g.arc(pos.x, pos.y, r, 0, Math.PI * 2); g.stroke();
      }
    }
    g.restore();
  }

  function drawBirds(g, t) {
    if (!animate || P.night > 0.5) return;
    const cycle = 34;
    const ph = (t % cycle) / cycle;
    if (ph > 0.75) return;
    const x0 = (ph / 0.75) * (W + 200) - 100;
    g.strokeStyle = css(P.bird); g.lineWidth = 1.5 * view.px; g.lineCap = 'round';
    [[0, 0], [-26, 12], [-44, -6], [-60, 18], [-74, 4]].forEach(([dx, dy], i) => {
      const bx = x0 + dx;
      const by = 150 + dy + Math.sin(t * 1.3 + i) * 5;
      const a = (Math.sin(t * 7 + i * 1.7) * 4 + 1) * 0.6;
      const s = 5;
      g.beginPath(); g.moveTo(bx - s, by - a); g.lineTo(bx, by); g.lineTo(bx + s, by - a); g.stroke();
    });
  }

  function drawLabel(g) {
    if (!opts.label) return;
    const dpr = view.dpr;
    g.fillStyle = css(P.label);
    const size = Math.round(Math.max(11, Math.min(17, view.cw / 46)) * dpr);
    g.font = '600 ' + size + 'px "Avenir Next Condensed", "Futura", sans-serif';
    if (g.letterSpacing !== undefined) g.letterSpacing = (0.16 * size).toFixed(1) + 'px';
    g.textBaseline = 'alphabetic';
    g.fillText(String(m.name).toUpperCase(), 14 * dpr, view.ph - 13 * dpr);
    if (g.letterSpacing !== undefined) g.letterSpacing = '0px';
  }

  function drawConfetti(g, t) {
    if (celebrateAt < 0) return;
    const age = t - celebrateAt;
    if (age > 5) { celebrateAt = -1; return; }
    const r = rng('confetti');
    const cols = [ACCENT, P.sun, [255, 255, 255], hex('#2f6f73'), hex('#e7b73b')];
    for (let i = 0; i < 70; i++) {
      const x0 = m.summit.x + (r() - 0.5) * 700;
      const v = 40 + r() * 70;
      const y = m.summit.y - 60 - r() * 160 + age * v;
      const x = x0 + Math.sin(age * 2 + i) * 18;
      const sz = 4 + r() * 4;
      g.save(); g.translate(x, y); g.rotate(age * (2 + r() * 3) + i);
      g.fillStyle = css(cols[i % cols.length]); g.fillRect(-sz / 2, -sz / 4, sz, sz / 2);
      g.restore();
    }
  }

  function frame(now) {
    ensure();
    const t = REDUCED || !animate ? 0 : (now - t0) / 1000;
    const g = ctx;
    toScreen(g); g.clearRect(0, 0, view.pw, view.ph);
    g.drawImage(layersC.back, 0, 0);
    toFrame(g); drawStars(g, t); drawClouds(g, t, 'back');
    toScreen(g); g.drawImage(layersC.far, 0, 0);
    toFrame(g); drawClouds(g, t, 'mid');
    toScreen(g); g.drawImage(layersC.front, 0, 0);
    toFrame(g);
    drawPlume(g, t);
    paintMoving(g, env, prep.land.features || [], 'mid', t);
    drawWater(g, t);
    drawTrail(g);
    toScreen(g); g.drawImage(layersC.fore, 0, 0);
    toFrame(g);
    paintMoving(g, env, prep.land.features || [], 'fore', t);
    drawBirds(g, t);
    drawConfetti(g, t);
    toScreen(g); drawLabel(g);
  }

  const api = {
    tick(now) {
      if (!visible || !animate) return;
      if (now - last < 1000 / fps) return;
      last = now;
      frame(now);
    },
  };

  const ro = typeof ResizeObserver !== 'undefined' ? new ResizeObserver(() => { measure(); key = ''; frame(performance.now()); }) : null;
  if (ro) ro.observe(container);
  const io = typeof IntersectionObserver !== 'undefined' ? new IntersectionObserver((es) => { for (const e of es) visible = e.isIntersecting; }) : null;
  if (io) io.observe(canvas);

  measure();
  frame(performance.now());
  if (animate) { live.add(api); startLoop(); }

  function state() {
    const pos = C.trailPointAt(m.trail.points, progress);
    const hour = hourNow();
    return {
      progress,
      elevation: progress >= 1 ? m.elevation : pos.elevation,
      hour,
      clock: C.formatClock(hour),
      nextCamp: C.nextCamp(m.trail.camps, progress),
      lastCamp: C.lastCamp(m.trail.camps, progress),
      night: P ? P.night : 0,
      level: P ? P.level : 1,
    };
  }

  return {
    setProgress(p) {
      progress = clamp(p, 0, 1);
      if (!animate || !visible) frame(performance.now());
      return state();
    },
    setHour(h) { hourOverride = h; frame(performance.now()); return state(); },
    state,
    setMountain(next, p) {
      m = next;
      prep = prepare(m);
      progress = clamp(p == null ? 0 : p, 0, 1);
      measure(); key = '';
      frame(performance.now());
      return state();
    },
    celebrate() {
      celebrateAt = REDUCED ? -1 : (performance.now() - t0) / 1000;
    },
    get mountain() { return m; },
    destroy() {
      live.delete(api);
      if (ro) ro.disconnect();
      if (io) io.disconnect();
      canvas.remove();
    },
  };
}
