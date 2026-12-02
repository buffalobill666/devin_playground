"""run3 — droplet collision: merge, bounce, or pass-through?
Two hand-seeded droplets (~30 particles each) on collision
courses. Classify outcome by cluster count + member headings."""
import json
import numpy as np
from engine import CFG, step, label_clusters, cluster_cm, min_image


def seed_droplet(rng, cx, cy, n, heading, radius=2.5):
    ang = rng.uniform(0, 2 * np.pi, n)
    rr = radius * np.sqrt(rng.uniform(0, 1, n))
    px = cx + rr * np.cos(ang)
    py = cy + rr * np.sin(ang)
    th = heading + rng.uniform(-0.2, 0.2, n)
    return px, py, th


def collide(dy=0.0, steps=160, sample=2, seed=11, n=30):
    cfg = dict(CFG, N=2 * n, wa=1.0, wc=0.3, wr=0.8, eta=0.2)
    rng = np.random.default_rng(seed)
    L = cfg['L']
    xa, xb, y = 12.0, 44.0, L / 2 + dy
    pxa, pya, tha = seed_droplet(rng, xa, L / 2, n, 0.0)
    pxb, pyb, thb = seed_droplet(rng, xb, y, n, np.pi)
    px = np.concatenate([pxa, pxb]) % L
    py = np.concatenate([pya, pyb]) % L
    th = np.concatenate([tha, thb])
    hist = []
    for t in range(steps):
        px, py, th = step(px, py, th, cfg, rng)
        if t % sample:
            continue
        cl = label_clusters(px, py, L, cfg['r_int'])
        rec = dict(t=t, ncl=len(cl))
        heads = []
        for comp, mem in cl:
            heads.append(float(np.angle(np.exp(1j * th[mem]).mean())))
        rec['sizes'] = sorted((len(m) for _, m in cl), reverse=True)
        rec['heads'] = heads
        hist.append(rec)
    # classification on the tail
    tail = [h for h in hist if h['t'] > steps * 0.6]
    ncl_end = int(np.median([h['ncl'] for h in tail]))
    heads_end = []
    for h in tail[-5:]:
        heads_end.extend(h['heads'])
    if ncl_end <= 1:
        verdict = 'MERGED'
    else:
        hs = sorted(heads_end)
        verdict = f'SPLIT heads={[round(h, 2) for h in hs]}'
    return dict(dy=dy, ncl_end=ncl_end, verdict=verdict,
                trace=[(h['t'], h['ncl'], h['sizes'][:3]) for h in hist])


if __name__ == '__main__':
    for dy in (0.0, 6.0):
        out = collide(dy=dy)
        print(json.dumps({k: v for k, v in out.items() if k != 'trace'}),
              flush=True)
        for tr in out['trace'][::5]:
            print('   ', tr, flush=True)
