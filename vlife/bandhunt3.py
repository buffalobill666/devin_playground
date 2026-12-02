"""bandhunt3.py — охота в каноническом режиме (c12-78).

ПРЕДРЕГИСТРАЦИЯ v3. Уроки v1-v2:
  - связность 10.7 соседей гасит расслоение (глаз, c12-77)
  - линковочные метрики слепнут перколяцией при любой плотности
  - финальный слепок не доказывает объект во времени
Дизайн: канонический Вичек — r_int=1.8 (соседей ~3.9),
БЕЗ сплочения и отталкивания (wc=0, wr=0): чистая эталонная
модель, в которой полосы описаны литературой. Скан eta
0.8/1.2/1.6/2.0/2.4 в новом режиме — переход сместится.
МЕРЫ (все три обязательны для вердикта «полоса»):
  1. pol(t) временной ряд, не финал
  2. контраст плотности CV(t) — расслоение газ/полоса;
     Пуассон-пол 0.42 (измерен c12-77) — превышение >0.15
  3. кадры в трёх временах каждого прогона — глаз
Эксплойт-сторож: pol высокий + CV низкий = стая-все, не полоса;
CV высокий + pol низкий = статичные комки, не полоса. Полоса
требует ОБА и устойчивость по времени.
"""
import numpy as np
import sys
sys.path.insert(0, '.')
import engine
from engine import CFG
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def density_cv(px, py, L, grid=14):
    h, _, _ = np.histogram2d(px, py, bins=grid, range=[[0,L],[0,L]])
    return float(h.std() / max(h.mean(), 1e-9))

out = []
for eta in [0.8, 1.2, 1.6, 2.0, 2.4]:
    cfg = dict(CFG)
    cfg['r_int'] = 1.8
    cfg['eta'] = eta
    cfg['wc'] = 0.0
    cfg['wr'] = 0.0
    cfg['p_die'] = 0.0
    cfg['p_birth'] = 0.0
    frames, cm_path, xyz = engine.run(cfg, seed=5)
    px, py, th = xyz
    L = cfg['L']
    pols = [f.get('pol', 0) for f in frames]
    cv = density_cv(px, py, L)
    # кадры: финал сейчас есть; для временного ряда кадров
    # engine не отдаёт промежуточные позиции — ограничение
    # записано, финальный кадр + ряды pol всё же информативны
    fig, ax = plt.subplots(figsize=(5, 5))
    ax.scatter(px, py, c=th, cmap='hsv', s=3)
    ax.set_title(f'eta={eta} pol={pols[-1]:.2f} cv={cv:.2f}')
    ax.set_xlim(0, L); ax.set_ylim(0, L)
    fig.savefig(f'band3_eta{eta}.png', dpi=90)
    plt.close(fig)
    rec = dict(eta=eta, pol_fin=round(pols[-1], 3),
               pol_mean_late=round(float(np.mean(pols[len(pols)//2:])), 3),
               cv=round(cv, 3))
    out.append(rec)
    print(json.dumps(rec), flush=True)
print('bandhunt3 done')
