"""run8 — vision cone: does anisotropic sensing give head/tail?
Particles only interact with neighbors inside frontal cone
(|phi - theta| <= cone). Prediction: droplet elongates along
heading; front/back mass asymmetry = a nose.
"""
import json
import numpy as np
from engine import (CFG, step, label_clusters, cluster_cm,
                    min_image)
from run3 import seed_droplet


def cone_run(cone, wc=0.3, n=60, steps=800, sample=10, seed=11):
    cfg = dict(CFG, N=n, wa=1.0, wc=wc, wr=0.8, eta=0.3,
               cone=cone)
    rng = np.random.default_rng(seed)
    L = cfg['L']
    px, py, th = seed_droplet(rng, L / 2, L / 2, n, 0.0)
    px, py = px % L, py % L
    asp, frontmass, ncl_t, coh_t = [], [], [], []
    for t in range(steps):
        px, py, th = step(px, py, th, cfg, rng)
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
        along = dx * np.cos(h) + dy * np.sin(h)
        perp = -dx * np.sin(h) + dy * np.cos(h)
        if along.std() + perp.std() > 0:
            asp.append(along.std() / max(perp.std(), 1e-9))
        frontmass.append((along > 0).mean())
        coh_t.append(np.abs(np.exp(1j * th[mem]).mean()))
    k = max(1, len(asp) // 2)
    return dict(cone=round(cone, 3),
                aspect=round(float(np.median(asp[k:])), 3),
                frontmass=round(float(np.median(frontmass[k:])), 3),
                ncl=float(np.median(ncl_t)),
                coherence=round(float(np.median(coh_t)), 3))


if __name__ == '__main__':
    out = {}
    for name, cone, wc in [('full', np.pi, 0.3),
                           ('half', np.pi / 2, 0.3),
                           ('narrow', np.pi / 3, 0.3),
                           ('half_wc45', np.pi / 2, 0.45),
                           ('c045', 0.45 * np.pi, 0.3)]:
        out[name] = cone_run(cone, wc)
        print(name, json.dumps(out[name]), flush=True)
    with open('run8_results.json', 'w') as f:
        json.dump(out, f, indent=1)
