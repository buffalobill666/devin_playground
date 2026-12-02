"""persist.py — проверка миграции: смещения ЦМ клетки в двух
последовательных окнах коррелируют только при баллистическом
движении; шум сопоставления и диффузия — нет. (c12-26)"""
import sys
sys.path.insert(0, '.')
import numpy as np
from mobile import mat6, simulate, components, com_on_torus, tordisp

base = mat6()
for tag, eps in [('ctrl', 0.0), ('fwd05', 0.5), ('fwd09', 0.9), ('back05', -0.5)]:
    m = base.copy()
    if eps:
        m[1, 0] += eps
        m[0, 1] -= eps
    pos, species, snaps = simulate(m, seed=77, steps=900, snapshots=(300, 600))
    p1, p2, p3 = snaps[300], snaps[600], pos
    coms = [[com_on_torus(p[c]) for c in components(p)] for p in (p1, p2, p3)]
    pairs = []
    for a in coms[0]:
        j = min(range(len(coms[1])), key=lambda j: tordisp(a, coms[1][j]))
        k = min(range(len(coms[2])), key=lambda k: tordisp(coms[1][j], coms[2][k]))
        pairs.append((tordisp(a, coms[1][j]), tordisp(coms[1][j], coms[2][k])))
    d1 = np.array([p[0] for p in pairs])
    d2 = np.array([p[1] for p in pairs])
    r = np.corrcoef(d1, d2)[0, 1] if len(d1) > 3 else float('nan')
    print(f'{tag}: cells={len(pairs)} d1 med={np.median(d1):.4f} '
          f'd2 med={np.median(d2):.4f} corr(d1,d2)={r:+.2f}', flush=True)
