// ================= block-art renderers (spliced into scenery-v3-blocks.html) =================
function rdp(pts, eps) {
  if (pts.length < 3) return pts.slice();
  const [ax, ay] = pts[0], [bx, by] = pts[pts.length - 1], dx = bx - ax, dy = by - ay, len = Math.hypot(dx, dy) || 1;
  let dmax = 0, idx = 0;
  for (let i = 1; i < pts.length - 1; i++) { const d = Math.abs(dy * pts[i][0] - dx * pts[i][1] + bx * ay - by * ax) / len; if (d > dmax) { dmax = d; idx = i; } }
  if (dmax <= eps) return [pts[0], pts[pts.length - 1]];
  return rdp(pts.slice(0, idx + 1), eps).slice(0, -1).concat(rdp(pts.slice(idx), eps));
}
const ridgePts = r => r.map((y, i) => [i * 4, y]);
function snowRuns(prep, L, nz) {
  const s = Array.from({ length: 401 }, (_, i) => snowLower(prep, L, i * 4, nz)), runs = [];
  let cur = null;
  for (let i = 0; i < 401; i++) { if (s[i] > 0) { if (!cur) runs.push(cur = []); cur.push(i); } else cur = null; }
  return runs.filter(run => run.length > 1).map(run => run.map(i => [i * 4, L.r[i]]).concat(run.slice().reverse().map(i => [i * 4, s[i]])));
}

