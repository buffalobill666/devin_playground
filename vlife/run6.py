"""run6 — differentiation inside the Theseus: two sorts, one droplet.
Sort A v0=1.25, sort B v0=0.75 (same couplings). Question: does
the moving droplet polarize head/tail spontaneously?
Metric: s = mean(<x_i-cm,h>)_A - mean(<x_i-cm,h>)_B along the
droplet heading h. Null: identical v0 -> s ~ 0.
"""
import json
import numpy as np
from engine import (CFG, step, label_clusters, cluster_cm,
                    min_image)
from run3 import seed_droplet


def mixed_droplet(vA, vB, n=30, steps=800, sample=10, seed=11):
    cfg = dict(CFG, N=2 * n, wa=1.0, wc=0.3, wr=0.8, eta=0.3)
    rng = np.random.default_rng(seed)
    L = cfg['L']
    pxa, pya, tha = seed_droplet(rng, L / 2, L / 2, n, 0.0)
    pxb, pyb, thb = seed_droplet(rng, L / 2, L / 2, n, 0.0)
    px = np.concatenate([pxa, pxb]) % L
    py = np.concatenate([pya, pyb]) % L
    th = np.concatenate([tha, thb])
    v = np.concatenate([np.full(n, vA), np.full(n, vB)])
    isA = np.concatenate([np.ones(n, bool), np.zeros(n, bool)])
    s_t, spd_t, ncl_t, bfrac_t = [], [], [], []
    for t in range(steps):
        px, py, th = step(px, py, th, cfg, rng, v=v)
        if t % sample:
            continue
        cl = label_clusters(px, py, L, cfg['r_int'])
        if not cl:
            continue
        comp, mem = max(cl, key=lambda c: len(c[1]))
        ncl_t.append(len(cl))
        h = np.angle(np.exp(1j * th[mem]).mean())
        cmx, cmy = cluster_cm(px, py, mem, L)
        dx = min_image(px[mem] - cmx, L)
        dy = min_image(py[mem] - cmy, L)
        proj = dx * np.cos(h) + dy * np.sin(h)
        mA = isA[mem]
        if mA.any() and (~mA).any():
            s_t.append(proj[mA].mean() - proj[~mA].mean())
            bfrac_t.append((~mA).mean())
        # coherence = |mean heading vector| of members
        spd_t.append(np.abs(np.exp(1j * th[mem]).mean()))
    tail = max(1, len(s_t) // 2)
    return dict(s_med=round(float(np.median(s_t[tail:])), 3),
                s_trace=[round(x, 2) for x in s_t[::8]],
                ncl_med=float(np.median(ncl_t)),
                b_in_droplet=round(float(np.median(bfrac_t)), 3),
                coherence=round(float(np.median(spd_t)), 3))


if __name__ == '__main__':
    out = {}
    out['diff_v'] = mixed_droplet(1.25, 0.75)
    print('diff_v', json.dumps(out['diff_v']), flush=True)
    out['same_v'] = mixed_droplet(1.0, 1.0)
    print('same_v', json.dumps(out['same_v']), flush=True)
    with open('run6_results.json', 'w') as f:
        json.dump(out, f, indent=1)
