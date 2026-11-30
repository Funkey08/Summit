// Custom mountains: a seeded procedural generator that emits the same schema
// as the real peaks (docs/mountain-schema.md), so the renderer treats them alike.
import { rng, valueNoise, fbm, ridged } from './noise.js';
import { dayOfYear, solarPosition, sunriseHour, sunsetHour } from './sky.js';
import { mountainName } from './names.js';

const W = 1600;
const N = 401;
const STEP = 4;
const LAT = 42;
const DATE = '07-20';

export const SHAPES = [
  { id: 'cone', label: 'Volcano' },
  { id: 'horn', label: 'Horn' },
  { id: 'ridge', label: 'Massif' },
  { id: 'mesa', label: 'Table' },
];

export const LANDSCAPES = [
  { id: 'conifer', label: 'Forest' },
  { id: 'alpine', label: 'Alpine' },
  { id: 'glacier', label: 'Glacier' },
  { id: 'granite', label: 'Granite' },
  { id: 'savanna', label: 'Savanna' },
  { id: 'desert', label: 'Desert' },
  { id: 'rainforest', label: 'Rainforest' },
  { id: 'volcanic', label: 'Volcanic' },
  { id: 'temperate', label: 'Woodland' },
  { id: 'highland', label: 'Moorland' },
  { id: 'polar', label: 'Polar' },
];

export const SUMMIT_TIMES = [
  { id: 'sunrise', label: 'Sunrise' },
  { id: 'midday', label: 'Midday' },
  { id: 'sunset', label: 'Sunset' },
  { id: 'starlight', label: 'Starlight' },
];

const SNOWLINE = {
  glacier: 2300, alpine: 2900, conifer: 3200, granite: 3700, fynbos: 5200, savanna: 5300, desert: 5600,
  rainforest: 4800, volcanic: 4700, temperate: 2700, highland: 1300, polar: 0,
};

export function defaultParams(seed) {
  return {
    name: 'Morning Ridge',
    minutes: 30,
    height: 3400,
    shape: 'horn',
    biome: 'alpine',
    water: true,
    summitAt: 'sunrise',
    seed: seed == null ? 7 : seed,
  };
}

// Plausible summit heights for each landscape, for "Surprise me".
const HEIGHTS = {
  glacier: [3200, 8800], alpine: [2600, 4800], conifer: [1600, 4400], granite: [1200, 3200], savanna: [1500, 5900],
  fynbos: [600, 1700], desert: [1200, 4200], rainforest: [900, 4100], volcanic: [1500, 6000], polar: [1200, 4900],
  temperate: [700, 2400], highland: [600, 1400],
};

/**
 * A completely new sketch: shape, landscape, height, time of day, lake,
 * village, ridges and name all drawn from `seed`. Only `keep.minutes` (the
 * session length the climber asked for) carries over.
 */
export function randomParams(seed, keep = {}) {
  const r = rng('surprise:' + seed);
  const choose = (list) => list[Math.floor(r() * list.length) % list.length];
  const shape = choose(SHAPES).id;
  const biome = choose(LANDSCAPES).id;
  const [lo, hi] = HEIGHTS[biome] || [1500, 4500];
  const ridgeSeed = Math.floor(r() * 1e6);
  return {
    name: mountainName(ridgeSeed, { shape, biome }),
    minutes: keep.minutes || 45,
    height: Math.round((lo + r() * (hi - lo)) / 10) * 10,
    shape,
    biome,
    water: r() < 0.45,
    village: r() < 0.4,
    summitAt: choose(SUMMIT_TIMES).id,
    seed: ridgeSeed,
  };
}

const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const round1 = (v) => Math.round(v * 10) / 10;

function heightProfile(shape, u, side, x, noise, bumps) {
  if (u >= 1) return 0;
  switch (shape) {
    case 'cone': {
      let h = Math.pow(1 - u, 1.9);
      if (u < 0.03) h *= 0.992; // a hint of a crater rim
      return h + 0.012 * fbm(noise, x / 50, 4) * (1 - u);
    }
    case 'horn': {
      let h = Math.pow(1 - u, side < 0 ? 1.12 : 1.5);
      if (side > 0) h += 0.16 * Math.exp(-Math.pow((u - 0.38) / 0.11, 2)) * (1 - u);
      return h + 0.05 * (ridged(noise, x / 70, 4) - 0.5) * (1 - u);
    }
    case 'ridge': {
      let h = Math.pow(1 - u, 1.3);
      for (const b of bumps) h = Math.max(h, b.h * Math.exp(-Math.pow((x - b.x) / b.w, 2)));
      return h + 0.06 * (ridged(noise, x / 60, 5) - 0.5);
    }
    case 'mesa': {
      let h;
      if (u < 0.3) h = 1;
      else if (u < 0.38) h = 1 - ((u - 0.3) / 0.08) * 0.38;
      else h = 0.62 * Math.pow((1 - u) / 0.62, 1.25);
      return h + 0.012 * fbm(noise, x / 40, 4);
    }
    default:
      return Math.pow(1 - u, 1.5);
  }
}

