"""Culture at a glance in silhouette language (evening cycle 1).

Landmarks and life drawn as flat silhouettes seated on near mounds and on the far shore, placed in
fractions of the OUTPUT view (u across, v down) so zoom/crop of a peak never pushes them out of frame.
Each motif is a list of polygons/ellipses in local units (1 unit = 1% of the view height), standing
on its ground point; one flat colour per depth (near = darkest), a few flat accents (prayer flags,
the red train, sakura, lit windows at night).
"""
import numpy as np
from silhouette import hexc as C, mix


def _R(x0, y0, x1, y1):
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)


# ------------------------------------------------------------------ motifs (local units, ground at y=0, up is -y)
def pagoda(h):
    """Five-storey pagoda (Chureito): stacked eaves with upturned tips, a spire."""
    s = h / 30.0
    polys = []
    y = 0.0
    w = 5.0
    polys.append(_R(-w * s, -2 * s, w * s, 0))                       # stone base
    y = -2.0
    for k in range(5):
        bw = (3.6 - 0.35 * k) * s
        sh = (3.2 - 0.15 * k) * s
        ew = (7.0 - 0.75 * k) * s
        polys.append(_R(-bw, y * s - sh, bw, y * s))               # storey body
        top = y * s - sh
        polys.append(np.array([[-ew - 0.8 * s, top - 0.4 * s], [-bw, top - 1.6 * s], [bw, top - 1.6 * s],
                               [ew + 0.8 * s, top - 0.4 * s], [ew, top + 0.2 * s], [-ew, top + 0.2 * s]]))
        y = (top - 1.6 * s) / s
    polys.append(_R(-0.35 * s, y * s - 7 * s, 0.35 * s, y * s))          # sorin spire
    return polys


def jroof_house(w, h):
    """Japanese house: low wall, wide hipped roof with a ridge."""
    return [_R(-w / 2, -h * 0.45, w / 2, 0),
            np.array([[-w * 0.62, -h * 0.42], [-w * 0.36, -h], [w * 0.36, -h], [w * 0.62, -h * 0.42]])]


def chalet(w, h):
    """Valais chalet: dark timber box on a stone foot, steep gable roof with wide eaves."""
    return [_R(-w / 2, -h * 0.62, w / 2, 0),
            np.array([[-w * 0.68, -h * 0.55], [0, -h], [w * 0.68, -h * 0.55], [w * 0.6, -h * 0.5],
                      [-w * 0.6, -h * 0.5]])]


def chapel(h):
    s = h / 20.0
    return [_R(-4 * s, -8 * s, 4 * s, 0), np.array([[-4.8 * s, -7.6 * s], [0, -11 * s], [4.8 * s, -7.6 * s]]),
            _R(2.0 * s, -15 * s, 5.0 * s, 0), np.array([[1.6 * s, -14.6 * s], [3.5 * s, -20 * s], [5.4 * s, -14.6 * s]])]


def conifer(h, w_k=0.28, tiers=5):
    """Larch / fir: stacked narrowing tiers on a short trunk."""
    polys = [_R(-0.04 * h, -0.12 * h, 0.04 * h, 0)]
    for k in range(tiers):
        t = k / tiers
        yb = -0.1 * h - t * 0.8 * h
        w = w_k * h * (1 - t * 0.8)
        polys.append(np.array([[-w, yb], [0, yb - 0.32 * h], [w, yb]]))
    polys.append(np.array([[-0.06 * h, -0.85 * h], [0, -h], [0.06 * h, -0.85 * h]]))
    return polys


