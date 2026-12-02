"""run4 — does the droplet POPULATION survive?
(a) coarsening: ncl(t), largest(t) over 2000 steps, 3 configs
(b) size ceiling: seeded droplet 100 vs 20 — shedding or holding?"""
import json
import numpy as np
from engine import CFG, step, label_clusters
from run3 import seed_droplet


def coarsen(over, steps=2000, sample=10, warmup=300, seed=7):
    cfg = dict(CFG, N=300, wa=1.0, wc=0.3, wr=0.8, eta=0.3)
    cfg.update(over)
    rng = np.random.default_rng(seed)
    L = cfg['L']
    px = rng.uniform(0, L, cfg['N'])
    py = rng.uniform(0, L, cfg['N'])
    th = rng.uniform(-np.pi, np.pi, cfg['N'])
    for _ in range(warmup):
        px, py, th = step(px, py, th, cfg, rng)
    ncl_t, s1_t, mean_t = [], [], []
    for t in range(steps):
        px, py, th = step(px, py, th, cfg, rng)
        if t % sample:
            continue
        cl = label_clusters(px, py, L, cfg['r_int'])
        sizes = sorted((len(m) for _, m in cl), reverse=True)
        ncl_t.append(len(cl))
        s1_t.append(sizes[0] if sizes else 0)
        mean_t.append(float(np.mean(sizes)) if sizes else 0.0)
    q = lambda a: [a[len(a) // 4], a[len(a) // 2],
                   a[3 * len(a) // 4], a[-1]]
    return dict(ncl_q=q(ncl_t), s1_q=q(s1_t),
                ncl_end=ncl_t[-1], s1_end=s1_t[-1],
                mean_size_end=round(mean_t[-1], 1))


def droplet_hold(n0, steps=800, sample=10, seed=11):
    cfg = dict(CFG, N=n0, wa=1.0, wc=0.3, wr=0.8, eta=0.3)
    rng = np.random.default_rng(seed)
    px, py, th = seed_droplet(rng, cfg['L'] / 2, cfg['L'] / 2, n0, 0.0,
                              radius=max(2.5, np.sqrt(n0) * 0.6))
    px, py = px % cfg['L'], py % cfg['L']
    s1_t, ncl_t = [], []
    for t in range(steps):
        px, py, th = step(px, py, th, cfg, rng)
        if t % sample:
            continue
        cl = label_clusters(px, py, cfg['L'], cfg['r_int'])
        sizes = sorted((len(m) for _, m in cl), reverse=True)
        ncl_t.append(len(cl))
        s1_t.append(sizes[0] if sizes else 0)
    return dict(n0=n0, s1_start=s1_t[0], s1_end=s1_t[-1],
                s1_min=min(s1_t), ncl_end=ncl_t[-1])


if __name__ == '__main__':
    out = {}
    out['coarse_base'] = coarsen({})
    print(json.dumps(out['coarse_base']), flush=True)
    out['coarse_wr16'] = coarsen(dict(wr=1.6))
    print(json.dumps(out['coarse_wr16']), flush=True)
    out['coarse_e06'] = coarsen(dict(eta=0.6))
    print(json.dumps(out['coarse_e06']), flush=True)
    out['drop100'] = droplet_hold(100)
    print(json.dumps(out['drop100']), flush=True)
    out['drop20'] = droplet_hold(20)
    print(json.dumps(out['drop20']), flush=True)
    with open('run4_results.json', 'w') as f:
        json.dump(out, f, indent=1)