class BlockBase {
  constructor(cv, o) { Object.assign(this, o); this.cv = cv; this.ctx = cv.getContext('2d'); }
  size() {
    const dpr = Math.min(2, window.devicePixelRatio || 1), w = Math.round(this.cv.clientWidth * dpr) || 600, h = Math.round(w * 9 / 16);
    if (this.cv.width !== w || this.cv.height !== h) { this.cv.width = w; this.cv.height = h; }
    this.dpr = dpr; this.k = w / W0; this.w = w; this.h = h;
  }
  setScene(prep, pal) {
    this.size(); this.prep = prep; this.pal = this.adapt ? this.adapt(prep, pal) : pal; this.movers = makeMovers(prep, 5);
    const { w, h } = this;
    this.sky = canvas(w, h); this.paintSky(this.sky.getContext('2d'));
    this.far = canvas(w, h); this.front = canvas(w, h);
    prep.layers.forEach((L, i) => this.paintLayer((i < prep.peak ? this.far : this.front).getContext('2d'), L, i));
    this.upper = canvas(w, h);
    const cr = rng(19);
    this.cloudSprites = this.movers.clouds.map(c => this.cloudSprite(cr, c.w * this.k, c.h * this.k, c.kind));
    if (this.post) this.post();
  }
  silhouette(g, pts) { const k = this.k; g.beginPath(); g.moveTo(-2, this.h + 2); for (const [x, y] of pts) g.lineTo(x * k, y * k); g.lineTo(this.w + 2, this.h + 2); g.closePath(); }
  poly(g, pts) { const k = this.k; g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x * k, y * k) : g.moveTo(x * k, y * k))); g.closePath(); }
  paintSky(g) {
    const { w, h, pal, prep, k } = this, gr = g.createLinearGradient(0, 0, 0, prep.hz * k);
    gr.addColorStop(0, css(pal.top)); gr.addColorStop(0.55, css(pal.mid)); gr.addColorStop(1, css(pal.low));
    g.fillStyle = gr; g.fillRect(0, 0, w, h); this.orb(g);
  }
  orb(g, square, rings = true) {
    const { w, h, pal } = this, o = pal.T.orb, cx = o.x * w, cy = o.y * h, r = o.r * w / 320;
    const shape = rr => { g.beginPath(); if (square) g.rect(Math.round(cx - rr), Math.round(cy - rr), Math.round(rr * 2), Math.round(rr * 2)); else g.arc(cx, cy, rr, 0, 7); };
    if (rings) for (const [m, a] of [[2.4, 0.12], [1.65, 0.22]]) { g.fillStyle = css(hex(o.c), a); shape(r * m); g.fill(); }
    g.fillStyle = this.orbColor || o.c; shape(r); g.fill();
    if (o.moon) { g.fillStyle = this.moonShadow || css(pal.top); g.beginPath(); if (square) g.rect(cx - r * 0.1, cy - r * 1.1, r * 1.3, r * 1.4); else g.arc(cx + r * 0.45, cy - r * 0.2, r * 0.85, 0, 7); g.fill(); }
  }
  pill(g, x, y, w, h) { const r = Math.min(h / 2, w / 2); g.beginPath(); g.moveTo(x + r, y); g.lineTo(x + w - r, y); g.arc(x + w - r, y + r, r, -Math.PI / 2, Math.PI / 2); g.lineTo(x + r, y + h); g.arc(x + r, y + r, r, Math.PI / 2, Math.PI * 1.5); g.closePath(); }
  coneTrees(g, L, P, li, small, colors) {
    const r = rng(700 + li), k = this.k, sun = this.pal.sunSide;
    const dark = colors ? colors[0] : mix(P.sh, [6, 12, 10], 0.25), lit = colors ? colors[1] : mix(P.lit, this.pal.light, 0.1);
    for (let x = 4; x < W0; x += small ? 7 : 9 + r() * 6) {
      if (r() < (small ? 0.5 : 0.1)) continue;
      const th = small ? 6 + r() * 5 : 12 + r() * 20, base = ridgeY(L.r, x) + 3 + r() * 4, hw = th * 0.32;
      g.fillStyle = css(dark); g.beginPath(); g.moveTo(x * k, (base - th) * k); g.lineTo((x + hw) * k, base * k); g.lineTo((x - hw) * k, base * k); g.closePath(); g.fill();
      if (!small && lit) { g.fillStyle = css(lit); g.beginPath(); g.moveTo(x * k, (base - th) * k); g.lineTo((x + sun * hw) * k, base * k); g.lineTo(x * k, base * k); g.closePath(); g.fill(); }
    }
  }
  clouds(u, t, band) {
    this.movers.clouds.forEach((c, i) => {
      if (c.band !== band) return;
      const spr = this.cloudSprites[i]; if (!spr) return;
      const span = this.w + spr.width;
      let x = (((c.x * this.k + (motion.clouds ? t * c.v * this.k : 0)) % span) + span) % span - spr.width, y = c.y * this.k;
      if (this.snap) { x = Math.round(x / this.snap) * this.snap; y = Math.round(y / this.snap) * this.snap; }
      u.drawImage(spr, x, y);
    });
  }
  stars(u, t) {
    const { k, dpr, pal } = this;
    for (const s of this.movers.stars) {
      const tw = Math.sin(t * s.sp + s.ph) > 0.4 ? 1 : 0.4, sz = (s.b > 0.85 ? 2 : 1.3) * dpr;
      u.fillStyle = css(this.starColor || [255, 248, 230], pal.T.stars * tw * (0.3 + s.b * 0.7));
      u.fillRect(Math.round(s.x * k), Math.round(s.y * k), sz, sz);
    }
  }
  plume(u, t) { const { k, dpr, pal } = this; for (const q of plumeAt(t, this.prep.summit)) { u.fillStyle = css(this.plumeColor || pal.snowLit, q.a * 0.75); u.fillRect(Math.round(q.x * k), Math.round(q.y * k), 2 * dpr, 2 * dpr); } }
  trail(u, t) {
    const { k, dpr, pal, prep } = this, tr = prep.trail, hk = hikerAt(tr, progressAt(t));
    const path = (from, to) => { u.beginPath(); let pen = false; for (let i = from; i <= to && i < tr.length; i++) { if (!tr[i][2]) { pen = false; continue; } const x = tr[i][0] * k, y = tr[i][1] * k; if (pen) u.lineTo(x, y); else { u.moveTo(x, y); pen = true; } } };
    u.save(); u.lineCap = 'round'; u.lineJoin = 'round';
    u.strokeStyle = this.trailColor || css(mix(pal.light, pal.haze, 0.25), 0.75); u.lineWidth = 1.2 * dpr; u.setLineDash([2 * dpr, 3 * dpr]); path(0, tr.length - 1); u.stroke();
    u.setLineDash([]); u.strokeStyle = this.accentCss || css(ACCENT); u.lineWidth = 1.8 * dpr; path(0, hk[2] - 1); u.stroke(); u.restore();
    const hx = hk[0] * k, hy = hk[1] * k, s = 2.6 * dpr;
    if (pal.night) { u.fillStyle = 'rgba(255,236,170,0.3)'; u.fillRect(hx - 2 * s, hy - 2 * s, 4 * s, 4 * s); }
    u.fillStyle = pal.night ? '#fff0be' : (this.accentCss || css(ACCENT));
    if (this.squareHiker) u.fillRect(Math.round(hx - s), Math.round(hy - s), Math.round(s * 2), Math.round(s * 2)); else { u.beginPath(); u.arc(hx, hy, s, 0, 7); u.fill(); }
  }
  birds(u, t) {
    const { k, dpr } = this;
    u.strokeStyle = this.birdColor || css(this.pal.bird); u.lineWidth = 1.4 * dpr; u.lineCap = 'round'; u.lineJoin = 'miter';
    for (const b of birdsAt(t)) { const a = Math.sin(b.f / 4 * Math.PI * 2) * 4 + 1, bx = b.x * k, by = b.y * k, s = 5 * dpr; u.beginPath(); u.moveTo(bx - s, by - a * dpr * 0.6); u.lineTo(bx, by); u.lineTo(bx + s, by - a * dpr * 0.6); u.stroke(); }
  }
  water(ctx, t) {
    const { w, h, k, pal, prep, dpr } = this, wy = Math.round(prep.water * k), step = this.waterStep || Math.max(2, Math.round(3 * dpr));
    for (let y = wy; y < h; y += step) {
      const sy2 = 2 * wy - y - step; if (sy2 < 0) break;
      const band = Math.floor((y - wy) / step), off = motion.water ? Math.round(Math.sin(band * 1.7 + t * 1.5) * 1.2) * Math.round(2 * dpr) : 0;
      ctx.drawImage(this.upper, 0, sy2, w, step, off, y, w, step);
    }
    ctx.fillStyle = css(pal.water, 0.45); ctx.fillRect(0, wy, w, h - wy);
    ctx.fillStyle = css(mix(pal.low, [255, 255, 255], 0.35), 0.7); ctx.fillRect(0, wy, w, Math.max(1, Math.round(dpr)));
  }
  foreground(ctx, t) {
    const { w, h, dpr, pal, prep } = this, col = this.grassColor || mix(pal.layers[pal.layers.length - 1].sh, [0, 0, 0], 0.35), r = rng(31);
    ctx.strokeStyle = css(col); ctx.lineWidth = 1.3 * dpr; ctx.lineCap = 'butt';
    for (let i = 0; i < 30; i++) {
      const x = prep.water ? (i < 15 ? r() * w * 0.14 : w - r() * w * 0.14) : r() * w, hh = (8 + r() * 24) * dpr, sw = motion.grass ? Math.sin(t * 1.4 + i) * hh * 0.18 : 0;
      ctx.beginPath(); ctx.moveTo(x, h); ctx.lineTo(x + sw * 0.4, h - hh * 0.55); ctx.lineTo(x + sw, h - hh); ctx.stroke();
    }
  }
  overlay() {}
  frame(t) {
    const { ctx, pal, prep } = this, u = this.upper.getContext('2d');
    u.drawImage(this.sky, 0, 0);
    if (motion.stars && pal.T.stars > 0) this.stars(u, t);
    this.clouds(u, t, 'back'); u.drawImage(this.far, 0, 0); this.clouds(u, t, 'mid'); u.drawImage(this.front, 0, 0);
    if (motion.plume && SNOWFRAC[prep.id]) this.plume(u, t);
    this.trail(u, t);
    if (motion.birds) this.birds(u, t);
    ctx.drawImage(this.upper, 0, 0);
    if (prep.water) this.water(ctx, t);
    if (motion.grass || t < 0.1) this.foreground(ctx, t);
    this.overlay(ctx, t);
  }
}

