"""run5 — Ship of Theseus: does a droplet persist as ONE entity
while its membership turns over completely? Does it still move?

Arms: flux_align (wa=1 + turnover) vs flux_null (wa=0 + turnover).
Metrics per sample: N, ncl, s1, Jaccard(tracked members, anchor),
CM speed of tracked droplet.
"""
import json
import numpy as np
from engine import (CFG, step, turnover, label_clusters,
                    min_image, cluster_cm)

FLUX = dict(p_die=0.005, p_birth=0.03, n_cap=14, n_max=600)


def flux_run(over, warmup=300, measure=2000, sample=10, seed=7):
    cfg = dict(CFG, N=250, wa=1.0, wc=0.3, wr=0.8, eta=0.3, **FLUX)
    cfg.update(over)
    rng = np.random.default_rng(seed)
    L = cfg['L']
    px = rng.uniform(0, L, cfg['N'])
    py = rng.uniform(0, L, cfg['N'])
    th = rng.uniform(-np.pi, np.pi, cfg['N'])
    ids = np.arange(cfg['N'])
    next_id = cfg['N']
    counts = np.zeros(cfg['N'], dtype=int)
    for _ in range(warmup):
        px, py, th = step(px, py, th, cfg, rng, counts=counts)
        px, py, th, ids, next_id = turnover(px, py, th, ids, counts,
                                            cfg, rng, next_id)
        counts = np.zeros(len(px), dtype=int)
    frames, prev_cells, anchor, jac = [], None, None, []
    cm_path = []
    for t in range(measure):
        px, py, th = step(px, py, th, cfg, rng, counts=counts)
        px, py, th, ids, next_id = turnover(px, py, th, ids, counts,
                                            cfg, rng, next_id)
        counts = np.zeros(len(px), dtype=int)
        if t % sample or len(px) == 0:
            continue
        cl = label_clusters(px, py, L, cfg['r_int'])
        if cl:
            tr = (max(cl, key=lambda c: len(c[0] & prev_cells))
                  if prev_cells else max(cl, key=lambda c: len(c[1])))
            prev_cells = tr[0]
            mids = set(ids[tr[1]].tolist())
            if anchor is None and len(mids) >= 15:
                anchor = mids
            if anchor:
                jac.append(len(mids & anchor) / len(mids | anchor))
            cm = cluster_cm(px, py, tr[1], L)
            if cm_path:
                dx = min_image(cm[0] - cm_path[-1][0], L)
                dy = min_image(cm[1] - cm_path[-1][1], L)
                cm_path.append((cm_path[-1][0] + dx,
                                cm_path[-1][1] + dy))
            else:
                cm_path.append(cm)
        else:
            prev_cells = None
        sizes = sorted((len(m) for _, m in cl), reverse=True)
        frames.append(dict(t=t, N=len(px), ncl=len(cl),
                           s1=sizes[0] if sizes else 0))
    q = lambda a: [a[len(a) // 4], a[len(a) // 2],
                   a[3 * len(a) // 4], a[-1]] if a else []
    return dict(N_q=q([f['N'] for f in frames]),
                ncl_q=q([f['ncl'] for f in frames]),
                s1_q=q([f['s1'] for f in frames]),
                jac_end=round(jac[-1], 3) if jac else None,
                jac_trace=[round(j, 2) for j in jac[::20]],
                cm_speed_frac=(round(float(np.median(
                    np.hypot(*np.diff(np.array(cm_path).T)))
                    / (sample * cfg['v0'])), 4)
                    if len(cm_path) > 2 else None),
                extinct=(len(px) == 0))


if __name__ == '__main__':
    out = {}
    for name, over in [("flux_align", {}), ("flux_null", dict(wa=0.0))]:
        out[name] = flux_run(over)
        print(name, json.dumps(out[name]), flush=True)
    with open('run5_results.json', 'w') as f:
        json.dump(out, f, indent=1)
