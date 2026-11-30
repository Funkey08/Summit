// assets-v1 board: the designed asset library placed into three real views.
// Prototype of the Swift placer: terrain-standing anchors, depth scaling,
// clustered (never gridded) placement, wind on cloth.
(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const W = 1600;
  const H = 900;
  const ASSETS = window.__ASSETS;          // name -> svg text
  const PEAKS = window.__PEAKS;            // id -> slim mountain
  const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;

  // ---------- helpers ----------
  function rng(seed) {
    let a = seed >>> 0;
    return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  const gauss = (r) => { let u = 0; for (let i = 0; i < 4; i++) u += r(); return (u - 2) / 0.58; };
  const hex = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
  const toHex = (c) => '#' + c.map((v) => Math.round(Math.max(0, Math.min(255, v))).toString(16).padStart(2, '0')).join('');
  const mix = (a, b, t) => { const x = hex(a); const y = hex(b); return toHex(x.map((v, i) => v + (y[i] - v) * t)); };
  const el = (tag, attrs, parent) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; };
  function rdp(pts, eps) {
    if (pts.length < 3) return pts;
    let idx = 0; let dmax = 0;
    const [x1, y1] = pts[0]; const [x2, y2] = pts[pts.length - 1];
    const dx = x2 - x1; const dy = y2 - y1; const len = Math.hypot(dx, dy) || 1;
    for (let i = 1; i < pts.length - 1; i++) { const d = Math.abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / len; if (d > dmax) { dmax = d; idx = i; } }
    if (dmax <= eps) return [pts[0], pts[pts.length - 1]];
    return rdp(pts.slice(0, idx + 1), eps).slice(0, -1).concat(rdp(pts.slice(idx), eps));
  }
  const poly = (pts) => 'M' + pts.map((p) => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('L') + 'Z';
  // smooth closed shape through points (Catmull-Rom to Bezier), for hand-drawn ground
  function smooth(pts, closed) {
    const n = pts.length; let d = 'M' + pts[0][0].toFixed(1) + ',' + pts[0][1].toFixed(1);
    const P = (i) => pts[closed ? (i + n) % n : Math.max(0, Math.min(n - 1, i))];
    for (let i = 0; i < (closed ? n : n - 1); i++) {
      const p0 = P(i - 1); const p1 = P(i); const p2 = P(i + 1); const p3 = P(i + 2);
      d += 'C' + (p1[0] + (p2[0] - p0[0]) / 6).toFixed(1) + ',' + (p1[1] + (p2[1] - p0[1]) / 6).toFixed(1) + ' ' +
        (p2[0] - (p3[0] - p1[0]) / 6).toFixed(1) + ',' + (p2[1] - (p3[1] - p1[1]) / 6).toFixed(1) + ' ' + p2[0].toFixed(1) + ',' + p2[1].toFixed(1);
    }
    return d + (closed ? 'Z' : '');
  }

  // ---------- asset library ----------
  const LIB = {};
  for (const name in ASSETS) {
    const t = ASSETS[name];
    const box = t.match(/viewBox="([^"]+)"/)[1].split(/\s+/).map(Number);
    const paths = [...t.matchAll(/<path class="(\w+) (\w+)" d="([^"]+)"([^>]*)\/>/g)].map((m) => ({ mat: m[1], tone: m[2], d: m[3], sw: (m[4].match(/stroke-width="([\d.]+)"/) || [])[1] }));
    const h = Number(t.match(/data-height-m="([\d.]+)"/)[1]);
    LIB[name] = { box, paths, h, top: t.includes('data-anchor="top"') };
  }
  const variants = (prefix) => Object.keys(LIB).filter((k) => k.startsWith(prefix));

  // ---------- palettes per time (role colours; a theme owns these) ----------
  const TIME = {
    day: { sky: ['#9fc8d8', '#b3d4df', '#c6dfe3', '#d7e7e3'], haze: '#cfe1e2', sun: '#fffaf0', rockLit: null, light: 0, night: 0,
      M: { foliage: ['#6f8f4e', '#93ad62', '#4f6d3e'], trunk: ['#6b5443', '#7d6552', '#54412f'], leaf: ['#7aa04c', '#9cbd62', '#5a7d3a'], stem: ['#8aa35a', '#9cb468', '#6d8746'],
        wall: ['#ece2cf', '#f6eee0', '#c9bca3'], paint: ['#3f7f8a', '#4f939e', '#326870'], roof: ['#a9a39a', '#c4beb3', '#8a847b'], rust: ['#a4674a', '#bb7c58', '#7e4e3a'], opening: ['#4a4038', '#4a4038', '#3a322b'],
        rock: ['#a59a8c', '#c2b8a9', '#82786c'], cloth: ['#3b72b0', '#4a82c0', '#2f5f95'], line: '#00000026' },
      ground: ['#a9a86c', '#9a9a62', '#8c905a', '#b3ac76'], field: ['#b9b071', '#8fa05a', '#c4b27a', '#a0a866'], water: '#79a9ba', ripple: '#b7d6dd', road: '#c9b38c' },
    golden: { sky: ['#e9b07e', '#f1c08e', '#f6d0a0', '#f8dcb2'], haze: '#f1d0ac', sun: '#fff0c8', light: 0.35, night: 0,
      M: { foliage: ['#7a8a46', '#b3a75a', '#4e5e3c'], trunk: ['#6e4f3a', '#9a6a46', '#4e3a2c'], leaf: ['#8a9a44', '#c0b058', '#5c6c3c'], stem: ['#94984f', '#b9ac5f', '#6c7444'],
        wall: ['#f0d6b2', '#ffe3bd', '#b9a08a'], paint: ['#4c7a78', '#6a8f80', '#35575e'], roof: ['#b49a84', '#e0b58c', '#7e7280'], rust: ['#b86a44', '#d88a5a', '#7e4c40'], opening: ['#4a3a34', '#4a3a34', '#3a2e2a'],
        rock: ['#b39a84', '#e0b897', '#7c6e74'], cloth: ['#4a72a8', '#6a8cb8', '#38578a'], line: '#00000026' },
      ground: ['#b8a066', '#a8925c', '#9a8656', '#c4ac72'], field: ['#c9ad6c', '#a29a58', '#d4b678', '#b2a262'], water: '#9a9aa6', ripple: '#f0c79a', road: '#d6b88c' },
    night: { sky: ['#0f1834', '#142042', '#19284e', '#1f3058'], haze: '#22325a', sun: '#efe8cf', light: 0, night: 1,
      M: { foliage: ['#22324a', '#2c3e5a', '#18243a'], trunk: ['#1c2436', '#232d42', '#141b2a'], leaf: ['#243652', '#2e4462', '#1a2840'], stem: ['#26364e', '#2e4058', '#1c2a3e'],
        wall: ['#4a5674', '#58668a', '#36405a'], paint: ['#2c4256', '#324a60', '#223444'], roof: ['#3e4a66', '#4c5a7a', '#2c3650'], rust: ['#43445e', '#525472', '#30314a'], opening: ['#1a2030', '#1a2030', '#141826'],
        rock: ['#3a4460', '#4a5676', '#2a3248'], cloth: ['#2e4470', '#3a5482', '#24365a'], line: '#00000040', glow: '#ffd98a' },
      ground: ['#1f2a42', '#1c263c', '#192236', '#222e48'], field: ['#222e46', '#1e2a40', '#26324c', '#202c44'], water: '#1a2850', ripple: '#3c5590', road: '#2e3a56' },
  };
  const CLOTH = { day: ['#2f6fb3', '#f1eee4', '#c8443a', '#3d8b5c', '#e7b73b'], golden: ['#4a6aa6', '#f6dcbc', '#d0583a', '#5a8a5a', '#f0b84a'], night: ['#2a3f6a', '#5d6888', '#4a3450', '#2a4a48', '#5a5440'] };

  // draw one asset instance: anchor at (x, y), `s` frame units per metre
  let clipN = 0;
  function put(g, name, x, y, s, opts) {
    const a = LIB[name];
    const T = opts.T;
    const unitH = a.top ? a.box[3] - 2 : -a.box[1] - 2;   // drawn height in asset units (viewBox margin excluded)
    const scale = (a.h * s) / unitH;                    // asset units -> frame units, by real height
    const flip = opts.flip ? -1 : 1;
    const outer = el('g', { transform: `translate(${x.toFixed(1)},${y.toFixed(1)}) rotate(${(opts.rot || 0).toFixed(2)}) ${opts.skew ? 'skewX(' + opts.skew.toFixed(2) + ')' : ''} scale(${(scale * flip).toFixed(4)},${scale.toFixed(4)})` }, g);
    const bases = {};
    for (const p of a.paths) if (p.tone === 'base') bases[p.mat] = p.d;
    const clips = {};
    for (const p of a.paths) {
      let mat = p.mat === 'roof' && opts.rust ? 'rust' : p.mat;
      const cols = (opts.colors && opts.colors[mat]) || T.M[mat] || ['#f0f', '#f0f', '#f0f'];
      let fill;
      if (p.tone === 'glow') { if (!T.M.glow || (opts.dark)) continue; fill = T.M.glow; }
      else if (p.tone === 'line') { el('path', { d: p.d, fill: 'none', stroke: T.M.line, 'stroke-width': p.sw || 1, 'stroke-linecap': 'round' }, outer); continue; }
      else fill = cols[{ base: 0, lit: 1, shade: 2 }[p.tone]];
      if (opts.haze) fill = mix(fill, T.haze, opts.haze);
      const attrs = { d: p.d, fill };
      if ((p.tone === 'lit' || p.tone === 'shade') && bases[p.mat]) {
        if (!clips[p.mat]) { const id = 'k' + (clipN++); const cp = el('clipPath', { id }, outer); el('path', { d: bases[p.mat] }, cp); clips[p.mat] = id; }
        attrs['clip-path'] = `url(#${clips[p.mat]})`;
      }
      el('path', attrs, outer);
    }
    return outer;
  }

  // ---------- the mountain itself (kept simple here; the assets are the subject) ----------
  function mountain(svg, d, T, sunLeft, nearRock) {
    const hz = d.hz;
    const tones = [T.sky[0], mix(T.sky[0], T.sky[1], 0.5), T.sky[1], mix(T.sky[1], T.sky[2], 0.5), T.sky[2], mix(T.sky[2], T.sky[3], 0.5), T.sky[3]];
    const top = hz - 470; const cuts = [0, 0.34, 0.52, 0.66, 0.77, 0.86, 0.93];
    tones.forEach((c, i) => el('rect', { x: 0, y: i ? (top + (hz - top) * cuts[i]).toFixed(1) : 0, width: W, height: H, fill: c }, svg));
    if (T.night) { const r = rng(9); for (let i = 0; i < 90; i++) el('circle', { cx: r() * W, cy: r() * (hz - 280), r: 0.7 + r() * 1.2, fill: '#e8ecff', opacity: 0.35 + r() * 0.6 }, svg); }
    const rock = T.night ? ['#2c3858', '#1e2742'] : T.light ? ['#b89482', '#6e6680'] : ['#8a8f99', '#626774'];
    for (let i = 0; i < d.peak; i++) el('path', { d: poly([[0, H], ...rdp(d.ridges[i].map((y, j) => [j * 4, y]), 3), [W, H]]), fill: mix(T.sky[3], rock[1], 0.25 + 0.2 * i / Math.max(1, d.peak - 1)) }, svg);
    const hero = rdp(d.ridges[d.peak].map((y, j) => [j * 4, y]), 1.1);
    const heroD = poly([[0, H], ...hero, [W, H]]);
    el('path', { d: heroD, fill: rock[0] }, svg);
    const cp = el('clipPath', { id: 'hero' + svg.id }, svg); el('path', { d: heroD }, cp);
    const g = el('g', { 'clip-path': `url(#hero${svg.id})` }, svg);
    const [sx, sy] = d.summit; const away = sunLeft ? 1 : -1;
    const spine = [[sx, sy]]; const r = rng(5); let x = sx;
    for (let y = sy + 24; y < H + 30; y += 24) { x += away * (4 + r() * 5) + (r() - 0.5) * 6; spine.push([x, y]); }
    el('path', { d: poly([...spine, [away > 0 ? W + 20 : -20, H + 30], [away > 0 ? W + 20 : -20, sy - 10]]), fill: rock[1] }, g);
    if (d.snow) {
      const runs = []; let cur = null;
      d.snow.forEach((v, j) => { if (v >= 0 && v > d.ridges[d.peak][j] + 0.5) { if (!cur) { cur = []; runs.push(cur); } cur.push(j); } else cur = null; });
      const snow = T.night ? ['#aebde0', '#7083b4'] : T.light ? ['#ffe6cc', '#b7a6c2'] : ['#fbfaf5', '#c3d4e3'];
      for (const run of runs) {
        if (run.length < 3) continue;
        const topE = run.map((j) => [j * 4, d.ridges[d.peak][j] - 2]);
        const low = run.map((j, i) => { let s = 0; let n = 0; for (let q = -3; q <= 3; q++) { s += d.snow[run[Math.max(0, Math.min(run.length - 1, i + q))]]; n++; } return [j * 4, s / n]; });
        el('path', { d: poly([...rdp(topE, 1), ...rdp(low.reverse(), 2.6)]), fill: snow[0] }, g);
      }
    }
    for (let i = d.peak + 1; i < d.ridges.length; i++) {
      const pts = rdp(d.ridges[i].map((y, j) => [j * 4, y]), 2);
      el('path', { d: poly([[0, H], ...pts, [W, H]]), fill: nearRock ? mix(rock[1], '#000000', 0.06) : mix(rock[1], T.ground[2], 0.55) }, svg);
      if (nearRock) {
        const snow = T.night ? '#8ea0c8' : T.light ? '#f2d4c0' : '#eef2f4';
        const low = Math.max(...d.ridges[i]);
        const cap = []; for (let j = 0; j < 401; j += 2) { const y = d.ridges[i][j]; const patch = Math.max(0, 0.55 + 0.5 * Math.sin(j / 7.3 + 1) + 0.3 * Math.sin(j / 2.9)); cap.push([j * 4, y + Math.max(0, (low - y) * 0.34 - 6) * Math.min(1.2, patch)]); }
        el('path', { d: poly([...pts, ...rdp(cap, 2).reverse()]), fill: snow }, svg);
      }
    }
  }

  // ---------- vignette 1: Lake Kawaguchi shore ----------
  function kawaguchi(svg, T, seed) {
    const d = PEAKS.fuji;
    mountain(svg, d, T, true);
    const wy = d.water || 760;
    el('rect', { x: 0, y: wy, width: W, height: H - wy, fill: T.water }, svg);
    // far shore: a soft band of broadleaf forest, drawn as one lumpy silhouette with a few crowns standing out
    const r = rng(seed);
    const far = []; for (let x = -20; x <= W + 20; x += 26) far.push([x, wy - 10 - 8 * Math.sin(x / 180) - r() * 7]);
    el('path', { d: smooth([[-20, wy + 2], ...far, [W + 20, wy + 2]], false) + `L${W + 20},${wy + 2}L-20,${wy + 2}Z`, fill: mix(T.M.foliage[2], T.haze, 0.45) }, svg);
    const farG = el('g', {}, svg);
    for (let i = 0; i < 26; i++) { const x = r() * W; put(farG, variants('tree/broadleaf')[i % 3], x, wy + 1, 0.85 + r() * 0.5, { T, haze: 0.42 }); }
    // ripples under the mountain
    for (let i = 0; i < 6; i++) { const y = wy + 26 + i * (8 + i * 3); const w = 140 - i * 10 + r() * 40; el('rect', { x: d.summit[0] - w / 2 + (i % 2 ? 14 : -14), y, width: w, height: 2.5, rx: 1.2, fill: T.ripple, opacity: 0.8 }, svg); }
    // near shore: grassy bank with a clump of broadleaf trees on the left and a lone tree on the right
    const bank = [[-20, 812], [140, 806], [300, 818], [460, 838], [620, 860], [800, 872], [1000, 868], [1200, 852], [1380, 836], [1620, 828]];
    el('path', { d: smooth(bank, false) + `L${W + 20},${H + 10}L-20,${H + 10}Z`, fill: T.ground[1] }, svg);
    const groundAt = (x) => { for (let i = 1; i < bank.length; i++) if (x <= bank[i][0]) { const t = (x - bank[i - 1][0]) / (bank[i][0] - bank[i - 1][0]); return bank[i - 1][1] + (bank[i][1] - bank[i - 1][1]) * t; } return bank[bank.length - 1][1]; };
    const items = [];
    const clump = (cx, n, spread, sBase) => { for (let i = 0; i < n; i++) { const x = cx + gauss(r) * spread; items.push({ name: variants('tree/broadleaf')[Math.floor(r() * 3)], x, y: groundAt(x) + 2 + r() * 10, s: sBase * (0.88 + r() * 0.24) }); } };
    clump(150, 5, 90, 15); clump(1430, 2, 50, 13); clump(720, 3, 60, 9);
    items.push({ name: 'tree/broadleaf-a', x: 1590, y: H + 6, s: 34 });
    for (let i = 0; i < 3; i++) { const x = 380 + r() * 900; items.push({ name: 'rock/boulder-' + 'ab'[i % 2], x, y: groundAt(x) + 4, s: 9 }); }
    items.sort((a, b) => a.y - b.y).forEach((it) => put(svg, it.name, it.x, it.y, it.s, { T }));
  }

  // ---------- vignette 2: Kilimanjaro above the Moshi foothills ----------
  function moshi(svg, T, seed) {
    const d = PEAKS.kilimanjaro;
    mountain(svg, d, T, true);
    const r = rng(seed);
    // the plain as depth: d=0 at the far edge (y0), d=1 at the bottom of the frame
    const y0 = 690; const y1 = H + 40;
    const depthY = (t, x) => y0 + (y1 - y0) * Math.pow(t, 1.5) + 8 * Math.sin(x / 210 + t * 4) * (1 - t * 0.6);
    const scaleAt = (t) => 1.6 + 12 * Math.pow(t, 1.5);
    // ground with hand-drawn field patches, larger and fewer toward the viewer
    el('path', { d: `M0,${y0 - 6} ` + smooth([[0, y0 - 6], [400, y0 - 12], [800, y0 - 4], [1200, y0 - 14], [1600, y0 - 6]], false).slice(1) + `L${W},${H}L0,${H}Z`, fill: T.ground[0] }, svg);
    for (let row = 0; row < 7; row++) {
      const t = (row + 0.5) / 7;
      for (let x = -60 + r() * 80; x < W + 60;) {
        const w = 80 + 260 * t + r() * 120; const h = 6 + 40 * t * t;
        const cx = x + w / 2; const cy = depthY(t, cx);
        const pts = []; for (let k = 0; k < 9; k++) { const a = (k / 9) * Math.PI * 2; pts.push([cx + Math.cos(a) * w / 2 * (0.86 + r() * 0.2), cy + Math.sin(a) * h / 2 * (0.8 + r() * 0.3)]); }
        if (r() < 0.62) el('path', { d: smooth(pts, true), fill: T.field[Math.floor(r() * 4)] }, svg);
        x += w + 10 + r() * 60;
      }
    }
    // a red-earth road winding toward the viewer
    const road = []; for (let t = 0; t <= 1.001; t += 0.05) { const x = 900 + 260 * Math.sin(t * 2.6) - 300 * t; road.push([x, depthY(t, x)]); }
    const left = road.map(([x, y], i) => [x - (1.2 + 26 * Math.pow(i / 20, 1.5)), y]); const right = road.map(([x, y], i) => [x + (1.2 + 26 * Math.pow(i / 20, 1.5)), y]).reverse();
    el('path', { d: smooth([...left, ...right], true), fill: T.road }, svg);
    // villages: three clusters along the road and on the flat, gardens of bananas and trees around houses
    const items = [];
    const houses = variants('house/moshi');
    const cluster = (cx, ct, n) => {
      const placed = [];
      for (let i = 0, tries = 0; i < n && tries < n * 20; tries++) {
        const t = Math.max(0.02, Math.min(0.98, ct + gauss(r) * 0.06));
        const s = scaleAt(t);
        const x = cx + gauss(r) * (60 + 220 * t);
        if (placed.some((p) => Math.abs(p.x - x) < 24 * s / 1.6 && Math.abs(p.t - t) < 0.035)) continue;
        placed.push({ x, t }); i++;
        const y = depthY(t, x) + 1;
        items.push({ name: houses[Math.floor(r() * houses.length)], x, y, s, rust: r() < 0.55, colors: r() < 0.35 ? { wall: [['#e9c9a6', '#f4d7b6', '#c4a688'], ['#cfdcd2', '#dfe9e0', '#a9b9ae'], ['#e8d6a8', '#f3e3b8', '#c4b086']][Math.floor(r() * 3)] } : null });
        const garden = 1 + Math.floor(r() * 3);
        for (let k = 0; k < garden; k++) { const bx = x + (r() < 0.5 ? -1 : 1) * (14 + r() * 14) * s / 1.6; items.push({ name: variants('plant/banana')[Math.floor(r() * 2)], x: bx, y: depthY(t, bx) + 2 + r() * 3, s: s * (0.9 + r() * 0.3), rot: (r() - 0.5) * 6 }); }
        if (r() < 0.6) { const tx = x + (r() - 0.5) * 50 * s / 1.6; items.push({ name: 'tree/broadleaf-' + 'ab'[Math.floor(r() * 2)], x: tx, y: depthY(t, tx) + 3, s: s * 0.9 }); }
      }
    };
    cluster(860, 0.16, 8); cluster(330, 0.34, 7); cluster(1250, 0.52, 6); cluster(620, 0.74, 4);
    // a big umbrella thorn close to the viewer frames the view, cropped by the edge
    items.push({ name: 'tree/acacia-a', x: 1520, y: depthY(0.97, 1520) + 2, s: scaleAt(0.97) * 1.05 });
    for (let i = 0; i < 5; i++) { const x = 1380 + r() * 220; items.push({ name: variants('plant/banana')[i % 2], x, y: depthY(0.9, x) + r() * 20, s: scaleAt(0.92) }); }
    // acacias in the open, more of them far away, never in a row
    for (let i = 0; i < 16; i++) { const t = Math.pow(r(), 1.6) * 0.9; const x = r() * W; items.push({ name: variants('tree/acacia')[Math.floor(r() * 2)], x, y: depthY(t, x) + 1, s: scaleAt(t) * (0.85 + r() * 0.3), haze: (1 - t) * 0.25 }); }
    items.sort((a, b) => a.y - b.y).forEach((it) => put(svg, it.name, it.x, it.y, it.s, { T, rust: it.rust, colors: it.colors, rot: it.rot, haze: it.haze }));
  }

  // ---------- vignette 3: Everest from Kala Patthar, with prayer flags in the wind ----------
  const flagLines = [];
  function everest(svg, T, seed) {
    const d = PEAKS.everest;
    mountain(svg, d, T, false, true);
    const r = rng(seed);
    // the rocky top of Kala Patthar in front
    const crest = [[-20, 790], [140, 760], [260, 742], [330, 738], [420, 752], [600, 790], [820, 820], [1100, 840], [1400, 846], [1620, 840]];
    el('path', { d: smooth(crest, false) + `L${W + 20},${H + 10}L-20,${H + 10}Z`, fill: mix(T.M.rock[2], T.ground[2], 0.5) }, svg);
    const items = [];
    for (let i = 0; i < 9; i++) { const x = r() * 900; const y = 770 + r() * 110; items.push({ name: 'rock/boulder-' + 'ab'[i % 2], x, y, s: 10 + r() * 10 }); }
    // the summit cairn: stacked boulders of decreasing size, slightly off-axis
    let cy = 786; const cx = 300;
    for (const [s, off] of [[46, 0], [36, 10], [29, -8], [22, 5], [16, -3]]) { items.push({ name: 'rock/boulder-' + (s > 30 ? 'b' : 'a'), x: cx + off, y: cy, s, top: true }); cy -= s * (s > 30 ? 0.95 : 1.4); }
    items.sort((a, b) => a.y - b.y).forEach((it) => put(svg, it.name, it.x, it.y, it.s, { T }));
    // three strings of lungta from the cairn: catenaries to off-frame anchors
    const g = el('g', { class: 'flags' }, svg);
    const strings = [[cx, cy + 8, -40, 560, 60], [cx + 6, cy + 6, 1010, 760, 90], [cx - 4, cy + 10, 60, 960, 40]];
    strings.forEach(([x1, y1, x2, y2, sag], si) => flagLines.push({ g: el('g', {}, g), x1, y1, x2, y2, sag, seed: seed + si * 17, T, n: Math.round(Math.hypot(x2 - x1, y2 - y1) / 46) }));
  }
  function drawFlags(time) {
    for (const L of flagLines) {
      L.g.textContent = '';
      const r = rng(L.seed);
      const gust = 0.6 + 0.4 * Math.sin(time * 0.7 + L.seed);
      const sag = L.sag * (1 - 0.18 * gust);
      const at = (t) => [L.x1 + (L.x2 - L.x1) * t, L.y1 + (L.y2 - L.y1) * t + sag * 4 * t * (1 - t)];
      const pts = []; for (let i = 0; i <= 24; i++) pts.push(at(i / 24));
      el('path', { d: 'M' + pts.map((p) => p.join(',')).join('L'), fill: 'none', stroke: L.T.night ? '#56607e' : '#6b5a4a', 'stroke-width': 1.4 }, L.g);
      const cols = CLOTH[L.T.night ? 'night' : L.T.light ? 'golden' : 'day'];
      for (let i = 1; i < L.n; i++) {
        const t = i / L.n; const [x, y] = at(t); const [xa, ya] = at(t + 0.01);
        const tangent = Math.atan2(ya - y, xa - x) * 180 / Math.PI;
        const flutter = Math.sin(time * 3.1 + i * 0.9 + L.seed) * 9 * gust + (r() - 0.5) * 10;
        const skew = 10 * gust + Math.sin(time * 2.3 + i) * 6;
        const name = r() < 0.6 ? 'cloth/prayer-flag-a' : 'cloth/prayer-flag-b';
        const col = cols[(i - 1) % 5]; const fade = r() * 0.25;
        put(L.g, name, x, y, 115 * (0.85 + r() * 0.3), { T: L.T, rot: tangent + flutter, skew, colors: { cloth: [mix(col, '#d8d2c4', fade), mix(col, '#ffffff', 0.12 + fade), mix(col, '#000000', 0.22)] } });
      }
    }
  }

  // ---------- board ----------
  const state = { time: 'day' };
  function render() {
    flagLines.length = 0;
    document.querySelectorAll('svg.scene').forEach((svg) => {
      svg.textContent = '';
      const T = TIME[state.time];
      ({ kawaguchi, moshi, everest })[svg.dataset.v](svg, T, Number(svg.dataset.seed));
    });
    drawFlags(0);
    document.querySelectorAll('[data-time]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.time === state.time)));
  }
  document.querySelectorAll('[data-time]').forEach((b) => b.addEventListener('click', () => { state.time = b.dataset.time; render(); }));
  document.querySelectorAll('[data-reseed]').forEach((b) => b.addEventListener('click', () => {
    const svg = document.getElementById(b.dataset.reseed); svg.dataset.seed = String(Math.floor(Math.random() * 1e6)); render();
  }));
  const q = new URLSearchParams(location.search);
  if (q.get('time')) state.time = q.get('time');
  render();
  if (!REDUCED && !q.has('static')) { const t0 = performance.now(); const tick = (now) => { drawFlags((now - t0) / 1000); requestAnimationFrame(tick); }; requestAnimationFrame(tick); }
  window.__assets = { scenes: document.querySelectorAll('svg.scene path').length > 100, assets: Object.keys(LIB).length };
})();