// ---------- 1. low-poly ----------
class LowPoly extends BlockBase {
  paintLayer(g, L, li) {
    const { pal, prep, k } = this, P = pal.layers[li], hero = li === prep.peak, r = rng(500 + li * 7), nzs = noise1(77 + prep.peak);
    const eps = hero ? 5 : 10, maxGap = hero ? 70 : L.kind === 'far' ? 150 : 110, minGap = hero ? 14 : 22;
    const raw = rdp(ridgePts(L.r), eps).map(p => p[0]), xs = [raw[0]];
    for (let i = 1; i < raw.length; i++) {
      const last = xs[xs.length - 1], x = raw[i];
      if (x - last < minGap && i < raw.length - 1) { if (ridgeY(L.r, x) < ridgeY(L.r, last) && xs.length > 1) xs[xs.length - 1] = x; continue; }
      const n = Math.ceil((x - last) / maxGap); for (let j = 1; j <= n; j++) xs.push(last + (x - last) * j / n);
    }
    const rows = hero ? 9 : L.kind === 'far' ? 5 : 7;
    const cols = xs.map((x, ci) => {
      const top = ridgeY(L.r, x), out = [[x, top]], room = Math.min(ci > 0 ? x - xs[ci - 1] : 0, ci < xs.length - 1 ? xs[ci + 1] - x : 0);
      for (let j = 1; j <= rows; j++) { const f = Math.pow(j / rows, 1.3); out.push([x + (r() - 0.5) * room * 0.6, top + (H0 + 30 - top) * f + (j < rows ? (r() - 0.5) * 16 : 0)]); }
      return out;
    });
    const tri = (a, b, c) => {
      const cx = (a[0] + b[0] + c[0]) / 3, cy = (a[1] + b[1] + c[1]) / 3, lit = (faceAt(L.fac, cx, cy) === 0) === (pal.sunSide < 0);
      const top = ridgeY(L.r, cx), depth = Math.max(0, Math.min(1, (cy - top) / (H0 - top + 1))), sl = hero ? snowLower(prep, L, cx, nzs) : -1;
      let col = sl > 0 && cy < sl ? (lit ? pal.snowLit : pal.snowSh) : mix(lit ? P.lit : P.sh, lit ? P.litLow : P.low, depth * 0.9);
      const v = (r() - 0.5) * 0.14; col = v > 0 ? mix(col, pal.light, v) : mix(col, [0, 0, 0], -v);
      g.fillStyle = g.strokeStyle = css(col); g.lineWidth = 0.9;
      g.beginPath(); g.moveTo(a[0] * k, a[1] * k); g.lineTo(b[0] * k, b[1] * k); g.lineTo(c[0] * k, c[1] * k); g.closePath(); g.fill(); g.stroke();
    };
    for (let i = 0; i < cols.length - 1; i++) for (let j = 0; j < rows; j++) {
      const a = cols[i][j], b = cols[i + 1][j], c = cols[i + 1][j + 1], d = cols[i][j + 1];
      if ((i + j) & 1) { tri(a, b, c); tri(a, c, d); } else { tri(a, b, d); tri(b, c, d); }
    }
    if (L.kind === 'near' || (L.kind === 'mid' && prep.biome !== 'glacier')) this.coneTrees(g, L, P, li, L.kind === 'mid');
  }
  cloudSprite(r, w, h, kind) {
    const cv = canvas(Math.ceil(w) + 2, Math.ceil(h) + 2), g = cv.getContext('2d'), pal = this.pal, sd = pal.sunSide, n = kind === 'stratus' ? 5 : 8, pts = [];
    for (let i = 0; i <= n; i++) { const a = Math.PI * (1 - i / n), edge = i === 0 || i === n; pts.push([w / 2 + Math.cos(a) * (w / 2) * (edge ? 1 : 0.9 + r() * 0.1), h - Math.sin(a) * h * (edge ? 0 : 0.7 + r() * 0.3)]); }
    const c = [w / 2 + (r() - 0.5) * w * 0.2, h * 0.78];
    const fill = (a, b, d, tone) => { g.fillStyle = g.strokeStyle = css(pal.cloud[tone]); g.lineWidth = 0.8; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.lineTo(...d); g.closePath(); g.fill(); g.stroke(); };
    for (let i = 0; i < n; i++) { const mx = (pts[i][0] + pts[i + 1][0]) / 2 - c[0]; fill(c, pts[i], pts[i + 1], mx * sd > w * 0.08 ? 0 : mx * sd > -w * 0.12 ? 1 : 2); }
    fill(c, pts[n], pts[0], 2);
    return cv;
  }
}

