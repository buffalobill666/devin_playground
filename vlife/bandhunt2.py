"""bandhunt2.py — охота с исправленным зрением (c12-76).

Урок v1: линковка по r_int=3.0 при зазоре 1.62 — перколяция
по построению. Починка тройная:
  1. линковка 1.4 (чуть выше r_rep=1.2 — плотное держит соседей)
  2. контраст плотности: сетка 14x14, CV плотности (std/mean) —
     фазовое разделение видит независимый канал
  3. КАДРЫ на диск — глаз решает
Предрегистрация стоит от v1: pol (0.3,0.7) + frac (0.2,0.7)
+ alpha > 1.3 — но теперь измеренные честно.
"""
import numpy as np
import sys
sys.path.insert(0, '.')
import engine
from engine import CFG
import json

def run2(cfg, seed=5):
    """прогон через engine.run, потом пересчёт кластеров на 1.4"""
    frames, cm_path = engine.run(cfg, seed=seed)
    return frames, cm_path


import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def density_cv(px, py, L, grid=14):
    h, _, _ = np.histogram2d(px, py, bins=grid, range=[[0,L],[0,L]])
    return float(h.std() / max(h.mean(), 1e-9))

out = []
for wc in [0.1, 0.0]:
    cfg = dict(CFG)
    cfg['eta'] = 1.8
    cfg['wc'] = wc
    cfg['p_die'] = 0.0
    cfg['p_birth'] = 0.0
    frames, cm_path, xyz = engine.run(cfg, seed=5)
    px, py, th = xyz
    last = frames[-1]
    L = cfg['L']
    # честная линковка 1.4
    cl = engine.label_clusters(px, py, L, 1.4)
    sizes = sorted((len(c[1]) for c in cl), reverse=True)
    frac = (sizes[0] if sizes else 0) / len(px)
    cv = density_cv(px, py, L)
    # кадр для глаза
    fig, ax = plt.subplots(figsize=(5,5))
    ax.scatter(px, py, c=th, cmap='hsv', s=3)
    ax.set_title(f'wc={wc} pol={last.get("pol",0):.2f} frac1.4={frac:.2f} cv={cv:.2f}')
    ax.set_xlim(0,L); ax.set_ylim(0,L)
    fig.savefig(f'band_wc{wc}.png', dpi=90)
    plt.close(fig)
    rec = dict(wc=wc, pol=round(last.get('pol',0),3),
               frac14=round(frac,3), ncl14=len(cl),
               cv=round(cv,3), nsizes=sizes[:4])
    out.append(rec)
    print(json.dumps(rec), flush=True)
print('bandhunt2 done')
