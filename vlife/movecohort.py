"""movecohort.py — движется ли ПЕРСИСТЕНТНАЯ когорта (c12-90).

Предпосылка из pivot1: при eta=1.0 когорта держит 0.6 удержания
на плато (4x контроля) — идентичность жива. Теперь вопрос
движения задаётся правильно: не трекинг переливающегося комка,
а ЦМ КОГОРТЫ по составу — те же 147 частиц, куда бы ни делись.
Если когорта когерентна, её ЦМ ползёт; если распалась в пену
по миру — ЦМ маятниковит вокруг центра мира.
Мера: MSD развёрнутого пути ЦМ когорты C0 + vfrac в единицах v0.
"""
import numpy as np
import sys
sys.path.insert(0, '.')
import engine
from engine import label_clusters, min_image
import json

z = np.load('pivot_A_eta1.0.npz', allow_pickle=True)
snaps = z['snaps']
L = 56.0
LINK = 1.2
GATE = 4
MIN = 30

def dense_gate(px, py):
    idx = []
    for i in range(len(px)):
        dx = min_image(px - px[i], L)
        dy = min_image(py - py[i], L)
        if int(((dx*dx + dy*dy) <= LINK*LINK).sum()) - 1 >= GATE:
            idx.append(i)
    return np.array(idx, dtype=int)

t0 = 10
px0 = np.asarray(snaps[t0][0], dtype=float)
py0 = np.asarray(snaps[t0][1], dtype=float)
d0 = dense_gate(px0, py0)
cl = label_clusters(px0[d0], py0[d0], L, LINK)
cl = [c for c in cl if len(c[1]) >= MIN]
best = max(cl, key=lambda c: len(c[1]))
C0 = np.array(sorted(d0[list(best[1])].tolist()))
print(json.dumps(dict(cohort=len(C0))), flush=True)

# ЦМ когорты по составу через снапшоты, circular mean
pts = []
pols = []
for k in range(30):
    px = np.asarray(snaps[t0+k][0], dtype=float)
    py = np.asarray(snaps[t0+k][1], dtype=float)
    th = np.asarray(snaps[t0+k][2], dtype=float)
    mx = np.exp(1j * px[C0] / L * 2*np.pi).mean()
    my = np.exp(1j * py[C0] / L * 2*np.pi).mean()
    cx = (np.angle(mx) % (2*np.pi)) / (2*np.pi) * L
    cy = (np.angle(my) % (2*np.pi)) / (2*np.pi) * L
    pts.append((cx, cy))
    pols.append(float(abs(np.exp(1j*th[C0]).mean())))

unwrapped = [np.array(pts[0])]
for i in range(1, len(pts)):
    dx = min_image(pts[i][0] - pts[i-1][0], L)
    dy = min_image(pts[i][1] - pts[i-1][1], L)
    unwrapped.append(unwrapped[-1] + np.array([dx, dy]))
uw = np.array(unwrapped)
steps = [np.hypot(*(uw[i+1]-uw[i])) for i in range(len(uw)-1)]
vfrac = float(np.mean(steps) / 5.0)
disps = []
for lag in (2, 5, 10, 20):
    if len(uw) > lag + 2:
        d = [np.hypot(*(uw[i+lag] - uw[i])) for i in range(0, len(uw) - lag, lag)]
        if len(d) > 1:
            disps.append((lag, float(np.mean(d))))
out = dict(vfrac=round(vfrac, 3),
           disps=[(l, round(d, 2)) for l, d in disps],
           pol_cohort_mean=round(float(np.mean(pols)), 3),
           net_drift=round(float(np.hypot(*(uw[-1]-uw[0]))), 1))
if len(disps) > 1:
    ls = np.log([x[0] for x in disps])
    ds = np.log([max(x[1], 1e-9) for x in disps])
    out['alpha'] = round(float(np.polyfit(ls, ds, 1)[0]), 3)
print(json.dumps(out), flush=True)
print('movecohort done', flush=True)