// ---------- 2. contour terraces ----------
class Terrace extends BlockBase {
  stairs(L, step) {
    const pts = []; let prev = null;
    for (let i = 0; i < L.r.length; i++) { const q = Math.ceil(L.r[i] / step) * step, x = i * 4; if (prev === null) pts.push([x, q]); else if (q !== prev) pts.push([x - 2, prev], [x - 2, q]); prev = q; }
    pts.push([W0, prev]); return pts;
  }
  paintLayer(g, L, li) {
    const { k, pal, prep, w, dpr } = this, P = pal.layers[li], hero = li === prep.peak;
    const step = hero ? 22 : L.kind === 'near' ? 48 : L.kind === 'mid' ? 34 : 44, pts = this.stairs(L, step), quiet = L.kind === 'far' || L.kind === 'near';
    const top = Math.floor(L.top / step) * step, frac = SNOWFRAC[prep.id] || 0, snowLine = hero && frac ? prep.summit[1] + frac * (prep.hz - prep.summit[1]) * 0.7 : -1;
    g.save(); this.silhouette(g, pts); g.clip();
    for (let y = top, n = 0; y < H0 + step; y += step, n++) {
      let c = mix(P.lit, P.litLow, Math.min(1, (y - top) / (H0 - top + 1)) * 0.9);
      if (n % 2 && hero) c = mix(c, [0, 0, 0], 0.04);
      if (snowLine > 0 && y < snowLine) c = n % 2 ? mix(pal.snowLit, pal.snowSh, 0.25) : pal.snowLit;
      g.fillStyle = css(c); g.fillRect(0, y * k, w, step * k + 1);
    }
    g.fillStyle = css(mix(P.sh, [0, 0, 0], 0.05), 0.4);
    for (const poly of shadePolys(L.fac, pal.sunSide)) { this.poly(g, poly); g.fill(); }
    if (hero) { g.fillStyle = css([0, 0, 0], 0.14); for (let y = top; y < H0; y += step) g.fillRect(0, Math.round(y * k), w, Math.max(1, Math.round(dpr))); }
    g.restore();
    if (L.kind === 'far') { if (L.kind === 'near') this.tieredTrees(g, L, P, li, step); return; }
    g.strokeStyle = css(mix(P.lit, pal.light, 0.55), quiet ? 0.5 : 0.85); g.lineWidth = 1.4 * dpr; g.beginPath();
    for (let i = 0; i < pts.length - 1; i++) { const [x0, y0] = pts[i], [x1, y1] = pts[i + 1]; if (y0 === y1) { g.moveTo(x0 * k, y0 * k + 0.7 * dpr); g.lineTo(x1 * k, y1 * k + 0.7 * dpr); } }
    g.stroke();
    if (L.kind === 'near') this.tieredTrees(g, L, P, li, step);
  }
  tieredTrees(g, L, P, li, step) {
    const r = rng(800 + li), k = this.k, dark = mix(P.sh, [6, 12, 10], 0.3), lit = mix(P.lit, this.pal.light, 0.15);
    for (let x = 10; x < W0; x += 16 + r() * 20) {
      if (r() < 0.25) continue;
      const base = Math.ceil(ridgeY(L.r, x) / step) * step + 2, s = 0.8 + r() * 0.6;
      [[16, 7], [11, 7], [6, 6]].forEach(([tw, th], i) => {
        const y = base - (i + 1) * th * s, ww = tw * s;
        g.fillStyle = css(dark); g.fillRect(Math.round((x - ww / 2) * k), Math.round(y * k), Math.round(ww * k), Math.round(th * s * k));
        g.fillStyle = css(lit); g.fillRect(Math.round((x - ww / 2) * k), Math.round(y * k), Math.round(ww * k), Math.max(1, Math.round(1.2 * this.dpr)));
      });
    }
  }
  cloudSprite(r, w, h, kind) {
    const cv = canvas(Math.ceil(w), Math.ceil(h)), g = cv.getContext('2d'), pal = this.pal, tiers = kind === 'stratus' ? 1 : 3, th = h / tiers;
    for (let i = 0; i < tiers; i++) {
      const tw = w * (1 - i * 0.3), x = (w - tw) / 2 + (r() - 0.5) * w * 0.12, y = h - (i + 1) * th;
      g.fillStyle = css(i === 0 && tiers > 1 ? pal.cloud[1] : pal.cloud[0]); this.pill(g, Math.max(0, x), y, Math.min(tw, w - Math.max(0, x)), th + 0.5); g.fill();
    }
    return cv;
  }
  post() { this.waterStep = Math.max(2, Math.round(11 * this.k)); }
}

// ---------- 3. tile mosaic ----------
class Mosaic extends BlockBase {
  constructor(cv, o) { super(cv, o); this.inner = new PixelRenderer(canvas(o.GW, o.GH), { W: o.GW, H: o.GH, dither: false, detail: false, fps: o.fps }); }
  setScene(prep, pal) {
    this.size(); this.prep = prep; this.pal = pal; this.inner.setScene(prep, pal); this.inner.reeds = [];
    const soft = mix(pal.bird, pal.mid, 0.3); this.inner.bird = (g, x, y, f) => { g.fillStyle = css(soft); g.fillRect(x, y - (f % 2 ? 1 : 0), 1, 1); };
    const r = rng(3); this.jit = Float32Array.from({ length: this.GW * this.GH }, () => (r() - 0.5) * 0.11);
    this.grout = css(mix(pal.shade, [24, 20, 18], 0.65));
  }
  frame(t) {
    this.inner.frame(t);
    const { ctx, w, h, GW, GH } = this, src = this.inner.ctx.getImageData(0, 0, GW, GH).data, ts = w / GW, gap = Math.max(1, Math.round(ts * 0.13));
    ctx.fillStyle = this.grout; ctx.fillRect(0, 0, w, h);
    for (let y = 0; y < GH; y++) for (let x = 0; x < GW; x++) {
      const o = (y * GW + x) * 4, j = this.jit[y * GW + x]; let c = [src[o], src[o + 1], src[o + 2]];
      c = j > 0 ? mix(c, [255, 255, 255], j) : mix(c, [0, 0, 0], -j);
      const x0 = Math.round(x * ts), y0 = Math.round(y * ts), x1 = Math.round((x + 1) * ts), y1 = Math.round((y + 1) * ts);
      ctx.fillStyle = css(c); ctx.fillRect(x0 + Math.ceil(gap / 2), y0 + Math.ceil(gap / 2), x1 - x0 - gap, y1 - y0 - gap);
    }
  }
}