def round_tree(h, seed):
    """Sakura / maple: a trunk forking into a wide cloud of round crowns. Returns (trunk polys, crowns)."""
    r = np.random.default_rng(seed)
    trunk = [np.array([[-0.075 * h, 0], [-0.045 * h, -0.45 * h], [0.045 * h, -0.45 * h], [0.075 * h, 0]]),
             np.array([[-0.045 * h, -0.38 * h], [-0.3 * h, -0.6 * h], [-0.24 * h, -0.67 * h], [0.02 * h, -0.47 * h]]),
             np.array([[0.045 * h, -0.38 * h], [0.32 * h, -0.58 * h], [0.27 * h, -0.65 * h], [-0.02 * h, -0.47 * h]]),
             np.array([[-0.035 * h, -0.44 * h], [-0.02 * h, -0.7 * h], [0.04 * h, -0.7 * h], [0.035 * h, -0.44 * h]])]
    crowns = []
    for k in range(9):
        a = k / 9 * np.pi
        crowns.append((np.cos(a) * 0.36 * h + r.uniform(-0.04, 0.04) * h,
                       -0.66 * h - np.sin(a) * 0.22 * h + r.uniform(-0.03, 0.03) * h,
                       r.uniform(0.14, 0.2) * h, r.uniform(0.11, 0.15) * h))
    crowns.append((0, -0.72 * h, 0.3 * h, 0.18 * h))
    # eve c2: lower lobes hang over the branch tips, so the trunk disappears into blossom (no bare Y fork)
    crowns += [(-0.27 * h, -0.6 * h, 0.17 * h, 0.11 * h), (0.28 * h, -0.59 * h, 0.17 * h, 0.11 * h),
               (0.0, -0.6 * h, 0.14 * h, 0.09 * h)]
    return trunk, crowns


def acacia(h, seed):
    r = np.random.default_rng(seed)
    tw = 0.035 * h
    polys = [np.array([[-tw, 0], [-tw * 0.6, -0.6 * h], [tw * 0.6, -0.6 * h], [tw, 0]])]
    for s in (-1, 1):
        polys.append(np.array([[-tw * 0.5, -0.56 * h], [s * 0.3 * h, -0.84 * h], [s * 0.3 * h + tw * 0.7, -0.84 * h],
                               [tw * 0.5, -0.56 * h]]))
    cw = h * r.uniform(1.15, 1.35)
    crowns = [(-cw / 2 + (k + 0.5) / 8 * cw, -0.9 * h + r.uniform(-0.02, 0.02) * h, cw * 0.12, h * 0.08)
              for k in range(8)]
    polys.append(np.array([[-cw * 0.5, -0.9 * h], [cw * 0.5, -0.9 * h], [cw * 0.42, -0.84 * h], [-cw * 0.42, -0.84 * h]]))
    return polys, crowns


def giraffe(h, face=1):
    """Giraffe in profile: long legs, sloping back, tall neck, small ossicone head."""
    f = face
    s = h / 20.0
    P = lambda pts: np.array([[f * x * s, y * s] for x, y in pts])
    body = P([(-4.5, -10.5), (3.0, -12.0), (4.2, -11.0), (3.8, -9.0), (-4.2, -8.6), (-5.0, -9.4)])
    neck = P([(2.4, -11.5), (5.6, -18.5), (6.6, -18.4), (4.4, -10.0)])
    head = P([(5.4, -18.2), (6.2, -19.6), (8.6, -18.8), (8.6, -18.0), (6.6, -17.6)])
    horns = P([(5.8, -19.2), (5.9, -20.6), (6.2, -20.6), (6.2, -19.2)])
    tail = P([(-4.8, -10.0), (-5.8, -6.5), (-5.4, -6.4), (-4.4, -9.6)])
    legs = []
    for x0, lean in ((-3.8, 0.4), (-2.6, -0.3), (2.6, 0.3), (3.5, -0.2)):
        legs.append(P([(x0 - 0.35, -9.0), (x0 + lean - 0.3, 0), (x0 + lean + 0.3, 0), (x0 + 0.35, -9.0)]))
    return [body, neck, head, horns, tail] + legs


def rondavel(w, h):
    """Round hut: cylinder wall and a conical thatch with a slight overhang."""
    return [_R(-w / 2, -h * 0.5, w / 2, 0),
            np.array([[-w * 0.66, -h * 0.44], [-w * 0.05, -h], [w * 0.05, -h], [w * 0.66, -h * 0.44]])]


def chorten(h):
    """Sherpa chorten: stepped square base, white dome, harmika, tapering spire with a top finial."""
    s = h / 24.0
    p = [_R(-6 * s, -2 * s, 6 * s, 0), _R(-5 * s, -4 * s, 5 * s, -2 * s), _R(-4 * s, -5.6 * s, 4 * s, -4 * s)]
    dome = (0, -8.4 * s, 4.2 * s, 3.4 * s)
    p.append(_R(-1.6 * s, -13.2 * s, 1.6 * s, -10.8 * s))
    p.append(np.array([[-1.3 * s, -13.2 * s], [0, -22.5 * s], [1.3 * s, -13.2 * s]]))
    return p, [dome, (0, -23.2 * s, 0.6 * s, 0.6 * s)]