/** Generate a schema-compliant mountain from builder params. */
export function generateMountain(input) {
  const p = Object.assign(defaultParams(), input || {});
  const minutes = clamp(Math.round(Number(p.minutes) || 30), 1, 600);
  const height = clamp(Math.round(Number(p.height) || 3000), 300, 8849);
  const seed = Number(p.seed) || 1;
  const r = rng('custom:' + seed + ':' + p.shape + ':' + p.biome);
  const nPeak = valueNoise(seed * 13 + 1);
  const nFar = valueNoise(seed * 13 + 2);
  const nMid = valueNoise(seed * 13 + 3);
  const nNear = valueNoise(seed * 13 + 4);
  const nSnow = valueNoise(seed * 13 + 5);

  const horizonY = 640;
  const water = !!p.water;
  const wy = water ? 664 : null;
  const hFrac = clamp((height - 300) / (8849 - 300), 0, 1);
  const sxTarget = 650 + r() * 300;
  const syTarget = 335 - hFrac * 100;
  const baseY = water ? wy - 8 : horizonY + 36;
  const wl = 470 + r() * 260;
  const wr = 470 + r() * 260;
  const startElevation = Math.round(clamp(height * 0.36, 200, 5200) / 10) * 10;

  const bumps = [];
  if (p.shape === 'ridge') {
    for (let k = 0; k < 4; k++) {
      const side = k % 2 ? 1 : -1;
      bumps.push({ x: sxTarget + side * (120 + r() * 300), h: 0.55 + r() * 0.3, w: 70 + r() * 110 });
    }
  }

  // peak layer
  const peak = new Array(N);
  for (let i = 0; i < N; i++) {
    const x = i * STEP;
    const dx = x - sxTarget;
    const u = dx < 0 ? -dx / wl : dx / wr;
    const h = heightProfile(p.shape, u, Math.sign(dx), x, nPeak, bumps);
    const foot = 10 * fbm(nPeak, x / 120 + 40, 3);
    peak[i] = baseY - Math.max(0, h) * (baseY - syTarget) + (u >= 1 ? foot : 0);
  }
  let si = 0;
  for (let i = 1; i < N; i++) if (peak[i] < peak[si]) si = i;
  const summit = { x: si * STEP, y: round1(peak[si]) };

  // far and mid ranges, then the nearest foreground
  const far = new Array(N);
  const mid = new Array(N);
  const near = new Array(N);
  for (let i = 0; i < N; i++) {
    const x = i * STEP;
    far[i] = horizonY - 70 - 120 * ridged(nFar, x / 300, 5) * (0.55 + 0.45 * hFrac);
    mid[i] = horizonY - 18 - 70 * ridged(nMid, x / 190, 5);
    if (water) {
      near[i] = wy - 6 - 22 * Math.abs(fbm(nNear, x / 140, 4));
    } else {
      const edge = Math.pow(Math.abs(x - W / 2) / (W / 2), 2);
      near[i] = 842 - 120 * edge + 34 * fbm(nNear, x / 160, 4);
    }
  }
  const layers = [
    { km: [40, 90], ridge: far.map(round1) },
    { km: [15, 40], ridge: mid.map(round1) },
    { km: [5, 15], ridge: peak.map(round1) },
    { km: [0.3, 5], ridge: near.map(round1) },
  ];

  // snow, by elevation, thinned on steep faces
  const snowline = Math.max(SNOWLINE[p.biome] || 3000, startElevation + 0.32 * (height - startElevation));
  let snow = null;
  if (height > snowline + 150 && p.shape !== 'mesa') {
    const depth = new Array(N).fill(0);
    for (let i = 1; i < N - 1; i++) {
      const frac = (baseY - peak[i]) / (baseY - summit.y);
      const elev = startElevation + frac * (height - startElevation);
      if (elev <= snowline) continue;
      const slope = Math.abs(peak[Math.min(N - 1, i + 3)] - peak[Math.max(0, i - 3)]) / (6 * STEP);
      let d = (elev - snowline) / (height - snowline);
      d *= 0.8 + 0.3 * fbm(nSnow, i / 22, 3);
      d *= 1 / (1 + Math.pow(slope / 1.3, 2)); // steep faces hold less snow
      depth[i] = d;
    }
    // smooth the snowline so it reads as drifts, not a comb
    const lower = new Array(N).fill(null);
    let any = false;
    for (let i = 0; i < N; i++) {
      let s = 0;
      let wsum = 0;
      for (let k = -6; k <= 6; k++) {
        const j = i + k;
        if (j < 0 || j >= N) continue;
        const w = 1 - Math.abs(k) / 7;
        s += depth[j] * w;
        wsum += w;
      }
      const d = depth[i] > 0 ? s / wsum : 0;
      const v = peak[i] + d * (baseY - summit.y) * 0.5;
      if (d > 0.01 && v > peak[i] + 1.5) { lower[i] = round1(v); any = true; }
    }
    if (any) snow = { lower };
  }

  // trail: switchbacks up the face, kept inside the silhouette
  const ridgeAt = (x) => {
    const f = clamp(x / STEP, 0, N - 1);
    const i = Math.floor(f);
    const j = Math.min(N - 1, i + 1);
    return peak[i] + (peak[j] - peak[i]) * (f - i);
  };
  const side = r() < 0.5 ? -1 : 1;
  const thX = summit.x + side * (150 + r() * 110);
  const thY = Math.max(baseY - 6, ridgeAt(thX) + 16);
  const legs = 10 + Math.floor(r() * 5);
  const corners = [[thX, thY]];
  const drift = (r() - 0.5) * 60;
  for (let k = 1; k < legs; k++) {
    const u = k / legs;
    const y = thY + (summit.y - thY) * (1 - Math.pow(1 - u, 1.2));
    const amp = (34 + 0.28 * Math.abs(thX - summit.x)) * Math.pow(1 - u, 0.9) * (0.75 + 0.5 * r());
    const centre = summit.x + (thX - summit.x) * Math.pow(1 - u, 1.6) + drift * Math.sin(u * Math.PI);
    const x = centre + (k % 2 ? -1 : 1) * amp;
    corners.push([x, y]);
  }
  corners.push([summit.x, summit.y]);
  const raw = [];
  for (let k = 0; k < corners.length - 1; k++) {
    const [x0, y0] = corners[k];
    const [x1, y1] = corners[k + 1];
    const steps = 14;
    for (let s = 0; s < steps; s++) {
      const f = s / steps;
      const x = x0 + (x1 - x0) * f + (s ? 2.5 * fbm(nPeak, (k * steps + s) / 3, 2) : 0);
      let y = y0 + (y1 - y0) * f;
      const margin = 3 + 9 * (1 - k / corners.length);
      y = Math.max(y, ridgeAt(x) + margin);
      raw.push([x, y]);
    }
  }
  raw.push([summit.x, summit.y]);
  let total = 0;
  const cum = [0];
  for (let k = 1; k < raw.length; k++) {
    total += Math.hypot(raw[k][0] - raw[k - 1][0], raw[k][1] - raw[k - 1][1]);
    cum.push(total);
  }
  const elevAtY = (y) => clamp(startElevation + ((baseY - y) / (baseY - summit.y)) * (height - startElevation), startElevation, height);
  const points = raw.map(([x, y], k) => [round1(x), round1(y), Math.round(k === raw.length - 1 ? height : elevAtY(y)), 1, Math.round((cum[k] / total) * 10000) / 10000]);
  points[0][2] = startElevation;
  points[points.length - 1][4] = 1;

  const camps = [{ name: 'Trailhead', elevation: startElevation, t: 0 }];
  const campAt = (t, name) => {
    let q = 0;
    while (q < points.length - 1 && points[q][4] < t) q++;
    camps.push({ name, elevation: points[q][2], t: points[q][4] });
  };
  if (minutes >= 20) campAt(0.38, 'Lower Camp');
  if (minutes >= 40 && height > 2400) campAt(0.72, 'High Camp');

  // clock: arrive at the chosen moment
  const doy = dayOfYear(DATE);
  const hikeHours = clamp(1.5 + (height - startElevation) / 450, 2, 12);
  const rise = sunriseHour(LAT, doy) || 5;
  const set = sunsetHour(LAT, doy) || 19;
  const target = { sunrise: rise + 0.2, midday: 12.4, sunset: set - 0.5, starlight: 23 }[p.summitAt] || rise + 0.2;
  let start = target - hikeHours;
  let end = target;
  if (start < 0) { start += 24; end += 24; }
  const clock = [[0, Math.round(start * 100) / 100], [1, Math.round(end * 100) / 100]];

  // face the sun for sunrise/sunset summits so the light plays on the peak
  let azimuth = 180;
  if (p.summitAt === 'sunrise') azimuth = solarPosition(LAT, doy, rise).azimuth + 14;
  else if (p.summitAt === 'sunset') azimuth = solarPosition(LAT, doy, set).azimuth - 14;
  else if (p.summitAt === 'starlight') azimuth = 10;
  const fov = 50;

  return {
    schema: 1,
    id: p.id || 'custom-' + seed,
    name: String(p.name || 'Untitled Peak').slice(0, 40),
    country: 'Custom',
    region: 'Custom',
    lat: LAT,
    lon: 0,
    elevation: height,
    startElevation,
    minutes,
    biome: p.biome,
    custom: true,
    params: Object.assign({}, p, { minutes, height, seed }),
    view: { name: 'your basecamp', lat: LAT, lon: 0, elevation: startElevation - 200, distanceKm: 12 },
    projection: { azimuth: Math.round(azimuth * 10) / 10, fov, pxPerDegX: W / fov, pxPerDegY: (W / fov) * 1.5, horizonY },
    layers,
    peakLayer: 2,
    snow,
    water: water ? { y: wy } : null,
    summit,
    trail: { name: (p.name || 'Untitled Peak') + ' Route', source: 'procedural', points, camps, clock, date: DATE },
    attribution: [],
  };
}