// ---------- 4. linocut ----------
const LINO = {
  dawn:  { paper: '#f3e6d2', ink: '#2c2d4c', accent: '#e8896a', sky2: '#f2c9b2' },
  day:   { paper: '#f1ead8', ink: '#1e3a48', accent: '#e0a24a', sky2: '#d3e5ea' },
  dusk:  { paper: '#f2e0cc', ink: '#3a2340', accent: '#e2715a', sky2: '#efb59d' },
  night: { paper: '#ece3cc', ink: '#141a30', accent: '#f1d27a', sky2: '#222b4c' },
};
class Linocut extends BlockBase {
  adapt(prep, pal) { const L = LINO[timeKey]; return Object.assign({}, pal, { lino: { paper: hex(L.paper), ink: hex(L.ink), accent: hex(L.accent), sky2: hex(L.sky2) } }); }
  line(g, x0, y0, x1, y1, seed, amp) {
    const n = Math.max(2, Math.round(Math.hypot(x1 - x0, y1 - y0) / (9 * this.dpr))), nz = noise1(seed);
    g.beginPath(); for (let i = 0; i <= n; i++) { const f = i / n, x = x0 + (x1 - x0) * f, y = y0 + (y1 - y0) * f + (nz(f * 7) - 0.5) * amp; i ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke();
  }
  paintSky(g) {
    const { w, h, dpr, prep, k, pal } = this, { paper, ink, accent, sky2 } = pal.lino, hz = prep.hz * k, night = pal.night;
    g.fillStyle = css(night ? ink : paper); g.fillRect(0, 0, w, h);
    g.fillStyle = css(sky2); g.fillRect(0, hz * 0.62, w, h);
    g.strokeStyle = css(night ? mix(ink, paper, 0.25) : ink); g.lineWidth = 1.1 * dpr;
    for (let y = 3 * dpr, i = 0; y < hz * 0.42; i++) { if (!night || i % 2 === 0) this.line(g, 0, y, w, y, 900 + i, 1.4 * dpr); y += (2.6 + i * 0.75) * dpr; }
    const o = pal.T.orb, cx = o.x * w, cy = o.y * h, r = o.r * w / 320;
    g.fillStyle = css(o.moon ? paper : accent); g.beginPath(); g.arc(cx, cy, r, 0, 7); g.fill();
    if (o.moon) { g.fillStyle = css(night ? ink : paper); g.beginPath(); g.arc(cx + r * 0.45, cy - r * 0.2, r * 0.85, 0, 7); g.fill(); }
    g.strokeStyle = css(o.moon ? paper : ink, 0.7); g.lineWidth = 1 * dpr;
    for (const m of [1.5, 2.0]) { g.beginPath(); g.arc(cx, cy, r * m, 0, 7); g.stroke(); }
    this.starColor = paper; this.plumeColor = paper; this.birdColor = css(night ? paper : ink);
    this.trailColor = css(night ? paper : ink, 0.6); this.accentCss = css(accent); this.grassColor = night ? mix(ink, [0, 0, 0], 0.3) : ink;
  }
  paintLayer(g, L, li) {
    const { k, w, h, dpr, pal, prep } = this, { paper, ink } = pal.lino, night = pal.night, hero = li === prep.peak, pts = ridgePts(L.r);
    const solid = night ? mix(ink, [0, 0, 0], 0.2) : ink, carve = night ? mix(paper, ink, 0.45) : paper;
    g.save(); this.silhouette(g, pts); g.clip();
    if (L.kind === 'far' || L.kind === 'mid') {
      g.fillStyle = css(night ? mix(ink, paper, L.kind === 'far' ? 0.1 : 0.05) : mix(paper, ink, L.kind === 'far' ? 0.07 : 0.15)); g.fillRect(0, 0, w, h);
      g.strokeStyle = css(night ? mix(ink, paper, 0.3) : ink, 0.85); g.lineWidth = (L.kind === 'far' ? 0.9 : 1.2) * dpr;
      const sp = (L.kind === 'far' ? 7 : 4.4) * dpr * (night ? 1.5 : 1);
      for (let y = L.top * k + 2 * dpr, i = 0; y < h; y += sp, i++) this.line(g, 0, y, w, y, 300 + i + li * 50, 1.3 * dpr);
    } else {
      g.fillStyle = css(solid); g.fillRect(0, 0, w, h);
      if (hero) {
        g.save(); g.beginPath();
        for (const poly of shadePolys(L.fac, -pal.sunSide)) poly.forEach(([x, y], i) => (i ? g.lineTo(x * k, y * k) : g.moveTo(x * k, y * k)));
        g.clip();
        const r = rng(61), sl = -pal.sunSide * 0.55; g.strokeStyle = css(carve); g.lineWidth = 1.3 * dpr; g.lineCap = 'round';
        for (let x0 = -h; x0 < w + h; x0 += 5 * dpr) {
          let y = L.top * k + r() * 10 * dpr;
          while (y < h) { const len = (10 + r() * 34) * dpr; g.beginPath(); g.moveTo(x0 + y * sl, y); g.lineTo(x0 + (y + len) * sl, y + len); g.stroke(); y += len + (4 + r() * 16) * dpr; }
        }
        g.restore();
        if (SNOWFRAC[prep.id]) {
          const runs = snowRuns(prep, L, noise1(77 + prep.peak));
          for (const run of runs) {
            this.poly(g, run); g.fillStyle = css(night ? mix(paper, ink, 0.2) : paper); g.fill();
            g.save(); this.poly(g, run); g.clip(); g.strokeStyle = css(ink, 0.75); g.lineWidth = 1 * dpr;
            const lower = run.slice(run.length / 2);
            for (const off of [10, 22, 36]) { g.beginPath(); lower.forEach(([x, y], i) => (i ? g.lineTo(x * k, (y - off) * k) : g.moveTo(x * k, (y - off) * k))); g.stroke(); }
            g.restore();
          }
        }
      }
    }
    g.restore();
    g.strokeStyle = css(night ? mix(paper, ink, 0.5) : ink); g.lineWidth = (L.kind === 'far' ? 0.9 : 1.3) * dpr; g.lineJoin = 'round';
    g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x * k, y * k) : g.moveTo(x * k, y * k))); g.stroke();
    if (L.kind === 'near') {
      const r = rng(88);
      for (let x = 6; x < W0; x += 14 + r() * 16) {
        if (r() < 0.2) continue;
        const base = ridgeY(L.r, x) + 4, th = 16 + r() * 22, hw = th * 0.3;
        g.fillStyle = css(solid); g.beginPath(); g.moveTo(x * k, (base - th) * k); g.lineTo((x + hw) * k, base * k); g.lineTo((x - hw) * k, base * k); g.closePath(); g.fill();
        g.strokeStyle = css(carve); g.lineWidth = 0.9 * dpr; g.beginPath(); g.moveTo(x * k, (base - th * 0.8) * k); g.lineTo(x * k, base * k);
        for (let j = 1; j < 4; j++) { const yy = base - th * (0.75 - j * 0.17), ww = hw * (0.25 + j * 0.18); g.moveTo(x * k, (yy - 2) * k); g.lineTo((x + ww) * k, (yy + 3) * k); g.moveTo(x * k, (yy - 2) * k); g.lineTo((x - ww) * k, (yy + 3) * k); }
        g.stroke();
      }
    }
  }
  water(ctx, t) {
    const { w, h, k, dpr, pal, prep } = this, { paper, ink, accent } = pal.lino, wy = Math.round(prep.water * k), night = pal.night;
    ctx.fillStyle = css(night ? mix(ink, [0, 0, 0], 0.25) : ink); ctx.fillRect(0, wy, w, h - wy);
    ctx.strokeStyle = css(night ? mix(paper, ink, 0.5) : paper); ctx.lineWidth = 1.1 * dpr;
    for (let y = wy + 5 * dpr, i = 0; y < h; y += (5 + i * 0.6) * dpr, i++) {
      const ph = motion.water ? t * 0.7 : 0, r = rng(i + 3);
      for (let x = r() * 30 * dpr; x < w; x += (30 + r() * 60) * dpr) { const len = (12 + r() * 40) * dpr; ctx.beginPath(); ctx.moveTo(x + Math.sin(i + ph) * 6 * dpr, y); ctx.lineTo(x + len + Math.sin(i + ph) * 6 * dpr, y); ctx.stroke(); }
    }
    const ox = pal.T.orb.x * w; ctx.strokeStyle = css(accent); ctx.lineWidth = 1.6 * dpr;
    for (let i = 0; i < 6; i++) { const y = wy + (6 + i * 7) * dpr, half = (16 - i * 2) * dpr; ctx.beginPath(); ctx.moveTo(ox - half, y); ctx.lineTo(ox + half, y); ctx.stroke(); }
  }
  cloudSprite(r, w, h, kind) {
    const cv = canvas(Math.ceil(w) + 6, Math.ceil(h) + 6), g = cv.getContext('2d'), { paper, ink } = this.pal.lino, lw = 1.2 * this.dpr, night = this.pal.night;
    g.translate(3, 3);
    const circles = [], n = kind === 'stratus' ? 0 : 5 + Math.floor(r() * 3);
    for (let i = 0; i < n; i++) { const u = (i + 0.5) / n, cr = h * (0.22 + 0.32 * Math.sin(Math.PI * u)); circles.push([u * w, h - cr * 0.6, cr]); }
    const shape = grow => { g.beginPath(); if (!n) { g.moveTo(0 - grow, h + grow); g.bezierCurveTo(w * 0.2, -grow, w * 0.8, -grow, w + grow, h + grow); g.closePath(); return; } for (const [cx, cy, cr] of circles) { g.moveTo(cx + cr + grow, cy); g.arc(cx, cy, cr + grow, 0, 7); } g.rect(circles[0][0], h - 1, circles[n - 1][0] - circles[0][0], 1 + grow); };
    g.fillStyle = css(night ? mix(paper, ink, 0.4) : ink); shape(lw); g.fill();
    g.fillStyle = css(night ? mix(paper, ink, 0.75) : paper); shape(0); g.fill();
    g.strokeStyle = css(night ? mix(paper, ink, 0.4) : ink); g.lineWidth = lw * 0.8;
    for (let i = 0; i < 2; i++) { const y = h * (0.62 + i * 0.16), x0 = w * (0.25 + r() * 0.1), x1 = w * (0.62 + r() * 0.12); g.beginPath(); g.moveTo(x0, y); g.lineTo(x1, y); g.stroke(); }
    return cv;
  }
  post() {
    const { w, h } = this, c = canvas(w, h), g = c.getContext('2d'), r = rng(9), { paper, ink } = this.pal.lino;
    for (let i = 0; i < w * h / 900; i++) { g.fillStyle = css(i & 1 ? paper : ink, i & 1 ? 0.35 : 0.18); const s = 1 + Math.floor(r() * 2); g.fillRect(Math.floor(r() * w), Math.floor(r() * h), s, s); }
    this.grain = c;
  }
  overlay(ctx) { if (this.grain) ctx.drawImage(this.grain, 0, 0); }
}

