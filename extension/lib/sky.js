// In-game sky: sun position for a peak's latitude and climbing date, and a
// palette keyed to the sun's elevation (night, twilight, golden hour, day).
import { mix } from './color.js';

const RAD = Math.PI / 180;

/** "08-10" -> day of year (non-leap). */
export function dayOfYear(mmdd) {
  const [m, d] = String(mmdd || '06-21').split('-').map(Number);
  const cum = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334];
  return cum[Math.max(0, Math.min(11, (m || 6) - 1))] + (d || 21);
}

/**
 * Sun elevation and azimuth (degrees; azimuth clockwise from north) for local
 * apparent solar time `hour` (0-24).
 */
export function solarPosition(lat, doy, hour) {
  const decl = 23.44 * Math.sin((2 * Math.PI * (284 + doy)) / 365) * RAD;
  const phi = lat * RAD;
  const H = (15 * (hour - 12)) * RAD;
  const sinEl = Math.sin(phi) * Math.sin(decl) + Math.cos(phi) * Math.cos(decl) * Math.cos(H);
  const el = Math.asin(Math.max(-1, Math.min(1, sinEl)));
  const az = Math.atan2(-Math.sin(H), Math.tan(decl) * Math.cos(phi) - Math.sin(phi) * Math.cos(H));
  return { elevation: el / RAD, azimuth: ((az / RAD) + 360) % 360 };
}

/** Solar hour of sunrise (elevation crosses -0.83 deg) on a given day, or null. */
export function sunriseHour(lat, doy) {
  let prev = solarPosition(lat, doy, 0).elevation;
  for (let m = 1; m <= 720; m++) {
    const h = m / 60;
    const e = solarPosition(lat, doy, h).elevation;
    if (prev < -0.83 && e >= -0.83) return h;
    prev = e;
  }
  return null;
}

/** Solar hour of sunset, or null. */
export function sunsetHour(lat, doy) {
  const rise = sunriseHour(lat, doy);
  return rise == null ? null : 24 - rise;
}

// Keyframes by sun elevation. zenith/upper/horizon colour the sky gradient,
// glow tints the sun's side of the horizon, light is the ambient colour cast on
// the land, level is overall brightness.
const KEYS = [
  { e: -18, zenith: '#060a1a', upper: '#0d1430', horizon: '#18213f', glow: '#1d2546', light: '#2a3556', level: 0.07 },
  { e: -11, zenith: '#0b1330', upper: '#19244d', horizon: '#33396a', glow: '#463f6c', light: '#39436a', level: 0.14 },
  { e: -6, zenith: '#16264f', upper: '#34467a', horizon: '#9c7f9c', glow: '#d39377', light: '#7b7598', level: 0.3 },
  { e: -2, zenith: '#24427a', upper: '#6d80b2', horizon: '#eaa985', glow: '#ff9a62', light: '#d9a690', level: 0.5 },
  { e: 2, zenith: '#33609b', upper: '#93acd2', horizon: '#f3c899', glow: '#ffbc73', light: '#f0c9a6', level: 0.7 },
  { e: 9, zenith: '#4c84c0', upper: '#a9c9e6', horizon: '#e9e9e2', glow: '#fbe1b6', light: '#f4eadb', level: 0.9 },
  { e: 30, zenith: '#4785c6', upper: '#a6cdee', horizon: '#e1edf3', glow: '#f6eedc', light: '#ffffff', level: 1 },
];

const EVENING_WARM = '#ff7f6a';

/**
 * Palette for a sun elevation. `evening` warms twilight towards rose and
 * coral, so dusk and dawn don't look identical.
 */
export function skyPalette(sunElevation, evening) {
  const e = sunElevation;
  let a = KEYS[0];
  let b = KEYS[KEYS.length - 1];
  if (e <= KEYS[0].e) { b = a; } else if (e >= b.e) { a = b; } else {
    for (let i = 1; i < KEYS.length; i++) {
      if (e <= KEYS[i].e) { a = KEYS[i - 1]; b = KEYS[i]; break; }
    }
  }
  const t = a === b ? 0 : (e - a.e) / (b.e - a.e);
  const p = {};
  for (const k of ['zenith', 'upper', 'horizon', 'glow', 'light']) p[k] = mix(a[k], b[k], t);
  p.level = a.level + (b.level - a.level) * t;

  // twilight strength peaks around the horizon crossing
  const twilight = Math.exp(-Math.pow((e + 1.5) / 5, 2));
  if (evening) {
    p.horizon = mix(p.horizon, EVENING_WARM, 0.18 * twilight);
    p.glow = mix(p.glow, EVENING_WARM, 0.25 * twilight);
  }
  p.night = Math.max(0, Math.min(1, (-e - 4) / 10)); // star visibility
  p.glowStrength = Math.max(0.15, twilight);
  p.alpenglow = Math.exp(-Math.pow((e - 1.5) / 3.2, 2)); // pink light on snow
  p.sunElevation = e;
  return p;
}
