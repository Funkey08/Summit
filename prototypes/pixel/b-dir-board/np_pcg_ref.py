"""Pure-Python numpy.random.default_rng(seed).random() (SeedSequence + PCG64), the spec for the Swift port.

The board prototype draws from numpy's default_rng, so BoardFujiScene needs this exact stream.
Run: uv run --with numpy python np_pcg_ref.py   (checks against numpy and prints Swift test vectors)
"""
M32 = 0xFFFFFFFF
M64 = (1 << 64) - 1
M128 = (1 << 128) - 1
INIT_A, MULT_A, INIT_B, MULT_B = 0x43b0d7e5, 0x931e8875, 0x8b51f9dd, 0x58f38ded
MIX_L, MIX_R = 0xca01f9dd, 0x4973f715
PCG_MULT = 0x2360ed051fc65da44385df649fccf645


def seed_pool(seed):
    ent = []
    s = seed
    while True:
        ent.append(s & M32)
        s >>= 32
        if s == 0:
            break
    hc = INIT_A

    def hashmix(v):
        nonlocal hc
        v = (v ^ hc) & M32
        hc = (hc * MULT_A) & M32
        v = (v * hc) & M32
        return v ^ (v >> 16)

    def mix(x, y):
        r = (MIX_L * x - MIX_R * y) & M32
        return r ^ (r >> 16)

    pool = [hashmix(ent[i] if i < len(ent) else 0) for i in range(4)]
    for i_src in range(4):
        for i_dst in range(4):
            if i_src != i_dst:
                pool[i_dst] = mix(pool[i_dst], hashmix(pool[i_src]))
    for i_src in range(4, len(ent)):
        for i_dst in range(4):
            pool[i_dst] = mix(pool[i_dst], hashmix(ent[i_src]))
    return pool


def generate_state64(pool, n64):
    hc = INIT_B
    w = []
    for i in range(n64 * 2):
        v = pool[i % 4]
        v = (v ^ hc) & M32
        hc = (hc * MULT_B) & M32
        v = (v * hc) & M32
        w.append(v ^ (v >> 16))
    return [w[2 * i] | (w[2 * i + 1] << 32) for i in range(n64)]


class PCG64:
    def __init__(self, seed):
        v = generate_state64(seed_pool(seed), 4)
        initstate = (v[0] << 64) | v[1]
        initseq = (v[2] << 64) | v[3]
        self.inc = ((initseq << 1) | 1) & M128
        self.state = 0
        self._step()
        self.state = (self.state + initstate) & M128
        self._step()

    def _step(self):
        self.state = (self.state * PCG_MULT + self.inc) & M128

    def next64(self):
        self._step()
        s = self.state
        rot = s >> 122
        x = ((s >> 64) ^ s) & M64
        return ((x >> rot) | (x << ((64 - rot) & 63))) & M64

    def random(self):
        return (self.next64() >> 11) * (1.0 / 9007199254740992.0)


if __name__ == '__main__':
    import numpy as np
    bad = 0
    for seed in (5, 7, 13, 19, 29, 41, 53, 71, 83, 97, 1000, 1047, 3000, 3031):
        a = np.random.default_rng(seed).random(300)
        r = PCG64(seed)
        b = [r.random() for _ in range(300)]
        bad += sum(1 for x, y in zip(a, b) if x != y)
    # bulk draw r.random((H, W)) must equal successive scalar draws
    g = np.random.default_rng(71)
    g.random(5)
    bulk = g.random((3, 4)).ravel()
    r = PCG64(71)
    [r.random() for _ in range(5)]
    bad += sum(1 for x in bulk if x != r.random())
    print('mismatches', bad)
    for seed in (41, 1000):
        r = PCG64(seed)
        print(seed, [repr(r.random()) for _ in range(3)])