// ---------- 5. colour block (mid-century poster) ----------
const POSTER = {
  dawn:  { sky: '#f6cdb0', sky2: '#f2b596', sun: '#fff3dc', far: '#cfa1aa', mid: '#a6849c', hero: '#6f5c80', heroShade: '#564872', snow: '#fbeae1', snowShade: '#d5c0da', near: '#3e4a5e', water: '#8a8fb0', cloud: '#fde6d8', bird: '#3e3550', label: '#fff3dc' },
  day:   { sky: '#b4dbe6', sky2: '#d4ebee', sun: '#fff7da', far: '#a4c6cc', mid: '#77a0aa', hero: '#53727f', heroShade: '#405d6a', snow: '#ffffff', snowShade: '#d4e4ea', near: '#2f5b4d', water: '#5f99aa', cloud: '#ffffff', bird: '#2a3b44', label: '#ffffff' },
  dusk:  { sky: '#f5a96e', sky2: '#ea8670', sun: '#ffe3ab', far: '#d48672', mid: '#a6677b', hero: '#714d70', heroShade: '#593d5f', snow: '#ffdac4', snowShade: '#d2a4b6', near: '#3b304b', water: '#9c6b7a', cloud: '#ffcfaa', bird: '#3b2a42', label: '#ffe3ab' },
  night: { sky: '#1e2849', sky2: '#283661', sun: '#f3ecd2', far: '#303f68', mid: '#27345c', hero: '#202b4e', heroShade: '#19223f', snow: '#cad3ea', snowShade: '#8e9ac0', near: '#121a33', water: '#233159', cloud: '#3c4b79', bird: '#0c1226', label: '#cad3ea' },
};
class ColorBlock extends BlockBase {
  adapt(prep, pal) { const P = POSTER[timeKey], c = {}; for (const kk in P) c[kk] = hex(P[kk]); return Object.assign({}, pal, { poster: c }); }
  paintSky(g) {
    const { w, h, prep, k, pal } = this, P = pal.poster, hz = prep.hz * k, o = pal.T.orb, cx = o.x * w, cy = o.y * h, r = o.r * w / 320 * 1.6;
    g.fillStyle = css(P.sky); g.fillRect(0, 0, w, h);
    g.fillStyle = css(P.sky2); g.fillRect(0, Math.round(hz * 0.6), w, h);
    g.fillStyle = css(P.sun); g.beginPath(); g.arc(cx, cy, r, 0, 7); g.fill();
    if (o.moon) { g.fillStyle = css(P.sky); g.beginPath(); g.arc(cx + r * 0.42, cy - r * 0.18, r * 0.86, 0, 7); g.fill(); }
    this.birdColor = css(P.bird); this.trailColor = css(P.label, 0.7); this.starColor = P.label; this.plumeColor = P.snow; this.grassColor = mix(P.near, [0, 0, 0], 0.3);
  }
  paintLayer(g, L, li) {
    const { pal, prep, k } = this, P = pal.poster, hero = li === prep.peak;
    const pts = rdp(ridgePts(L.r), hero ? 6 : L.kind === 'near' ? 14 : 16);
    g.fillStyle = css(L.kind === 'far' ? P.far : L.kind === 'mid' ? P.mid : hero ? P.hero : P.near); this.silhouette(g, pts); g.fill();
    if (hero) {
      g.save(); this.silhouette(g, pts); g.clip();
      g.fillStyle = css(P.heroShade); for (const poly of shadePolys(L.fac, pal.sunSide)) { this.poly(g, rdp(poly, 7)); g.fill(); }
      if (SNOWFRAC[prep.id]) for (const run of snowRuns(prep, L, noise1(77 + prep.peak))) {
        const sp = rdp(run, 5); this.poly(g, sp); g.fillStyle = css(P.snow); g.fill();
        g.save(); this.poly(g, sp); g.clip(); g.fillStyle = css(P.snowShade); for (const poly of shadePolys(L.fac, pal.sunSide)) { this.poly(g, rdp(poly, 7)); g.fill(); } g.restore();
      }
      g.restore();
      this.heroPts = pts;
    }
    if (L.kind === 'near') this.coneTrees(g, L, null, li, false, [mix(P.near, [0, 0, 0], 0.25), null]);
  }
  cloudSprite(r, w, h, kind) {
    const cv = canvas(Math.ceil(w), Math.ceil(h)), g = cv.getContext('2d'), P = this.pal.poster;
    g.fillStyle = css(P.cloud);
    if (kind === 'stratus') { this.pill(g, 0, h * 0.3, w, h * 0.7); g.fill(); return cv; }
    const n = 3 + Math.floor(r() * 2); g.beginPath();
    for (let i = 0; i < n; i++) { const u = (i + 0.5) / n, cr = h * (0.3 + 0.32 * Math.sin(Math.PI * u)); g.moveTo(u * w + cr, h - cr); g.arc(u * w, h - cr, cr, 0, 7); }
    g.rect(w * 0.5 / n, h * 0.6, w * (1 - 1 / n), h * 0.4); g.fill();
    return cv;
  }
  water(ctx, t) {
    const { w, h, k, dpr, pal, prep } = this, P = pal.poster, wy = Math.round(prep.water * k);
    ctx.fillStyle = css(P.water); ctx.fillRect(0, wy, w, h - wy);
    if (this.heroPts) {
      ctx.save(); ctx.beginPath(); ctx.rect(0, wy, w, h - wy); ctx.clip();
      ctx.fillStyle = css(mix(P.water, P.hero, 0.4)); ctx.beginPath(); ctx.moveTo(0, wy);
      for (const [x, y] of this.heroPts) ctx.lineTo(x * k, 2 * wy - y * k); ctx.lineTo(w, wy); ctx.closePath(); ctx.fill();
      ctx.fillStyle = css(P.water);
      for (let i = 0; i < 9; i++) { const y = wy + (8 + i * i * 2.2) * dpr + (motion.water ? Math.sin(t + i) * 1.5 * dpr : 0); ctx.fillRect(0, y, w, (1.2 + i * 0.25) * dpr); }
      ctx.restore();
    }
    ctx.fillStyle = css(mix(P.sky2, [255, 255, 255], 0.3));
    for (let i = 0; i < 4; i++) { const y = wy + (14 + i * 15) * dpr, len = (40 + i * 22) * dpr, x = pal.T.orb.x * w - len / 2 + (motion.water ? Math.sin(t * 0.8 + i * 2) * 10 * dpr : 0); ctx.fillRect(x, y, len, 2 * dpr); }
  }
  overlay(ctx) {
    const { w, h, dpr, pal, prep } = this, P = pal.poster, d = DATA[prep.id];
    ctx.fillStyle = css(P.label); ctx.textBaseline = 'alphabetic';
    ctx.font = `600 ${Math.round(15 * dpr * Math.max(0.8, w / 900 / dpr))}px "Avenir Next Condensed", "Futura", sans-serif`;
    if (ctx.letterSpacing !== undefined) ctx.letterSpacing = `${2.5 * dpr}px`;
    ctx.fillText(d.name.toUpperCase(), 16 * dpr, h - 16 * dpr);
    if (ctx.letterSpacing !== undefined) ctx.letterSpacing = '0px';
  }
}

