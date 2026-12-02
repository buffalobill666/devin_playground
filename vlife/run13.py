"""run13 — course inertia: does a droplet's heading have mass?
Two droplets collide at 90 deg with unequal sizes. Three
verdicts distinguishable:
  momentum:  merged heading = atan2(nB*vB, nA*vA)
  big-wins:  merged heading = heading of larger droplet
  scrambled: neither.
Arms: (nA,nB) = (60,30),(30,60),(45,45)."""
import json
import numpy as np
from engine import CFG, step, label_clusters
from run3 import seed_droplet


def collide(nA, nB, hB=-np.pi / 2, steps=200, seed=11):
    cfg = dict(CFG, N=nA + nB, wa=1.0, wc=0.3, wr=0.8, eta=0.2)
    rng = np.random.default_rng(seed)
    L = cfg['L']
    # A at (8, 16) heading +x; B at (38, 46) heading -y.
    # They meet near (38, 16~18) after ~28-30 steps.
    pxa, pya, tha = seed_droplet(rng, 8.0, 16.0, nA, 0.0)
    pxb, pyb, thb = seed_droplet(rng, 38.0, 46.0, nB, hB)
    px = np.concatenate([pxa, pxb]) % L
    py = np.concatenate([pya, pyb]) % L
    th = np.concatenate([tha, thb])
    tail_h, tail_ncl, tail_s = [], [], []
    for t in range(steps):
        px, py, th = step(px, py, th, cfg, rng)
        if t > steps * 0.55 and t % 4 == 0:
            cl = label_clusters(px, py, L, cfg['r_int'])
            if cl:
                big = max(cl, key=lambda c: len(c[1]))
                tail_h.append(float(np.angle(
                    np.exp(1j * th[big[1]]).mean())))
                tail_ncl.append(len(cl))
                tail_s.append(len(big[1]))
    return dict(
        nA=nA, nB=nB,
        ncl_end=int(np.median(tail_ncl)),
        s1=int(np.median(tail_s)),
        head_med=round(float(np.median(tail_h)), 3),
        head_spread=round(float(np.std(tail_h)), 3),
        momentum_pred=round(float(
            np.arctan2(nB * np.sin(hB), nA + nB * np.cos(hB))), 3))


if __name__ == '__main__':
    out = {}
    for nA, nB in [(60, 30), (30, 60), (45, 45)]:
        r = collide(nA, nB)
        out[f'{nA}v{nB}'] = r
        print(f'{nA}v{nB}', json.dumps(r), flush=True)
    with open('run13_results.json', 'w') as f:
        json.dump(out, f, indent=1)
