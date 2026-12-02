"""run9 — the integrated organism: turnover + two sorts + cone
in ONE world. Does a droplet keep all three signatures at once
(Theseus / membrane / axis) — or do the mechanisms conflict?
Sorts: A wc=0.40 (core), B wc=0.20 (skin), inherited at birth.
"""
import json
import numpy as np
from engine import (CFG, step, turnover, label_clusters,
                    cluster_cm, min_image)

FLUX = dict(p_die=0.005, p_birth=0.03, n_cap=14, n_max=600)


def combined(over, warmup=300, measure=2000, sample=10, seed=7):
    cfg = dict(CFG, N=250, wa=1.0, wr=0.8, eta=0.3,
               cone=np.pi / 2, **FLUX)
    cfg.update(over)
    rng = np.random.default_rng(seed)
    L = cfg['L']
    px = rng.uniform(0, L, cfg['N'])
    py = rng.uniform(0, L, cfg['N'])
    th = rng.uniform(-np.pi, np.pi, cfg['N'])
    ids = np.arange(cfg['N'])
    isA = rng.random(cfg['N']) < 0.5
    if cfg.get('one_sort'):
        isA[:] = True
        wc = np.full(cfg['N'], 0.30)
    else:
        wc = np.where(isA, 0.40, 0.20)
    v = np.full(cfg['N'], 1.0)
    extras = [isA, wc, v]
    next_id = cfg['N']
    counts = np.zeros(cfg['N'], dtype=int)
    prev_cells, anchor, jac = None, None, []
    cm_path, rec = [], []
    for t in range(warmup + measure):
        px, py, th = step(px, py, th, cfg, rng, counts=counts,
                          v=v, wca=wc)
        px, py, th, ids, next_id, extras = turnover(
            px, py, th, ids, counts, cfg, rng, next_id, extras)
        isA, wc, v = extras
        counts = np.zeros(len(px), dtype=int)
        if t < warmup or t % sample or len(px) == 0:
            continue
        cl = label_clusters(px, py, L, cfg['r_int'])
        if not cl:
            prev_cells = None
            continue
        tr = (max(cl, key=lambda c: len(c[0] & prev_cells))
              if prev_cells else max(cl, key=lambda c: len(c[1])))
        prev_cells = tr[0]
        mem = tr[1]
        mids = set(ids[mem].tolist())
        if anchor is None and len(mids) >= 15:
            anchor = mids
        if anchor:
            jac.append(len(mids & anchor) / len(mids | anchor))
        cmx, cmy = cluster_cm(px, py, mem, L)
        h = np.angle(np.exp(1j * th[mem]).mean())
        dx = min_image(px[mem] - cmx, L)
        dy = min_image(py[mem] - cmy, L)
        proj = dx * np.cos(h) + dy * np.sin(h)
        rad = np.hypot(dx, dy)
        mA = isA[mem]
        rec.append(dict(
            s1=len(mem), ncl=len(cl), N=len(px),
            fm=float((proj > 0).mean()),
            srad=(float(rad[~mA].mean() - rad[mA].mean())
                  if mA.any() and (~mA).any() else np.nan),
            coh=float(np.abs(np.exp(1j * th[mem]).mean()))))
        if cm_path:
            ddx = min_image(cmx - cm_path[-1][0], L)
            ddy = min_image(cmy - cm_path[-1][1], L)
            cm_path.append((cm_path[-1][0] + ddx,
                            cm_path[-1][1] + ddy))
        else:
            cm_path.append((cmx, cmy))
    q = lambda a: [round(float(x), 3) for x in
                   [a[len(a) // 4], a[len(a) // 2],
                    a[3 * len(a) // 4], a[-1]]] if a else []
    cp = np.array(cm_path)
    spd = (np.median(np.hypot(*np.diff(cp.T))) / (sample * 1.0)
           if len(cp) > 2 else np.nan)
    return dict(
        N_q=q([r['N'] for r in rec]), ncl_q=q([r['ncl'] for r in rec]),
        s1_q=q([r['s1'] for r in rec]),
        frontmass=round(float(np.nanmedian(
            [r['fm'] for r in rec[len(rec) // 2:]])), 3),
        s_rad=round(float(np.nanmedian(
            [r['srad'] for r in rec[len(rec) // 2:]])), 3),
        coherence=round(float(np.nanmedian(
            [r['coh'] for r in rec])), 3),
        cm_speed=round(float(spd), 4),
        jac_end=round(jac[-1], 3) if jac else None,
        extinct=bool(len(px) == 0))


if __name__ == '__main__':
    out = combined({})
    print('combined', json.dumps(out), flush=True)
    with open('run9_results.json', 'w') as f:
        json.dump(out, f, indent=1)