// ---------- 6. voxel blocks ----------
class Voxel extends BlockBase {
  paintSky(g) {
    const { w, h, pal, prep, k } = this, hz = prep.hz * k, n = 6;
    for (let i = 0; i < n; i++) { const f = i / (n - 1); g.fillStyle = css(f < 0.55 ? mix(pal.top, pal.mid, f / 0.55) : mix(pal.mid, pal.low, (f - 0.55) / 0.45)); g.fillRect(0, Math.floor(i * hz / n), w, Math.ceil(hz / n) + 1); }
    g.fillStyle = css(pal.low); g.fillRect(0, hz, w, h - hz); this.orb(g, true);
    this.snap = this.cell * k * 0.5; this.squareHiker = true; this.waterStep = Math.max(2, Math.round(this.cell * k / 2));
  }
  paintLayer(g, L, li) {
    const { k, dpr, pal, prep } = this, P = pal.layers[li], hero = li === prep.peak, r = rng(60 + li), nzs = noise1(77 + prep.peak), c = this.cell;
    const B = BIOMES[prep.biome] || BIOMES.alpine;
    let grass = mix(hex(B.meadow), pal.light, 0.15); if (pal.night) grass = mix(grass, pal.shade, 0.6); grass = mix(grass, pal.haze, L.haze);
    const line = Math.max(1, Math.round(dpr));
    const tops = [];
    for (let j = 0; j * c < W0; j++) {
      const x0 = j * c, xm = x0 + c / 2, top = Math.round(ridgeY(L.r, xm) / c) * c; tops.push(top);
      const sl = hero ? snowLower(prep, L, xm, nzs) : -1;
      for (let y = top, n = 0; y < H0; y += c, n++) {
        const lit = (faceAt(L.fac, xm, y + c / 2) === 0) === (pal.sunSide < 0), f = Math.min(1, (y - top) / (H0 - top + 1));
        let col;
        if (sl > 0 && y + c / 2 < sl) col = lit ? pal.snowLit : pal.snowSh;
        else if (n === 0 && (L.kind === 'near' || L.kind === 'mid')) col = grass;
        else col = mix(lit ? P.lit : P.sh, lit ? P.litLow : P.low, f * 0.9);
        const jv = (r() - 0.5) * 0.09; col = jv > 0 ? mix(col, [255, 255, 255], jv) : mix(col, [0, 0, 0], -jv);
        const X = Math.round(x0 * k), Y = Math.round(y * k), S = Math.round((x0 + c) * k) - X, SY = Math.round((y + c) * k) - Y;
        g.fillStyle = css(col); g.fillRect(X, Y, S, SY);
        if (L.kind !== 'far') {
          g.fillStyle = css([255, 255, 255], n === 0 ? 0.24 : 0.07); g.fillRect(X, Y, S, line);
          g.fillStyle = css([0, 0, 0], 0.13); g.fillRect(X, Y + SY - line, S, line); g.fillRect(X + S - line, Y, line, SY);
        }
      }
    }
    if (L.kind === 'near') {
      let leaf = mix(hex(B.forest), pal.light, 0.12); if (pal.night) leaf = mix(leaf, pal.shade, 0.55); leaf = mix(leaf, pal.haze, L.haze);
      const hc = c / 2, leafD = mix(leaf, [0, 0, 0], 0.22), trunk = mix(hex(B.rock), [70, 45, 28], pal.night ? 0.2 : 0.5);
      for (let j = 1; j < tops.length - 1; j += 2 + Math.floor(r() * 3)) {
        const xm = j * c + c / 2, top = tops[j], box = (cx, cy, w, h, col) => { g.fillStyle = css(col); g.fillRect(Math.round(cx * k), Math.round(cy * k), Math.round(w * k), Math.round(h * k)); };
        box(xm - hc / 2, top - hc, hc, hc, trunk);
        for (let a = -1; a <= 1; a++) for (let b = 2; b <= 3; b++) box(xm - hc / 2 + a * hc, top - hc * b, hc, hc, (a === (this.pal.sunSide < 0 ? 1 : -1) || b === 2) ? leafD : leaf);
        box(xm - hc / 2, top - hc * 4, hc, hc, leaf);
      }
    }
  }
  cloudSprite(r, w, h, kind) {
    const cs = this.cell * this.k * 0.5, cols = Math.max(3, Math.round(w / cs)), rows = kind === 'stratus' ? 1 : 3;
    const cv = canvas(Math.ceil(cols * cs), Math.ceil(rows * cs)), g = cv.getContext('2d'), pal = this.pal;
    for (let rr = 0; rr < rows; rr++) {
      const span = Math.round(cols * (1 - (rows - 1 - rr) * 0.28 - r() * 0.08)), start = Math.floor((cols - span) / 2 + (r() - 0.5) * 2);
      for (let cc = Math.max(0, start); cc < Math.min(cols, start + span); cc++) { g.fillStyle = css(rr === rows - 1 && rows > 1 ? pal.cloud[1] : pal.cloud[0]); g.fillRect(Math.round(cc * cs), Math.round((rows - 1 - rr) * cs), Math.ceil(cs), Math.ceil(cs)); }
    }
    return cv;
  }
  stars(u, t) { const { k, pal } = this, s = Math.round(this.cell * k * 0.18) || 1; for (const st of this.movers.stars) { if (st.b < 0.35) continue; u.fillStyle = css([255, 248, 230], pal.T.stars * (Math.sin(t * st.sp + st.ph) > 0.3 ? 1 : 0.4)); u.fillRect(Math.round(st.x * k / s) * s, Math.round(st.y * k / s) * s, s, s); } }
  birds(u, t) {
    const { k } = this, s = Math.max(1, Math.round(this.cell * k * 0.16)); u.fillStyle = css(this.pal.bird);
    for (const b of birdsAt(t)) { const bx = Math.round(b.x * k / s) * s, by = Math.round(b.y * k / s) * s, up = Math.floor(b.f) % 2 === 0; u.fillRect(bx, by, s, s); u.fillRect(bx - s, by - (up ? s : 0), s, s); u.fillRect(bx + s, by - (up ? s : 0), s, s); u.fillRect(bx - 2 * s, by - (up ? 2 * s : 0), s, s); u.fillRect(bx + 2 * s, by - (up ? 2 * s : 0), s, s); }
  }
  water(ctx, t) {
    super.water(ctx, t);
    const { w, h, k, prep } = this, wy = Math.round(prep.water * k), cs = this.cell * k * 0.5;
    ctx.fillStyle = 'rgba(0,0,0,0.08)';
    for (let y = wy; y < h; y += cs) ctx.fillRect(0, Math.round(y), w, 1);
    for (let x = 0; x < w; x += cs) ctx.fillRect(Math.round(x), wy, 1, h - wy);
  }
  foreground() {}
}

