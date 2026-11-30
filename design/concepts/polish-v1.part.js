// polish-v1: crafted Colour Block scenery, three app looks, four ways to begin.
// Spliced into polish-v1.template.html by build_board.py with real peak data.
(function () {
  'use strict';
  const DATA = window.__POLISH_DATA;
  const BEFORE = window.__POLISH_BEFORE;
  const NS = 'http://www.w3.org/2000/svg';
  const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const W = 1600;
  const H = 900;

  // ---------- small helpers ----------
  const el = (tag, attrs, parent) => {
    const e = document.createElementNS(NS, tag);
    for (const k in attrs || {}) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  function rng(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const toHex = (c) => '#' + c.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, '0')).join('');
  const mix = (a, b, t) => { const x = hex(a); const y = hex(b); return toHex(x.map((v, i) => v + (y[i] - v) * t)); };
  function rdp(pts, eps) {
    if (pts.length < 3) return pts;
    let idx = 0; let dmax = 0;
    const [x1, y1] = pts[0]; const [x2, y2] = pts[pts.length - 1];
    const dx = x2 - x1; const dy = y2 - y1; const len = Math.hypot(dx, dy) || 1;
    for (let i = 1; i < pts.length - 1; i++) {
      const d = Math.abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / len;
      if (d > dmax) { dmax = d; idx = i; }
    }
    if (dmax <= eps) return [pts[0], pts[pts.length - 1]];
    return rdp(pts.slice(0, idx + 1), eps).slice(0, -1).concat(rdp(pts.slice(idx), eps));
  }
  const ridgeAt = (r, x) => { const f = Math.max(0, Math.min(399.999, x / 4)); const i = Math.floor(f); return r[i] + (r[i + 1] - r[i]) * (f - i); };
  const poly = (pts) => 'M' + pts.map((p) => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('L') + 'Z';
  const line = (pts) => 'M' + pts.map((p) => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('L');

  // ---------- the inks: a few flat colours per time of day ----------
  const TIMES = {
    day: { sky: ['#8cc0d6', '#9dcadc', '#afd3e1', '#c4dee4'], sun: '#fffaf0', halo: null, cloud: '#f7faf8', cloudShade: '#d3e4e9',
      lit: null, litAmt: 0, shade: null, shadeAmt: 0, snow: '#fbfaf5', snowShade: '#c3d4e3', forest: '#2c5145', forestDark: '#1d3a32',
      meadow: '#7e985c', water: '#6fa2b5', ripple: '#b4d5dd', trail: '#fff8ea', window: null },
    dawn: { sky: ['#33407a', '#685e93', '#c27689', '#efa383'], sun: '#ffe1ad', halo: '#f7bf93', cloud: '#f4b49c', cloudShade: '#bf8296',
      lit: '#f2a088', litAmt: 0.42, shade: '#56558a', shadeAmt: 0.5, snow: '#ffd8c6', snowShade: '#a497c0', forest: '#2b3452', forestDark: '#1f2741',
      meadow: '#58597a', water: '#7c78a6', ripple: '#e9a993', trail: '#ffe9d8', window: '#ffd98a' },
    dusk: { sky: ['#2c3a72', '#77598b', '#d6787a', '#f6a265'], sun: '#ffd49a', halo: '#f9b77a', cloud: '#f2a487', cloudShade: '#b06e86',
      lit: '#f5965e', litAmt: 0.44, shade: '#4c477a', shadeAmt: 0.52, snow: '#ffcfb0', snowShade: '#9685ad', forest: '#2c2f4d', forestDark: '#20223b',
      meadow: '#5c566f', water: '#76688f', ripple: '#f0a079', trail: '#ffe6cf', window: '#ffd98a' },
    night: { sky: ['#0d1530', '#111b39', '#162443', '#1c2c52'], sun: '#efe8cf', halo: null, cloud: '#243560', cloudShade: '#1a2748',
      lit: '#3b5389', litAmt: 0.72, shade: '#1c2850', shadeAmt: 0.78, snow: '#b6c5e6', snowShade: '#7083b4', forest: '#0f1930', forestDark: '#0a1224',
      meadow: '#16213b', water: '#17264b', ripple: '#3c5590', trail: '#e8ecff', window: '#ffd98a' },
  };
  // the mountain's own rock colours in daylight, what grows on its lower slopes, and what stands in front
  const PEAKS = {
    fuji: { rock: ['#6e7f93', '#4c5b6f'], skirt: { frac: 0.2, ink: 'forest' }, near: 'conifer', fore: 'pines', sunSide: -1 },
    matterhorn: { rock: ['#a49c91', '#6c6762'], skirt: null, near: 'alpine', fore: 'boulders', sunSide: 1 },
    kilimanjaro: { rock: ['#6b7d86', '#4f616c'], skirt: { frac: 0.34, ink: 'forest' }, near: 'savanna', fore: 'acacia', town: true, sunSide: -1 },
    everest: { rock: ['#8b8681', '#5d5a5d'], skirt: null, near: 'wall', fore: 'cairn', sunSide: -1 },
  };

  // Shaded faces: behind every real local peak of a ridge, the face turned away
  // from the sun is one flat wedge, bounded by the ridge down to the next col
  // and a spine running down from the peak.
  function shadeFaces(ridge, sunSide, seed, minProm, bottom) {
    const pts = rdp(ridge.map((y, j) => [j * 4, y]), 5);
    const peaks = [];
    for (let i = 1; i < pts.length - 1; i++) {
      if (pts[i][1] < pts[i - 1][1] && pts[i][1] < pts[i + 1][1]) {
        // prominence: drop to the lower of the two neighbouring cols
        let l = i; while (l > 0 && pts[l - 1][1] >= pts[l][1]) l--;
        let r = i; while (r < pts.length - 1 && pts[r + 1][1] >= pts[r][1]) r++;
        const prom = Math.min(pts[l][1], pts[r][1]) - pts[i][1];
        if (prom >= minProm) peaks.push(i);
      }
    }
    const faces = [];
    const away = -sunSide;
    const rr = rng(seed);
    for (const i of peaks) {
      // walk down the ridge on the side away from the sun until it rises again
      const edge = [pts[i]];
      let j = i;
      while (j + away >= 0 && j + away < pts.length && pts[j + away][1] >= pts[j][1]) { j += away; edge.push(pts[j]); }
      const [px, py] = pts[i];
      const depth = bottom - py;
      const spine = [[px, py]];
      let x = px;
      for (let y = py + 22; y < bottom + 30; y += 24) {
        x += away * (3 + rr() * 4) * (depth / 420) + (rr() - 0.5) * 6;
        spine.push([x, y]);
      }
      const last = edge[edge.length - 1];
      faces.push([...spine, [last[0] + away * 600, bottom + 40], ...edge.slice(1).reverse(), ...[]].concat([]));
      faces[faces.length - 1] = [...edge, [last[0], bottom + 40], ...spine.slice().reverse()];
    }
    return faces;
  }

  function drawCrafted(svg, id, opts) {
    const d = DATA[id];
    const k = PEAKS[id];
    const T = TIMES[opts.time];
    const night = opts.time === 'night';
    svg.textContent = '';
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('preserveAspectRatio', 'xMidYMid slice');
    const defs = el('defs', null, svg);
    const uid = 'c' + Math.floor(Math.random() * 1e9).toString(36);
    const hz = d.hz;
    const waterY = d.water;
    const [sumX, sumY] = d.summit;
    const sunSide = opts.time === 'dusk' ? 1 : opts.time === 'dawn' ? -1 : k.sunSide;
    const litOf = (c) => (T.lit ? mix(c, T.lit, T.litAmt) : c);
    const shadeOf = (c) => (T.shade ? mix(c, T.shade, T.shadeAmt) : c);
    const rockLit = litOf(k.rock[0]);
    const rockShade = shadeOf(k.rock[1]);
    const base = waterY != null ? waterY : H;

    // sky: seven flat steps, concentrated toward the horizon (a screen-print gradient)
    const tones = [T.sky[0], mix(T.sky[0], T.sky[1], 0.5), T.sky[1], mix(T.sky[1], T.sky[2], 0.5), T.sky[2], mix(T.sky[2], T.sky[3], 0.5), T.sky[3]];
    const top = hz - 470;
    const cuts = [0, 0.34, 0.52, 0.66, 0.77, 0.86, 0.93];
    tones.forEach((c, i) => el('rect', { x: 0, y: i ? (top + (hz - top) * cuts[i]).toFixed(1) : 0, width: W, height: H, fill: c }, svg));

    // sun or moon, on the side away from the summit so they never compete
    const awaySide = sumX < W / 2 ? 1 : -1;
    let sunXY;
    if (night) {
      const sr = rng(77);
      for (let i = 0; i < 80; i++) {
        const x = sr() * W; const y = sr() * (hz - 260);
        el('circle', { cx: x.toFixed(1), cy: y.toFixed(1), r: (0.7 + sr() * 1.3).toFixed(2), fill: '#e8ecff', opacity: (0.35 + sr() * 0.6).toFixed(2) }, svg);
      }
      sunXY = [W / 2 + awaySide * 520, 130];
      el('circle', { cx: sunXY[0], cy: sunXY[1], r: 30, fill: T.sun }, svg);
      el('circle', { cx: sunXY[0] + 12, cy: sunXY[1] - 8, r: 26, fill: T.sky[0] }, svg);
    } else if (opts.time === 'day') {
      sunXY = [W / 2 + awaySide * 560, 118];
      el('circle', { cx: sunXY[0], cy: sunXY[1], r: 28, fill: T.sun }, svg);
    } else {
      sunXY = [sunSide < 0 ? 300 : 1300, hz - 60];
      el('circle', { cx: sunXY[0], cy: sunXY[1], r: 104, fill: T.halo }, svg);
      el('circle', { cx: sunXY[0], cy: sunXY[1], r: 66, fill: T.sun }, svg);
    }

    // stratus clouds: long pills on one baseline, kept clear of the summit and the sun
    const clouds = el('g', { class: 'clouds' }, svg);
    const cr = rng(hashStr(id) + 11);
    const spots = [[120, 200], [1120, 150], [560, 120], [1300, 270], [260, 330]].filter(([x, y]) =>
      Math.abs(x + 150 - sumX) > 330 && Math.hypot(x + 150 - sunXY[0], y - sunXY[1]) > 230 && y < sumY - 60);
    spots.slice(0, night ? 1 : 2).forEach(([cx, cy], n) => {
      const s = n ? 0.75 : 1;
      const g = el('g', { 'data-drift': (0.5 + cr() * 0.7).toFixed(2) }, clouds);
      const pills = [[0, 0, 330, 22], [70, -17, 180, 20], [210, -8, 170, 18]].map(([x, y, w, h]) => [cx + x * s, cy + y * s, w * s, h * s]);
      for (const [x, y, w, h] of pills) el('rect', { x, y: y + 5 * s, width: w, height: h, rx: h / 2, fill: T.cloudShade }, g);
      for (const [x, y, w, h] of pills) el('rect', { x, y, width: w, height: h, rx: h / 2, fill: T.cloud }, g);
    });

    // far ranges: real ridges, simplified hard, tinted toward the sky (aerial perspective)
    const nFar = d.peak;
    const farTones = [];
    for (let i = 0; i < nFar; i++) {
      const t = nFar === 1 ? 0.42 : 0.24 + 0.24 * (i / (nFar - 1));
      const c = mix(T.sky[3], rockShade, t);
      farTones.push(c);
      el('path', { d: poly([[0, H], ...rdp(d.ridges[i].map((y, j) => [j * 4, y]), 3.2), [W, H]]), fill: c }, svg);
    }

    // the mountain: real silhouette, one shaded face per real local peak
    const heroR = d.ridges[d.peak];
    const heroPts = rdp(heroR.map((y, j) => [j * 4, y]), 1.1);
    const heroPath = poly([[0, H], ...heroPts, [W, H]]);
    const clipHero = el('clipPath', { id: uid + 'h' }, defs);
    el('path', { d: heroPath }, clipHero);
    el('path', { d: heroPath, fill: rockLit }, svg);
    const faces = shadeFaces(heroR, sunSide, hashStr(id), 46, base);
    const clipShade = el('clipPath', { id: uid + 's' }, defs);
    for (const f of faces) el('path', { d: poly(f) }, clipShade);
    const heroG = el('g', { 'clip-path': 'url(#' + uid + 'h)' }, svg);
    for (const f of faces) el('path', { d: poly(f), fill: rockShade }, heroG);

    // the lower slopes: forest or meadow, as one band with a gently wandering top edge
    if (k.skirt) {
      const yTop = base - (base - sumY) * k.skirt.frac;
      const ink = T[k.skirt.ink];
      const edge = [];
      for (let x = -10; x <= W + 10; x += 40) edge.push([x, yTop + 14 * Math.sin(x / 130 + 1) + 8 * Math.sin(x / 47)]);
      const band = poly([[-10, H], ...edge, [W + 10, H]]);
      el('path', { d: band, fill: mix(ink, rockLit, 0.38) }, heroG);
      el('path', { d: band, fill: mix(ink, rockShade, 0.38), 'clip-path': 'url(#' + uid + 's)' }, heroG);
    }

    // snow: the real snow line, cleaned of jaggies, lit and shaded
    if (d.snow) {
      const runs = [];
      let cur = null;
      d.snow.forEach((v, j) => {
        if (v >= 0 && v > heroR[j] + 0.5) { if (!cur) { cur = []; runs.push(cur); } cur.push(j); } else cur = null;
      });
      const snowG = el('g', { 'clip-path': 'url(#' + uid + 'h)' }, svg);
      for (const run of runs) {
        if (run.length < 3) continue;
        const topE = run.map((j) => [j * 4, heroR[j] - 2]);
        const lowRaw = run.map((j) => [j * 4, d.snow[j]]);
        const low = lowRaw.map((p, i) => {
          let s = 0; let n = 0;
          for (let q = -3; q <= 3; q++) { const v = lowRaw[Math.max(0, Math.min(lowRaw.length - 1, i + q))]; s += v[1]; n++; }
          return [p[0], s / n];
        });
        const shape = poly([...rdp(topE, 1), ...rdp(low.reverse(), 2.6)]);
        el('path', { d: shape, fill: T.snow }, snowG);
        el('path', { d: shape, fill: T.snowShade, 'clip-path': 'url(#' + uid + 's)' }, snowG);
      }
    }

    drawTrail(svg, d, opts.progress == null ? 0.42 : opts.progress, T);

    // water: one flat body, the mirrored mountain and shore forest, ripples in a column
    if (waterY != null) {
      el('rect', { x: 0, y: waterY, width: W, height: H - waterY, fill: T.water }, svg);
      const clipW = el('clipPath', { id: uid + 'w' }, defs);
      el('rect', { x: 0, y: waterY, width: W, height: H - waterY }, clipW);
      const wg = el('g', { 'clip-path': 'url(#' + uid + 'w)' }, svg);
      const mirror = (pts) => pts.map(([x, y]) => [x, 2 * waterY - y]);
      el('path', { d: poly([[0, waterY], ...mirror(heroPts), [W, waterY]]), fill: mix(rockShade, T.water, 0.38) }, wg);
      if (d.snow) el('path', { d: poly([[sumX - 60, waterY], [sumX, 2 * waterY - sumY], [sumX + 60, waterY]]), fill: 'none' }, wg);
      el('rect', { x: 0, y: waterY, width: W, height: 26, fill: mix(T.forestDark, T.water, 0.3) }, wg);
      const rp = rng(hashStr(id) + 3);
      for (let i = 0; i < 7; i++) {
        const y = waterY + 40 + i * (9 + i * 3.2);
        const w = 150 - i * 9 + rp() * 50;
        const x = sumX - w / 2 + (i % 2 ? 1 : -1) * (12 + rp() * 40);
        el('rect', { x: x.toFixed(0), y: y.toFixed(1), width: w.toFixed(0), height: 3, rx: 1.5, fill: T.ripple }, wg);
      }
    }

    // the nearer band, then towns and the foreground
    const nearR = d.ridges[d.ridges.length - 1];
    if (d.ridges.length - 1 > d.peak) drawNear(svg, defs, uid, nearR, k.near, T, rockLit, rockShade, waterY, sunSide, id);
    if (k.town) drawTown(svg, T, night);
    drawFore(svg, k.fore, T, waterY);

    if (opts.grain) {
      const f = el('filter', { id: uid + 'g', x: 0, y: 0, width: '100%', height: '100%' }, defs);
      el('feTurbulence', { type: 'fractalNoise', baseFrequency: '0.85', numOctaves: '2', seed: '3', stitchTiles: 'stitch' }, f);
      el('feColorMatrix', { type: 'saturate', values: '0' }, f);
      const ct = el('feComponentTransfer', null, f);
      el('feFuncA', { type: 'table', tableValues: '0 0.16' }, ct);
      el('rect', { x: 0, y: 0, width: W, height: H, filter: 'url(#' + uid + 'g)', style: 'mix-blend-mode:multiply' }, svg);
    }
    return svg;
  }

  function hashStr(s) { let h = 2166136261; for (const c of s) h = Math.imul(h ^ c.charCodeAt(0), 16777619); return h >>> 0; }

  function drawTrail(svg, d, progress, T) {
    const pts = d.trail;
    const runs = [];
    let cur = null;
    for (const p of pts) {
      if (p[2]) { if (!cur) { cur = []; runs.push(cur); } cur.push(p); } else cur = null;
    }
    const g = el('g', null, svg);
    for (const run of runs) {
      const ahead = run.filter((p) => p[3] >= progress);
      const done = run.filter((p) => p[3] <= progress);
      if (ahead.length > 1) el('path', { d: line(ahead), fill: 'none', stroke: T.trail, 'stroke-width': 2.6, 'stroke-dasharray': '1 8', 'stroke-linecap': 'round', opacity: 0.95 }, g);
      if (done.length > 1) el('path', { d: line(done), fill: 'none', stroke: '#ff6b3d', 'stroke-width': 3.4, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }, g);
    }
    let pos = pts[0];
    for (let i = 1; i < pts.length; i++) {
      if (pts[i][3] >= progress) {
        const a = pts[i - 1]; const b = pts[i]; const t = (progress - a[3]) / Math.max(1e-6, b[3] - a[3]);
        pos = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, b[2]];
        break;
      }
    }
    const [sx, sy] = d.summit;
    el('path', { d: `M${sx},${sy - 2} V${sy - 30} L${sx + 17},${sy - 24} L${sx},${sy - 19}`, fill: '#ff6b3d', stroke: T.trail, 'stroke-width': 2, 'stroke-linejoin': 'round' }, g);
    if (pos[2]) {
      el('circle', { cx: pos[0], cy: pos[1], r: 11, fill: 'none', stroke: T.trail, 'stroke-width': 2.5 }, g);
      el('circle', { cx: pos[0], cy: pos[1], r: 6.5, fill: '#ff6b3d' }, g);
    } else {
      el('circle', { cx: pos[0], cy: pos[1], r: 7, fill: 'none', stroke: '#ff6b3d', 'stroke-width': 2.5 }, g);
    }
  }

  function conifer(x, base, h) {
    // a designed fir: four drooping tiers and a short trunk, one path
    const w = h * 0.36;
    const tiers = 4;
    const pts = [[x, base - h]];
    for (let i = 1; i <= tiers; i++) {
      const y = base - h + (h * 0.86) * (i / tiers);
      const tw = w * (0.38 + 0.62 * (i / tiers));
      pts.push([x + tw, y], [x + tw * 0.42, y - h * 0.035]);
    }
    const right = pts.slice(1);
    const left = right.map(([px, py]) => [2 * x - px, py]).reverse();
    return poly([pts[0], ...right, [x + w * 0.08, base - h * 0.14], [x + w * 0.08, base], [x - w * 0.08, base], [x - w * 0.08, base - h * 0.14], ...left]);
  }

  function drawNear(svg, defs, uid, ridge, kind, T, rockLit, rockShade, waterY, sunSide, id) {
    const bottom = waterY != null ? waterY + 1 : H;
    const tall = Math.max(...ridge) - Math.min(...ridge) > 140;
    if (kind === 'conifer') {
      // a sawtooth of fir tips along the real ridge: groups rise and fall together
      const pts = [];
      let x = -10;
      const rr = rng(4242);
      while (x < W + 20) {
        const s = 8 + rr() * 9;
        const group = 0.55 + 0.45 * Math.sin(x / 160 + 1.3) * Math.sin(x / 61);
        const h = 12 + 22 * Math.max(0, group) + rr() * 7;
        const y = ridgeAt(ridge, Math.max(0, Math.min(W - 1, x + s / 2)));
        pts.push([x, y - h * 0.2], [x + s / 2, y - h], [x + s, y - h * 0.2]);
        x += s * 0.84;
      }
      el('path', { d: poly([[0, bottom], ...pts, [W, bottom]]), fill: T.forest }, svg);
      return;
    }
    const pts = rdp(ridge.map((y, j) => [j * 4, y]), 1.6);
    const path = poly([[0, bottom], ...pts, [W, bottom]]);
    if (kind === 'savanna') {
      // gentle farmland: canopy scallops along the ridge, then two tones of field
      const sc = [];
      const rr = rng(808);
      for (let x = -10; x < W + 20;) {
        const s = 18 + rr() * 18; const h = 5 + rr() * 8;
        const y = ridgeAt(ridge, Math.max(0, Math.min(W - 1, x)));
        sc.push(`Q${(x + s / 2).toFixed(1)},${(y - h * 2).toFixed(1)} ${(x + s).toFixed(1)},${y.toFixed(1)}`);
        x += s;
      }
      el('path', { d: `M0,${bottom} L-10,${ridgeAt(ridge, 0)} ${sc.join(' ')} L${W},${bottom} Z`, fill: mix(T.forest, T.meadow, 0.2) }, svg);
      const fieldY = Math.max(...ridge) + 40;
      el('path', { d: `M0,${H} L0,${fieldY} C 500,${fieldY - 14} 1100,${fieldY + 10} ${W},${fieldY - 6} L${W},${H} Z`, fill: mix(T.meadow, T.forest, 0.25) }, svg);
      return;
    }
    // a tall nearer slope or wall: its own lit and shaded faces
    const lit = kind === 'wall' ? mix(rockLit, '#000000', 0.06) : mix(T.meadow, rockLit, 0.3);
    const shade = kind === 'wall' ? mix(rockShade, '#000000', 0.1) : mix(T.forest, rockShade, 0.45);
    const clip = el('clipPath', { id: uid + 'n' }, defs);
    el('path', { d: path }, clip);
    el('path', { d: path, fill: lit }, svg);
    const g = el('g', { 'clip-path': 'url(#' + uid + 'n)' }, svg);
    const faces = tall ? shadeFaces(ridge, sunSide, hashStr(id) + 9, 40, bottom) : [];
    const clipS = el('clipPath', { id: uid + 'ns' }, defs);
    for (const f of faces) { el('path', { d: poly(f), fill: shade }, g); el('path', { d: poly(f) }, clipS); }
    if (kind === 'alpine' && tall) {
      const rr = rng(hashStr(id) + 21);
      const slopeX = ridge.indexOf(Math.min(...ridge)) * 4;
      for (let i = 0; i < 4; i++) {
        const x = slopeX + (sunSide > 0 ? 1 : 1) * (60 + i * 95 + rr() * 30);
        const y = ridgeAt(ridge, Math.max(0, Math.min(W - 1, x))) + 40 + i * 30 + rr() * 30;
        const w = 70 - i * 9; const h = 26 - i * 3;
        el('path', { d: poly([[x - w / 2, y + h * 0.5], [x - w * 0.3, y - h * 0.4], [x + w * 0.1, y - h * 0.6], [x + w / 2, y + h * 0.5]]), fill: mix(lit, '#8f8a83', 0.6) }, g);
        el('path', { d: poly([[x + w * 0.1, y - h * 0.6], [x + w / 2, y + h * 0.5], [x + w * 0.05, y + h * 0.5]]), fill: mix(shade, '#5a5651', 0.5) }, g);
      }
    }
    if (kind === 'wall') {
      // snow lies deeper where the wall is higher, and thins on the cols
      const lowY = Math.max(...ridge);
      const cap = [];
      for (let j = 0; j < 401; j += 2) {
        const y = ridge[j];
        const depth = Math.max(0, (lowY - y) * 0.32 - 12) * (0.75 + 0.25 * Math.sin(j / 9));
        cap.push([j * 4, y + depth]);
      }
      const shape = poly([...pts, ...rdp(cap, 2).reverse()]);
      el('path', { d: shape, fill: T.snow }, g);
      el('path', { d: shape, fill: T.snowShade, 'clip-path': 'url(#' + uid + 'ns)' }, g);
    }
  }

  function drawTown(svg, T, night) {
    // Moshi on the plain: a few clusters of larger houses in overlapping rows,
    // trees standing in front of them, field strips between the clusters
    const g = el('g', null, svg);
    const rr = rng(31);
    const fade = night ? 0.72 : 0.06;
    const walls = [mix('#efe6d6', T.sky[3], fade), mix('#dccdb2', T.sky[3], fade), mix('#c9b79a', T.sky[3], fade)];
    const roofs = [mix('#aab0b3', T.sky[3], fade * 0.8), mix('#8f979b', T.sky[3], fade * 0.8), mix('#a65a3e', T.sky[3], fade * 0.8)];
    const tree = mix(T.forest, T.meadow, 0.1);
    const treeDark = mix(T.forestDark, T.forest, 0.4);
    const field = [mix(T.meadow, T.forest, 0.18), mix(T.meadow, '#b9a064', night ? 0.05 : 0.22)];
    [[742, 790], [790, 836]].forEach(([y0, y1], i) => el('path', { d: `M0,${y1} L0,${y0} C 520,${y0 - 6} 1080,${y0 + 6} ${W},${y0 - 2} L${W},${y1} Z`, fill: field[i] }, g));
    const clusters = [[300, 230], [820, 300], [1250, 190]];
    for (const [cx, span] of clusters) {
      for (let row = 0; row < 3; row++) {
        const y = 792 + row * 22;
        let x = cx - span / 2 + (row % 2) * 18 + rr() * 8;
        const end = cx + span / 2 - row * 16;
        while (x < end) {
          const w = 34 + Math.floor(rr() * 3) * 8;
          const h = 16 + Math.floor(rr() * 2) * 5;
          const flat = rr() < 0.35;
          el('rect', { x: x.toFixed(1), y: y - h, width: w, height: h, fill: walls[(row + (x | 0)) % 3] }, g);
          if (flat) el('rect', { x: (x - 2).toFixed(1), y: y - h - 4, width: w + 4, height: 4, fill: roofs[1] }, g);
          else el('path', { d: `M${(x - 3).toFixed(1)},${y - h} L${(x + w * 0.5).toFixed(1)},${y - h - 9} L${(x + w + 3).toFixed(1)},${y - h} Z`, fill: roofs[rr() < 0.7 ? 0 : 2] }, g);
          if (night && rr() < 0.6) el('rect', { x: (x + w / 2 - 3).toFixed(1), y: y - h + 5, width: 6, height: 6, fill: T.window }, g);
          x += w + 10 + rr() * 14;
        }
        // trees in front of each row hide some of the houses, so the rows read in depth
        for (let t = 0; t < 3; t++) {
          const tx = cx - span / 2 + rr() * span;
          el('circle', { cx: tx.toFixed(1), cy: y - 4, r: (12 + rr() * 6).toFixed(1), fill: row === 2 ? treeDark : tree }, g);
        }
      }
    }
    for (const [x, r] of [[560, 16], [596, 12], [1040, 15], [1076, 18], [1500, 14]]) el('circle', { cx: x, cy: 800, r, fill: tree }, g);
  }

  function drawFore(svg, kind, T, waterY) {
    const g = el('g', null, svg);
    const shore = waterY != null ? 874 : 862;
    const ground = mix(T.forestDark, T.meadow, 0.3);
    el('path', { d: `M0,${H} L0,${shore} C 400,${shore - 10} 1000,${shore + 8} ${W},${shore - 4} L${W},${H} Z`, fill: ground }, g);
    if (kind === 'pines') {
      el('path', { d: conifer(70, H + 10, 320), fill: T.forestDark }, g);
      el('path', { d: conifer(168, H + 10, 220), fill: T.forestDark }, g);
      el('path', { d: conifer(1540, H + 10, 260), fill: T.forestDark }, g);
    } else if (kind === 'acacia') {
      const x = 1390; const b = H + 6;
      el('path', { d: `M${x - 6},${b} C ${x - 4},${b - 80} ${x + 18},${b - 130} ${x + 6},${b - 190} L${x + 14},${b - 190} C ${x + 28},${b - 128} ${x + 8},${b - 78} ${x + 8},${b} Z`, fill: T.forestDark }, g);
      el('path', { d: `M${x - 150},${b - 196} C ${x - 110},${b - 236} ${x + 110},${b - 246} ${x + 170},${b - 202} C ${x + 120},${b - 190} ${x - 100},${b - 186} ${x - 150},${b - 196} Z`, fill: T.forestDark }, g);
      el('path', { d: `M${x - 40},${b - 214} C ${x + 10},${b - 262} ${x + 90},${b - 250} ${x + 120},${b - 222} C ${x + 60},${b - 214} ${x},${b - 210} ${x - 40},${b - 214} Z`, fill: T.forestDark }, g);
    } else if (kind === 'boulders') {
      for (const [x, s] of [[170, 1], [330, 0.55], [1420, 0.8]]) {
        const y = H - 28;
        el('path', { d: poly([[x - 70 * s, y + 40], [x - 50 * s, y - 34 * s], [x + 6 * s, y - 52 * s], [x + 70 * s, y - 18 * s], [x + 84 * s, y + 40]]), fill: mix(ground, '#8a857e', 0.55) }, g);
        el('path', { d: poly([[x + 6 * s, y - 52 * s], [x + 70 * s, y - 18 * s], [x + 84 * s, y + 40], [x + 10 * s, y + 40]]), fill: mix(ground, '#5a5651', 0.5) }, g);
      }
    } else if (kind === 'cairn') {
      // a cairn close to the viewer, with a short string of prayer flags running out of frame
      const x = 190; let y = H - 16;
      for (const [w, h] of [[130, 36], [104, 32], [76, 28], [48, 24], [26, 20]]) {
        el('rect', { x: x - w / 2, y: y - h, width: w, height: h, rx: h / 2.4, fill: mix('#8a8279', T.forestDark, night(T) ? 0.6 : 0.25) }, g);
        y -= h - 5;
      }
      const flags = ['#2f6fb3', '#f3f1ea', '#c8443a', '#3d8b5c', '#e7b73b'];
      const x1 = x; const y1 = y - 4; const x2 = -20; const y2 = 640;
      const cx = (x1 + x2) / 2; const cy = Math.max(y1, y2) + 40;
      el('path', { d: `M${x1},${y1} Q ${cx},${cy} ${x2},${y2}`, fill: 'none', stroke: mix('#888888', T.forestDark, 0.4), 'stroke-width': 2 }, g);
      for (let i = 1; i < 8; i++) {
        const t = i / 8;
        const px = (1 - t) * (1 - t) * x1 + 2 * (1 - t) * t * cx + t * t * x2;
        const py = (1 - t) * (1 - t) * y1 + 2 * (1 - t) * t * cy + t * t * y2;
        el('rect', { x: px - 12, y: py, width: 24, height: 30, fill: T.lit ? mix(flags[i % 5], T.shade, T.shadeAmt * 0.6) : flags[i % 5] }, g);
      }
    }
  }
  const night = (T) => T === TIMES.night;

  // ---------- section 1: scenery stage ----------
  const stage = { peak: 'fuji', time: 'dawn', version: 'after', grain: true, progress: 0.42 };
  function readParams() {
    const q = new URLSearchParams(location.search);
    for (const key of ['peak', 'time', 'version']) if (q.get(key)) stage[key] = q.get(key);
    if (q.get('grain')) stage.grain = q.get('grain') !== '0';
  }
  function renderStage() {
    const box = document.getElementById('stage');
    const svg = box.querySelector('svg');
    const img = box.querySelector('img');
    const before = stage.version === 'before';
    img.hidden = !before;
    svg.style.display = before ? 'none' : 'block';
    if (before) img.src = BEFORE[stage.peak];
    else drawCrafted(svg, stage.peak, { time: stage.time, grain: stage.grain, progress: stage.progress });
    document.querySelectorAll('[data-set]').forEach((b) => {
      const [k, v] = b.dataset.set.split(':');
      b.setAttribute('aria-pressed', String(String(stage[k]) === v));
    });
    document.getElementById('time-row').classList.toggle('is-off', before);
    document.getElementById('stage-note').textContent = before
      ? 'The current renderer, at midday, as it ships today.'
      : 'The same real ridge, snow line and trail data, drawn with the cleaned-up rules.';
  }

  // ---------- section 2: three app looks ----------
  const P45 = [
    ['CH', 'Matterhorn', 4478], ['JP', 'Mt. Fuji', 3776], ['MY', 'Kinabalu', 4095], ['MA', 'Toubkal', 4167],
    ['ES', 'Teide', 3715], ['US', 'Mount Whitney', 4421], ['CL', 'Villarrica', 2847], ['NZ', 'Taranaki', 2518],
  ];
  const flag = (cc) => String.fromCodePoint(...cc.split('').map((c) => 0x1f1e6 + c.charCodeAt(0) - 65));
  function fillLooks() {
    document.querySelectorAll('[data-scene]').forEach((box) => {
      const svg = document.createElementNS(NS, 'svg');
      box.appendChild(svg);
      const [id, time] = box.dataset.scene.split(':');
      drawCrafted(svg, id, { time, grain: true, progress: 0.0 });
    });
    document.querySelectorAll('[data-peaks]').forEach((ul) => {
      const sel = ul.dataset.peaks;
      for (const [cc, name, el2] of P45) {
        const li = document.createElement('li');
        if (name === sel) li.className = 'on';
        li.innerHTML = '<span class="f">' + flag(cc) + '</span><span class="n">' + name + '</span><span class="e">' + el2.toLocaleString('en-US') + ' m</span>';
        ul.appendChild(li);
      }
    });
    document.querySelectorAll('[data-chips]').forEach((row) => {
      for (const [cc, name] of P45) {
        const s = document.createElement('span');
        s.className = 'chip' + (name === row.dataset.chips ? ' on' : '');
        s.textContent = flag(cc) + ' ' + name;
        row.appendChild(s);
      }
    });
  }

  function fillAtlas() {
    const svg = document.getElementById('atlas-map');
    const world = window.__POLISH_WORLD;
    if (!svg || !world) return;
    let land = '';
    world.rows.forEach((row, i) => {
      const lat = world.latMax - i * world.step;
      if (lat < -58) return;
      for (let j = 0; j < row.length; j++) {
        if (row[j] !== '1') continue;
        const lon = world.lonMin + j * world.step;
        land += '<rect x="' + (lon + 180 - world.step * 0.32).toFixed(1) + '" y="' + (90 - lat - world.step * 0.32).toFixed(1) + '" width="' + (world.step * 0.64).toFixed(2) + '" height="' + (world.step * 0.64).toFixed(2) + '"/>';
      }
    });
    let grat = '';
    for (let lon = -150; lon <= 150; lon += 30) grat += '<path d="M' + (lon + 180) + ',14 V150"/>';
    for (let lat = 60; lat >= -45; lat -= 30) grat += '<path d="M0,' + (90 - lat) + ' H360"/>';
    // the 45-minute peaks light up; the rest of the world's peaks stay quiet dots
    const fit = [['Matterhorn', 45.98, 7.66], ['Mt. Fuji', 35.36, 138.73], ['Kinabalu', 6.08, 116.56], ['Toubkal', 31.06, -7.92],
      ['Teide', 28.27, -16.64], ['Whitney', 36.58, -118.29], ['Villarrica', -39.42, -71.94], ['Taranaki', -39.30, 174.06]];
    const others = [[-33.97, 18.43], [37.75, -119.53], [46.85, -121.76], [53.11, -119.16], [-3.08, 37.35], [27.99, 86.93], [63.07, -151.0],
      [-32.65, -70.01], [-78.53, -85.62], [35.88, 76.51], [43.35, 42.44], [-0.15, 37.31], [19.03, -97.27], [-43.6, 170.14]];
    let pk = '';
    for (const [la, lo] of others) pk += '<circle cx="' + (lo + 180) + '" cy="' + (90 - la) + '" r="1.1" fill="#8d8471"/>';
    for (const [name, la, lo] of fit) {
      const x = lo + 180; const y = 90 - la; const left = x > 250 || name === 'Teide' || name === 'Whitney';
      pk += '<g class="pk"><path d="M' + (x - 2.6) + ',' + (y + 1.8) + ' L' + x + ',' + (y - 2.6) + ' L' + (x + 2.6) + ',' + (y + 1.8) + ' Z" fill="' + (name === 'Mt. Fuji' ? '#ff6b3d' : '#2b2f3a') + '"/>' +
        '<text x="' + (left ? x - 4 : x + 4) + '" y="' + (y + 1.4) + '" text-anchor="' + (left ? 'end' : 'start') + '">' + name + '</text></g>';
    }
    svg.innerHTML = '<g class="grat">' + grat + '</g><g class="land">' + land + '</g>' + pk;
  }

  // ---------- section 3: four ways to begin ----------
  function done(card, text) {
    card.classList.add('is-done');
    card.querySelector('.r-status').textContent = text;
  }
  function reset(card) {
    card.classList.remove('is-done', 'is-armed');
    card.querySelector('.r-status').textContent = card.dataset.hint;
  }

  // 1. tear the permit tag
  function setupTear(card) {
    const tag = card.querySelector('.tag');
    let start = null; let dx = 0; let dy = 0; let torn = false;
    const THRESH = 70;
    const apply = () => {
      const pull = Math.hypot(dx, dy);
      const strain = Math.min(1, pull / THRESH);
      tag.style.transform = `translate(${dx * 0.55}px, ${dy * 0.55}px) rotate(${(dy * 0.08 + dx * 0.04).toFixed(2)}deg)`;
      card.style.setProperty('--strain', strain.toFixed(2));
    };
    const tear = () => {
      torn = true;
      card.classList.add('is-torn');
      tag.style.transform = '';
      card.style.setProperty('--strain', 0);
      setTimeout(() => done(card, 'Permit issued. The tag goes in your logbook; the trail is yours.'), REDUCED ? 0 : 520);
    };
    tag.addEventListener('pointerdown', (e) => { if (torn) return; start = [e.clientX, e.clientY]; capture(tag, e); card.classList.add('is-armed'); });
    tag.addEventListener('pointermove', (e) => { if (!start || torn) return; dx = Math.max(0, e.clientX - start[0]); dy = e.clientY - start[1]; apply(); if (Math.hypot(dx, dy) > THRESH) { start = null; tear(); } });
    const release = () => { if (!start) return; start = null; dx = 0; dy = 0; tag.style.transition = 'transform .25s cubic-bezier(.3,1.6,.5,1)'; apply(); setTimeout(() => { tag.style.transition = ''; }, 260); card.classList.remove('is-armed'); };
    tag.addEventListener('pointerup', release);
    tag.addEventListener('pointercancel', release);
    holdKey(tag, 700, tear, () => torn);
    card.querySelector('.r-reset').addEventListener('click', () => { torn = false; card.classList.remove('is-torn'); reset(card); });
  }

  // 2. clip in
  function setupClip(card) {
    const svg = card.querySelector('svg');
    const biner = svg.querySelector('.biner');
    const gate = svg.querySelector('.gate');
    const rope = svg.querySelector('.rope');
    const bolt = { x: 302, y: 100 };
    const home = { x: 110, y: 140 };
    let pos = Object.assign({}, home); let drag = null; let clipped = false;
    const ropePath = (taut) => taut
      ? `M30,200 L${pos.x + 4},${pos.y + 36}`
      : `M30,200 C 70,236 ${pos.x - 40},${pos.y + 100} ${pos.x + 4},${pos.y + 36}`;
    const place = () => {
      biner.setAttribute('transform', `translate(${pos.x},${pos.y})`);
      rope.setAttribute('d', ropePath(clipped));
      const near = Math.hypot(pos.x - bolt.x, pos.y - bolt.y) < 34;
      card.classList.toggle('is-armed', near && !clipped);
    };
    const toLocal = (e) => { const pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; return pt.matrixTransform(svg.getScreenCTM().inverse()); };
    const clip = () => {
      clipped = true; pos = Object.assign({}, bolt); place();
      gate.setAttribute('transform', 'rotate(0 -11 26)');
      card.classList.add('is-clipped');
      setTimeout(() => done(card, 'Clipped in. On belay: the climb begins.'), REDUCED ? 0 : 420);
    };
    biner.addEventListener('pointerdown', (e) => { if (clipped) return; drag = toLocal(e); drag.ox = pos.x - drag.x; drag.oy = pos.y - drag.y; capture(biner, e); });
    biner.addEventListener('pointermove', (e) => { if (!drag) return; const p = toLocal(e); pos = { x: p.x + drag.ox, y: p.y + drag.oy }; place(); });
    biner.addEventListener('pointerup', () => {
      if (!drag) return; drag = null;
      if (Math.hypot(pos.x - bolt.x, pos.y - bolt.y) < 34) clip();
      else { pos = Object.assign({}, home); place(); }
    });
    holdKey(biner, 600, clip, () => clipped);
    card.querySelector('.r-reset').addEventListener('click', () => { clipped = false; pos = Object.assign({}, home); gate.setAttribute('transform', 'rotate(22 -11 26)'); card.classList.remove('is-clipped'); place(); reset(card); });
    place();
  }

  // 3. punch the ticket
  function setupPunch(card) {
    const btn = card.querySelector('.punch');
    let t0 = 0; let raf = 0; let timer = 0; let punched = false;
    const HOLD = 650;
    const complete = () => {
      if (punched) return;
      punched = true; cancelAnimationFrame(raf); clearTimeout(timer);
      card.classList.add('is-punched'); card.style.setProperty('--press', 0);
      setTimeout(() => done(card, 'Punched: the ticket is valid until the summit.'), REDUCED ? 0 : 480);
    };
    // the ring follows animation frames; a timer guarantees completion even when frames are throttled
    const tick = () => {
      const k = Math.min(1, (performance.now() - t0) / HOLD);
      card.style.setProperty('--press', k.toFixed(3));
      if (k >= 1) { complete(); return; }
      raf = requestAnimationFrame(tick);
    };
    const down = (e) => { if (punched || t0) return; if (e) e.preventDefault(); t0 = performance.now(); card.classList.add('is-armed'); raf = requestAnimationFrame(tick); timer = setTimeout(complete, HOLD + 30); };
    const up = () => { t0 = 0; if (punched) return; cancelAnimationFrame(raf); clearTimeout(timer); card.classList.remove('is-armed'); card.style.setProperty('--press', 0); };
    btn.addEventListener('pointerdown', down);
    btn.addEventListener('pointerup', up);
    btn.addEventListener('pointerleave', up);
    btn.addEventListener('keydown', (e) => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) down(e); });
    btn.addEventListener('keyup', up);
    card.querySelector('.r-reset').addEventListener('click', () => { punched = false; card.classList.remove('is-punched'); reset(card); });
  }

  // 4. sign the register
  function setupSign(card) {
    const pad = card.querySelector('.pad');
    const ink = pad.querySelector('.ink');
    let pts = []; let drawing = false; let signed = false; let len = 0;
    const toLocal = (e) => { const pt = pad.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY; return pt.matrixTransform(pad.getScreenCTM().inverse()); };
    const draw = () => { ink.setAttribute('d', pts.length ? 'M' + pts.map((p) => p.x.toFixed(1) + ',' + p.y.toFixed(1)).join('L') : ''); };
    const finish = () => {
      signed = true;
      card.classList.add('is-signed');
      setTimeout(() => done(card, 'Signed out at 21:40 for the summit. Your word is in the book.'), REDUCED ? 0 : 450);
    };
    pad.addEventListener('pointerdown', (e) => { if (signed) return; drawing = true; capture(pad, e); const p = toLocal(e); pts.push(p); card.classList.add('is-armed'); draw(); });
    pad.addEventListener('pointermove', (e) => { if (!drawing) return; const p = toLocal(e); const q = pts[pts.length - 1]; len += Math.hypot(p.x - q.x, p.y - q.y); pts.push(p); draw(); });
    pad.addEventListener('pointerup', () => { drawing = false; if (len > 110 && !signed) finish(); });
    card.querySelector('.autosign').addEventListener('click', () => {
      if (signed) return;
      const path = 'M12,46 C20,20 30,18 34,40 C38,58 44,30 52,28 C60,26 56,50 66,44 C76,38 80,22 88,30 C96,38 92,48 104,40 C116,32 126,30 150,36';
      ink.setAttribute('d', path);
      ink.classList.add('auto');
      finish();
    });
    card.querySelector('.r-reset').addEventListener('click', () => { signed = false; pts = []; len = 0; ink.classList.remove('auto'); draw(); card.classList.remove('is-signed'); reset(card); });
  }

  function capture(node, e) { try { node.setPointerCapture(e.pointerId); } catch (err) { /* synthetic pointer */ } }

  // ?selftest: perform every ritual with synthetic input, so a snapshot can verify they complete
  function selftest() {
    const tear = document.querySelector('.ritual[data-kind=tear] .tag');
    const r = tear.getBoundingClientRect();
    const ev = (type, x, y) => new PointerEvent(type, { clientX: x, clientY: y, pointerId: 7, bubbles: true });
    tear.dispatchEvent(ev('pointerdown', r.x + 20, r.y + 20));
    tear.dispatchEvent(ev('pointermove', r.x + 140, r.y + 40));
    const key = (node, type) => node.dispatchEvent(new KeyboardEvent(type, { key: ' ', bubbles: true }));
    key(document.querySelector('.ritual[data-kind=clip] .biner'), 'keydown');
    key(document.querySelector('.ritual[data-kind=punch] .punch'), 'keydown');
    document.querySelector('.ritual[data-kind=sign] .autosign').click();
    setTimeout(() => {
      window.__selftest = [...document.querySelectorAll('.ritual')].map((c) => c.dataset.kind + ':' + c.classList.contains('is-done'));
    }, 2200);
  }

  function holdKey(target, ms, fire, isDone) {
    let timer = 0;
    target.addEventListener('keydown', (e) => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat && !isDone()) { e.preventDefault(); timer = setTimeout(fire, ms); } });
    target.addEventListener('keyup', () => clearTimeout(timer));
  }

  // ---------- picks ----------
  function setupPicks() {
    const picks = {};
    const send = document.getElementById('send');
    const summary = document.getElementById('summary');
    const update = () => {
      const s = ['scenery', 'look', 'ritual'].map((k) => picks[k] ? picks[k] : '(not chosen)');
      summary.textContent = 'Scenery: ' + s[0] + '. Look: ' + s[1] + '. Begin by: ' + s[2] + '.';
      send.disabled = !(picks.scenery && picks.look && picks.ritual);
    };
    document.querySelectorAll('[data-pick]').forEach((b) => b.addEventListener('click', () => {
      const [k, v] = b.dataset.pick.split('|');
      picks[k] = v;
      document.querySelectorAll('[data-pick^="' + k + '|"]').forEach((o) => o.setAttribute('aria-pressed', String(o === b)));
      update();
    }));
    send.addEventListener('click', () => {
      const msg = 'My picks for the Summit polish round: scenery = ' + picks.scenery + '; app look = ' + picks.look + '; begin the climb by = ' + picks.ritual + '.';
      if (window.hermes && window.hermes.send) window.hermes.send(msg);
      send.textContent = 'Sent';
    });
    update();
  }

  // ---------- motion: clouds drift a little ----------
  function drift(now) {
    document.querySelectorAll('.clouds > g').forEach((g) => {
      const s = Number(g.dataset.drift || 1);
      g.setAttribute('transform', 'translate(' + (((now / 1000) * 6 * s) % 220 - 40).toFixed(1) + ',0)');
    });
    requestAnimationFrame(drift);
  }

  function init() {
    if (new URLSearchParams(location.search).has('static')) document.documentElement.classList.add('static');
    readParams();
    document.querySelectorAll('[data-set]').forEach((b) => b.addEventListener('click', () => {
      const [k, v] = b.dataset.set.split(':');
      stage[k] = k === 'grain' ? v === 'true' : v;
      renderStage();
    }));
    const slider = document.getElementById('progress');
    slider.addEventListener('input', () => { stage.progress = Number(slider.value) / 100; renderStage(); });
    renderStage();
    fillLooks();
    fillAtlas();
    document.querySelectorAll('.ritual').forEach((card) => {
      card.dataset.hint = card.querySelector('.r-status').textContent;
      ({ tear: setupTear, clip: setupClip, punch: setupPunch, sign: setupSign })[card.dataset.kind](card);
    });
    setupPicks();
    if (!REDUCED) requestAnimationFrame(drift);
    if (new URLSearchParams(location.search).has('selftest')) setTimeout(selftest, 300);
    window.__polish = { stage: !!document.querySelector('#stage svg path'), looks: document.querySelectorAll('[data-scene] svg path').length > 0, rituals: document.querySelectorAll('.ritual').length };
  }
  init();
})();