def yak(h, face=1):
    f, s = face, h / 10.0
    P = lambda pts: np.array([[f * x * s, y * s] for x, y in pts])
    body = P([(-7.0, -7.2), (-2.0, -8.6), (3.0, -9.6), (4.6, -8.2), (5.0, -5.6), (3.6, -3.2), (-6.4, -3.4),
              (-7.6, -5.2)])
    head = P([(4.0, -8.0), (6.8, -6.8), (7.4, -4.6), (6.0, -4.4), (4.4, -5.6)])
    horn = P([(5.4, -7.4), (5.8, -9.6), (6.4, -9.4), (6.1, -7.2)])
    fringe = P([(-6.4, -3.6), (3.6, -3.4), (3.2, -2.0), (-6.0, -2.2)])
    legs = [P([(x - 0.55, -3.0), (x - 0.5, 0), (x + 0.5, 0), (x + 0.55, -3.0)]) for x in (-5.6, -3.8, 1.8, 3.2)]
    return [body, head, horn, fringe] + legs


def stone_lodge(w, h):
    """Khumbu lodge: low stone block, shallow pitched tin roof."""
    return [_R(-w / 2, -h * 0.72, w / 2, 0)], [np.array([[-w * 0.56, -h * 0.68], [-w * 0.3, -h], [w * 0.3, -h],
                                                       [w * 0.56, -h * 0.68]])]


def train(L, h, cars=3):
    """Rack train (Gornergrat): red cars with a light window band, small pantograph."""
    bodies, wins, pants = [], [], []
    cw = L / cars
    for k in range(cars):
        x0 = -L / 2 + k * cw + 0.08 * h
        x1 = x0 + cw - 0.16 * h
        bodies.append(np.array([[x0, -0.12 * h], [x1, -0.12 * h], [x1, -0.9 * h], [x1 - 0.08 * h, -h],
                                [x0 + 0.08 * h, -h], [x0, -0.9 * h]]))
        for j in range(4):
            wx = x0 + (j + 0.5) / 4 * (x1 - x0)
            wins.append(_R(wx - 0.11 * cw, -0.78 * h, wx + 0.11 * cw - 0.05 * h, -0.5 * h))
        if k == 0:
            pants.append(np.array([[x0 + 0.3 * cw, -h], [x0 + 0.5 * cw, -1.35 * h], [x0 + 0.53 * cw, -1.35 * h],
                                   [x0 + 0.36 * cw, -h]]))
    return bodies, wins, pants


def boat(L):
    """Small lake boat (Kawaguchi): low hull with a cabin."""
    return [np.array([[-L / 2, -0.12 * L], [L / 2, -0.15 * L], [L * 0.4, 0], [-L * 0.42, 0]]),
            _R(-L * 0.12, -0.3 * L, L * 0.16, -0.13 * L)]


def torii(h):
    """Shrine gate standing in the shallows: two pillars, a lower tie beam (nuki) and an upswept lintel (kasagi)."""
    s = h / 10.0
    pil = [np.array([[-3.1 * s, 0], [-2.7 * s, -8.6 * s], [-2.15 * s, -8.6 * s], [-2.45 * s, 0]]),
           np.array([[2.45 * s, 0], [2.15 * s, -8.6 * s], [2.7 * s, -8.6 * s], [3.1 * s, 0]])]
    nuki = _R(-3.4 * s, -7.0 * s, 3.4 * s, -6.35 * s)
    shimaki = _R(-3.6 * s, -8.9 * s, 3.6 * s, -8.4 * s)
    kasagi = np.array([[-4.6 * s, -10.0 * s], [-3.6 * s, -9.2 * s], [3.6 * s, -9.2 * s], [4.6 * s, -10.0 * s],
                       [4.5 * s, -10.35 * s], [0, -9.9 * s], [-4.5 * s, -10.35 * s]])
    gaku = _R(-0.35 * s, -8.4 * s, 0.35 * s, -7.0 * s)
    return pil + [nuki, shimaki, kasagi, gaku]


