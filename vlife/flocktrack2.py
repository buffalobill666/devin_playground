"""flocktrack2.py — ворота по плотности (c12-86).

Урок v1: перколированный комок 80% мира + плещущееся членство —
vfrac ЦМ вышел ЗА скорость частицы, что невозможно для вещества.
Метрика мерила churn, не полёт. Починка: гейт по локальной
плотности — кластерятся только частицы с >=4 соседями в 1.2
(плотное ядро), газ исключён ПОСТРОЕНИЕМ, не порогом размера.
Предрегистрация та же: alpha > 1.3 + vfrac в (0, 1) — объект;
vfrac ~ 0 — конденсат; потеря трека — стая не живёт долго.
"""
import numpy as np
import sys
sys.path.insert(0, '.')
import engine
from engine import label_clusters, min_image
import json

z = np.load('flock_snaps.npz', allow_pickle=True)
snaps = z['snaps']
L = 56.0
LINK = 1.2
GATE = 4
MIN = 30

def dense_gate(px, py, L, r, gate):
    """индексы частиц с >= gate соседями в радиусе r (тор)"""
    idx = []
    N = len(px)
    for i in range(N):
        dx = min_image(px - px[i], L)
        dy = min_image(py - py[i], L)
        cnt = int(((dx*dx + dy*dy) <= r*r).sum()) - 1
        if cnt >= gate:
            idx.append(i)
    return np.array(idx, dtype=int)

prev = None
track = []
alive = 0
sizes = []
for s in snaps[:60]:
    px = np.asarray(s[0], dtype=float)
    py = np.asarray(s[1], dtype=float)
    dense = dense_gate(px, py, L, LINK, GATE)
    if len(dense) < MIN:
        track.append(None)
        continue
    cl = label_clusters(px[dense], py[dense], L, LINK)
    cl = [c for c in cl if len(c[1]) >= MIN]
    if not cl:
        track.append(None)
        continue
    if prev is None:
        best = max(cl, key=lambda c: len(c[1]))
    else:
        best = max(cl, key=lambda c: len(c[0] & prev[0]))
        if len(best[0] & prev[0]) < 5:
            best = max(cl, key=lambda c: len(c[1]))
    cmx, cmy = engine.cluster_cm(px[dense], py[dense], best[1], L)
    track.append((cmx, cmy, len(best[1])))
    sizes.append(len(best[1]))
    prev = best
    alive += 1

pts = [t for t in track if t]
print(json.dumps(dict(alive=alive, of=60, sizes=sizes[:8])), flush=True)
if len(pts) > 6:
    unwrapped = [np.array(pts[0][:2])]
    for i in range(1, len(pts)):
        dx = min_image(pts[i][0] - pts[i-1][0], L)
        dy = min_image(pts[i][1] - pts[i-1][1], L)
        unwrapped.append(unwrapped[-1] + np.array([dx, dy]))
    uw = np.array(unwrapped)
    disps = []
    for lag in (2, 5, 10, 20):
        if len(uw) > lag + 2:
            d = [np.hypot(*(uw[i+lag] - uw[i])) for i in range(0, len(uw) - lag, lag)]
            if len(d) > 1:
                disps.append((lag, float(np.mean(d))))
    steps = [np.hypot(*(uw[i+1]-uw[i])) for i in range(len(uw)-1)]
    vfrac = float(np.mean(steps) / 5.0)
    out = dict(vfrac=round(vfrac, 3),
               disps=[(l, round(d, 2)) for l, d in disps])
    if len(disps) > 1:
        ls = np.log([x[0] for x in disps])
        ds = np.log([max(x[1], 1e-9) for x in disps])
        out['alpha'] = round(float(np.polyfit(ls, ds, 1)[0]), 3)
    print(json.dumps(out), flush=True)
print('flocktrack2 done', flush=True)
