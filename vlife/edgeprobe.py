"""edgeprobe.py — где край перехода (c12-70).

Знание скана: полосы живут в коэкзистенции у order-disorder
перехода. Найти адрес края: sweep eta, параметр порядка
P = |sum e^{i th}| / N на поздних шагах. Край — где P падает
с 0.8+ к 0.2-. Смертность выключена: чистая физика движения.
"""
import numpy as np
from engine import CFG, run
import json

out = []
for eta in [0.1, 0.3, 0.6, 1.0, 1.5, 2.2, 3.0]:
    cfg = dict(CFG)
    cfg['eta'] = eta
    cfg['p_die'] = 0.0
    cfg['p_birth'] = 0.0
    frames, path, _xyz = run(cfg, seed=5)
    # поляризация по последнему фрейму частиц — engine отдаёт
    # frames со статами; берём из них если есть, иначе оценим грубо
    last = frames[-1] if frames else {}
    rec = dict(eta=eta, ncl=last.get('ncl'), s1=last.get('s1'), pol=last.get('pol'))
    out.append(rec)
    print(json.dumps(rec), flush=True)
print('edgeprobe done')