def mirrored(polys):
    """A motif mirrored about its ground line (its reflection in still water)."""
    out = []
    for P in polys:
        q = np.array(P, float).copy()
        q[:, 1] *= -1
        out.append(q)
    return out


# ------------------------------------------------------------------ placement
class View:
    def __init__(self, cv):
        self.cv = cv
        self.vw = cv.w / cv.s            # frame units across the view
        self.vh = cv.h / cv.s
        self.k = self.vh / 100.0         # 1 local unit = 1% of the view height

    def place(self, polys, u, v, scale=1.0, flip=False):
        out = []
        for P in polys:
            q = np.array(P, float) * self.k * scale
            if flip:
                q[:, 0] *= -1
            q[:, 0] += self.cv.x0 + u * self.vw
            q[:, 1] += self.cv.y0 + v * self.vh
            out.append(q)
        return out

    def place_e(self, items, u, v, scale=1.0, flip=False):
        out = []
        for (x, y, rx, ry) in items:
            out.append(((-x if flip else x) * self.k * scale + self.cv.x0 + u * self.vw,
                        y * self.k * scale + self.cv.y0 + v * self.vh, rx * self.k * scale, ry * self.k * scale))
        return out

    def mound(self, pts):
        """pts: [(u, v), ...] ground line in view fractions; polygon down past the frame foot."""
        a = np.array(pts, float)
        us = np.linspace(a[0, 0], a[-1, 0], 160)
        vs = np.interp(us, a[:, 0], a[:, 1])
        # smooth the polyline (cosine-eased) so the mound reads as a soft layer, not a ruler line
        k = np.ones(9) / 9
        vs = np.convolve(np.pad(vs, 4, mode="edge"), k, mode="valid")
        line = np.stack([self.cv.x0 + us * self.vw, self.cv.y0 + vs * self.vh], 1)
        foot = [[line[-1, 0], self.cv.y0 + self.vh + 20], [line[0, 0], self.cv.y0 + self.vh + 20]]
        return np.concatenate([line, foot]), (us, vs)


def ground(prof, u):
    us, vs = prof
    return float(np.interp(u, us, vs))


def draw(cv, p, tod, spec):
    """spec(view, p, tod) -> list of (mask-builder) layers: [(kind, polys or ellipses, colour)] back to front."""
    V = View(cv)
    for kind, geo, col in spec(V, p, tod):
        if kind == "poly" and len(geo):
            cv.fill(cv.mask(geo), col)
        elif kind == "clip":                  # (polys, clip polys): polys shown only inside the clip
            cv.fill(cv.mask(geo[0]) * cv.mask(geo[1]), col)
        elif kind == "ell" and len(geo):
            cv.fill(cv.ellipses(geo), col)
        elif kind == "mirror":
            # c22 (Denali pond): squeezed mirror of what is already drawn above a shore row:
            # src = shore - (y - shore) / K, so a far summit's reflection fits a shallow pond
            polys, shore_y, K, kt = geo
            m = cv.mask(polys)
            rs = (shore_y - cv.y0) * cv.s
            rows = np.arange(cv.h, dtype=np.float32) + 0.5
            src = np.clip(rs - (rows - rs) / K, 0, cv.h - 1).astype(np.int32)
            refl = cv.img[src]
            t = np.clip((rows - rs) / max(1.0, cv.h - rs), 0, 1)[:, None, None]
            tint = col[0][None, None, :] * (1 - t) + col[1][None, None, :] * t
            if isinstance(kt, tuple):              # (at the far shore, below): more water tint on the shore band
                kt = kt[1] + (kt[0] - kt[1]) * np.clip(1 - (rows - rs) / (0.35 * max(1.0, cv.h - rs)), 0, 1)[:, None, None]
            refl = refl * (1 - kt) + tint * kt
            mm = m[:, :, None]
            cv.img = cv.img * (1 - mm) + refl * mm


def tones(p, tod):
    """Silhouette tones by depth: far (shore), mid, near (darkest)."""
    near = p["detail"]
    mid = mix(p["bank"], p["near"], 0.4)
    far = mix(p["near"], p["far"][1] if isinstance(p["far"], list) else p["far"], 0.45)
    win = p.get("window", C("#ffc46b"))
    return far, mid, near, win
