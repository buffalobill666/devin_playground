"""flocktrack.py — движутся ли стаи? (c12-82)

ПРЕДРЕГИСТРАЦИЯ. Кадр eta=1.2 показал зоологию: плотные
локально-когерентные стаи в разреженном газе. Вопрос кадр
не решает: объект или конденсат? Тест — ряд кадров (snap_path)
и трекинг по пересечению состава.

Меры по стае (крупнейшая, минимум 30 частиц):
  - alpha MSD центра масс: > 1.3 — ползёт, ~0 — сидит
  - доля жизни трека: сколько снапшотов стая узнаётся
  - скорость ЦМ в единицах v0 частицы: 1.0 — идеальный полёт
Сторож: ЦМ в торе разворачивается через min_image (уже есть).
Контроль: тот же трекинг на случайном газе должен дать
нетрекаемые «кластеры» — если газ тоже даёт длинные треки,
трекер слеп.
"""
import numpy as np
import sys
sys.path.insert(0, '.')
import engine
from engine import CFG, label_clusters, min_image
import json

cfg = dict(CFG)
cfg['r_int'] = 1.8
cfg['eta'] = 1.2
cfg['wc'] = 0.0
cfg['wr'] = 0.0
cfg['p_die'] = 0.0
cfg['p_birth'] = 0.0
cfg['snap_path'] = 'flock_snaps.npz'
cfg['verbose'] = True

import os
if os.path.exists('flock_snaps.npz'):
    print('npz есть — прогон пропущен', flush=True)
else:
    print('run started', flush=True)
    engine.run(cfg, seed=5)
print('run done, tracking', flush=True)

z = np.load('flock_snaps.npz', allow_pickle=True)
snaps = z['snaps']
L = cfg['L']
LINK = 1.2
MIN = 30

# трек крупнейшей стаи через снапшоты
prev = None
track = []
alive = 0
for s in snaps:
    px = np.asarray(s[0], dtype=float)
    py = np.asarray(s[1], dtype=float)
    th = np.asarray(s[2], dtype=float)
    cl = label_clusters(px, py, L, LINK)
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
    cmx, cmy = engine.cluster_cm(px, py, best[1], L)
    track.append((cmx, cmy, len(best[1])))
    prev = best
    alive += 1

# MSD по треку с развёрткой тора
pts = [t for t in track if t]
print(json.dumps(dict(snaps=len(snaps), alive=alive,
                      sizes=[t[2] for t in pts[:8]])), flush=True)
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
    if len(disps) > 1:
        ls = np.log([x[0] for x in disps])
        ds = np.log([max(x[1], 1e-9) for x in disps])
        alpha = float(np.polyfit(ls, ds, 1)[0])
        # средняя скорость ЦМ за снапшот в единицах v0*5 шагов
        steps = [np.hypot(*(uw[i+1]-uw[i])) for i in range(len(uw)-1)]
        vfrac = float(np.mean(steps) / (cfg['v0'] * 5))
        print(json.dumps(dict(alpha=round(alpha, 3),
                              vfrac=round(vfrac, 3),
                              disps=[(l, round(d, 2)) for l, d in disps])), flush=True)
print('flocktrack done', flush=True)
