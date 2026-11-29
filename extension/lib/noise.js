// Seeded randomness and 1-D noise for procedural scenery.

/** Deterministic 32-bit hash of a string. */
export function hashString(s) {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
}

/** mulberry32: fast seeded PRNG returning floats in [0, 1). */
export function rng(seed) {
  let a = (typeof seed === 'string' ? hashString(seed) : seed >>> 0) || 1;
  return function () {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Smooth 1-D value noise in [-1, 1], period-free. */
export function valueNoise(seed) {
  const r = rng(seed);
  const table = new Float32Array(512);
  for (let i = 0; i < table.length; i++) table[i] = r() * 2 - 1;
  return function (x) {
    const i = Math.floor(x);
    const f = x - i;
    const a = table[((i % 512) + 512) % 512];
    const b = table[(((i + 1) % 512) + 512) % 512];
    const u = f * f * (3 - 2 * f);
    return a + (b - a) * u;
  };
}

/** Fractal sum of value noise. Roughly in [-1, 1]. */
export function fbm(noise, x, octaves, gain, lacunarity) {
  const g = gain == null ? 0.5 : gain;
  const l = lacunarity == null ? 2 : lacunarity;
  let amp = 1;
  let freq = 1;
  let sum = 0;
  let norm = 0;
  for (let o = 0; o < (octaves || 5); o++) {
    sum += amp * noise(x * freq + o * 17.31);
    norm += amp;
    amp *= g;
    freq *= l;
  }
  return sum / norm;
}

/** Ridged variant: sharp crests, like eroded mountain skylines. */
export function ridged(noise, x, octaves) {
  let amp = 1;
  let freq = 1;
  let sum = 0;
  let norm = 0;
  for (let o = 0; o < (octaves || 5); o++) {
    sum += amp * (1 - Math.abs(noise(x * freq + o * 31.7)));
    norm += amp;
    amp *= 0.5;
    freq *= 2;
  }
  return sum / norm; // 0..1
}
