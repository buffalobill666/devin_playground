"""bandhunt.py — охота за полосой Вичека (c12-74).

ПРЕДРЕГИСТРАЦИЯ. Урок серии края: переход ориентационного
порядка в (1.5, 2.2), НО мир всегда один комок (s1=1200):
сплочение wc=0.3 на всём r_int=3.0 склеивает даже газ.
Полоса не может существовать — нет среды ВНЕ стаи.

Дизайн: на крае перехода (eta=1.8) ослабить сплочение.
Сетка wc x r_att-прокси. Сигнатура полосы (все три обязаны):
  1. pol в (0.3, 0.7) — порядок ни глобальный ни нулевой
  2. доля крупнейшего кластера в (0.2, 0.7) — меньшинство мира
  3. кластер движется когерентно: MSD-экспонента > 1.3
Контроль: wc=0 (чистый Вичек) как нижняя грань сравнения.
Эксплойт-сторож: кластер сидящий на месте — не полоса,
проверка MSD обязательна, не опциональна.
"""
import numpy as np
from engine import CFG, run
import json

out = []
for wc in [0.3, 0.1, 0.05, 0.0]:
    cfg = dict(CFG)
    cfg['eta'] = 1.8
    cfg['wc'] = wc
    cfg['p_die'] = 0.0
    cfg['p_birth'] = 0.0
    frames, cm_path = run(cfg, seed=5)
    last = frames[-1] if frames else {}
    n_tot = last.get('nparts', 1200)
    frac = (last.get('s1', 0) or 0) / max(n_tot, 1)
    # MSD-экспонента по пути ЦМ крупнейшего кластера
    if len(cm_path) > 10:
        disp = []
        for lag in (5, 10, 20, 40):
            if len(cm_path) > lag:
                d = [np.hypot(*(cm_path[i+lag]-cm_path[i])) for i in range(0, len(cm_path)-lag, lag)]
                if d: disp.append((lag, np.mean(d)))
        if len(disp) > 1:
            ls = np.log([x[0] for x in disp]); ds = np.log([x[1] for x in disp])
            alpha = float(np.polyfit(ls, ds, 1)[0])
        else:
            alpha = float('nan')
    else:
        alpha = float('nan')
    rec = dict(wc=wc, pol=round(last.get('pol', 0), 3),
               frac=round(frac, 3), ncl=last.get('ncl'),
               alpha=round(alpha, 3))
    out.append(rec)
    print(json.dumps(rec), flush=True)

print('bandhunt done')
