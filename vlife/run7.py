"""run7 — can a droplet differentiate internally at all?
Arm A: gentle speed gap (1.1/0.9) — sorting without fission?
Arm B: differential cohesion (wc 0.5 vs 0.15, same v) —
       core/shell sorting predicted (strong-coupled central).
Metrics: axial s (head/tail) + radial s_r (periphery-center)
+ ncl + fraction of B inside largest cluster.
"""
import json
import numpy as np
from engine import (CFG, step, label_clusters, cluster_cm,
                    min_image)
from run3 import seed_droplet


def droplet2(vA, vB, wcA, wcB, n=30, steps=800, sample=10, seed=11):
    cfg = dict(CFG, N=2 * n, wa=1.0, wc=0.3, wr=0.8, eta=0.3)
    rng = np.random.default_rng(seed)
    L = cfg['L']
    pa = seed_droplet(rng, L / 2, L / 2, n, 0.0)
    pb = seed_droplet(rng, L / 2, L / 2, n, 0.0)
    px = np.concatenate([pa[0], pb[0]]) % L
    py = np.concatenate([pa[1], pb[1]]) % L
    th = np.concatenate([pa[2], pb[2]])
    v = np.concatenate([np.full(n, vA), np.full(n, vB)])
    wc = np.concatenate([np.full(n, wcA), np.full(n, wcB)])
    isA = np.concatenate([np.ones(n, bool), np.zeros(n, bool)])
    s_ax, s_rad, ncl_t, bfrac, coh = [], [], [], [], []
    for t in range(steps):
        px, py, th = step(px, py, th, cfg, rng, v=v, wca=wc)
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
        rad = np.hypot(dx, dy)
        mA = isA[mem]
        if mA.any() and (~mA).any():
            s_ax.append(proj[mA].mean() - proj[~mA].mean())
            s_rad.append(rad[~mA].mean() - rad[mA].mean())
        bfrac.append((~mA).mean())
        coh.append(np.abs(np.exp(1j * th[mem]).mean()))
    k = max(1, len(s_ax) // 2)
    return dict(s_ax=round(float(np.median(s_ax[k:])), 3)
                if s_ax else None,
                s_rad=round(float(np.median(s_rad[k:])), 3)
                if s_rad else None,
                ncl=float(np.median(ncl_t)),
                b_in=round(float(np.median(bfrac)), 3),
                coherence=round(float(np.median(coh)), 3),
                n_s=len(s_ax))


if __name__ == '__main__':
    out = {}
    out['gentle_v'] = droplet2(1.1, 0.9, 0.3, 0.3)
    print('gentle_v', json.dumps(out['gentle_v']), flush=True)
    out['diff_wc'] = droplet2(1.0, 1.0, 0.5, 0.15)
    print('diff_wc', json.dumps(out['diff_wc']), flush=True)
    out['same_wc'] = droplet2(1.0, 1.0, 0.3, 0.3)
    print('same_wc', json.dumps(out['same_wc']), flush=True)
    with open('run7_results.json', 'w') as f:
        json.dump(out, f, indent=1)