// ================= board =================
const CONCEPTS = [
  { id: 'lowpoly', name: 'Low-poly', nod: 'Closest to low-poly indie games', make: cv => new LowPoly(cv, { style: 'lowpoly', fps: 24 }),
    text: 'Each ridge is rebuilt from flat-shaded triangles that keep the real summit shape. Light faces and shadow faces come from the same arêtes, clouds are folded paper polygons, and nothing is blurred.' },
  { id: 'terrace', name: 'Contour terraces', nod: 'Closest to laser-cut wooden topo maps', make: cv => new Terrace(cv, { style: 'terrace', fps: 20 }),
    text: 'The mountains are sliced into stacked contour plates, like a wooden relief model on a desk. Every step has a lit lip, the sky stays smooth so the plates stand out, and the trees are little stacked blocks.' },
  { id: 'mosaic', name: 'Tile mosaic', nod: 'Closest to tile mosaics and LEGO art', make: cv => new Mosaic(cv, { style: 'mosaic', GW: 64, GH: 36, fps: 6 }),
    text: 'The scene is laid out in square tiles with grout lines between them, each tile a slightly different shade. Clouds and birds move one tile at a time, which feels slow and calm.' },
  { id: 'linocut', name: 'Linocut', nod: 'Closest to hand-carved block prints', make: cv => new Linocut(cv, { style: 'linocut', fps: 20 }),
    text: 'Two or three inks on cream paper. The far ranges are drawn with ruled lines, the main peak is solid ink with carved hatching on its sunny side, and the lake is carved ripples. It feels handmade.' },
  { id: 'poster', name: 'Colour block', nod: 'Closest to mid-century travel posters', make: cv => new ColorBlock(cv, { style: 'poster', fps: 20 }),
    text: 'A handful of flat colours and simplified silhouettes, with one shadow face and a flat snow cap on the main peak. The lake holds a simple mirrored shape, and the peak name sits in the corner like a travel poster.' },
  { id: 'voxel', name: 'Voxel blocks', nod: 'Closest to Minecraft-style block art', make: cv => new Voxel(cv, { style: 'voxel', cell: 22, fps: 10 }),
    text: 'The real ridgelines snapped to a grid of bevelled blocks, with grass-topped foothills, blocky trees, square clouds and a square sun. It is the most playful option and still reads as the real mountain.' },
];
