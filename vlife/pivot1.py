"""pivot1.py — две ставки поворота одним пайплайном (c12-88).

ПРЕДРЕГИСТРАЦИЯ. Вердикт c12-87: T50=3 при eta=1.2 чистом —
пена. Ставки:
  A: eta=1.0 канонический чистый — шире зазор комки/пена
  B: eta=1.2 + wc=0.05 — целостность ядра при малой связности
Критерий (записан до чисел): ставка выиграла, если T50 >= 8
снапшотов при удержании старта >= 1.5x контроля. Обе — если
обе. Ни одна — откат и пересборка гипотезы.
Контроль случайной когорты — внутри, как в idlife.
"""
import numpy as np
import sys
sys.path.insert(0, '.')
import engine
from engine import CFG, label_clusters, min_image
import json

L = 56.0
LINK = 1.2
GATE = 4
MIN = 30

def dense_gate(px, py, r, gate):
    idx = []
    for i in range(len(px)):
        dx = min_image(px - px[i], L)
        dy = min_image(py - py[i], L)
        if int(((dx*dx + dy*dy) <= r*r).sum()) - 1 >= gate:
            idx.append(i)
    return np.array(idx, dtype=int)

def measure_lifetime(snaps, tag):
    t0 = 10
    px0 = np.asarray(snaps[t0][0], dtype=float)
    py0 = np.asarray(snaps[t0][1], dtype=float)
    dense0 = dense_gate(px0, py0, LINK, GATE)
    if len(dense0) < MIN:
        print(json.dumps(dict(tag=tag, verdict='no dense core')))
        return
    cl = label_clusters(px0[dense0], py0[dense0], L, LINK)
    cl = [c for c in cl if len(c[1]) >= MIN]
    if not cl:
        print(json.dumps(dict(tag=tag, verdict='no clusters')))
        return
    best = max(cl, key=lambda c: len(c[1]))
    C0 = set(dense0[list(best[1])].tolist())
    n0 = len(C0)
    ret = []
    for k in range(1, 31):
        px = np.asarray(snaps[t0+k][0], dtype=float)
        py = np.asarray(snaps[t0+k][1], dtype=float)
        dense = dense_gate(px, py, LINK, GATE)
        if len(dense) < MIN:
            ret.append(0.0)
            continue
        cls = label_clusters(px[dense], py[dense], L, LINK)
        bestov = 0
        for c in cls:
            ids = set(dense[list(c[1])].tolist())
            bestov = max(bestov, len(C0 & ids))
        ret.append(bestov / n0)
    t50 = next((k for k, r in enumerate(ret, 1) if r < 0.5), 30)
    # контроль
    rng = np.random.default_rng(0)
    Crand = set(rng.choice(len(px0), min(n0, len(px0)), replace=False).tolist())
    retr = []
    for k in range(1, 13):
        px = np.asarray(snaps[t0+k][0], dtype=float)
        py = np.asarray(snaps[t0+k][1], dtype=float)
        dense = dense_gate(px, py, LINK, GATE)
        cls = label_clusters(px[dense], py[dense], L, LINK) if len(dense) >= MIN else []
        bestov = 0
        for c in cls:
            ids = set(dense[list(c[1])].tolist())
            bestov = max(bestov, len(Crand & ids))
        retr.append(bestov / n0)
    print(json.dumps(dict(tag=tag, cohort=n0, t50=t50,
                          ret=[round(r, 2) for r in ret[:12]],
                          ctrl=[round(r, 2) for r in retr[:6]])), flush=True)

for tag, eta, wc in [('A_eta1.0', 1.0, 0.0), ('B_eta1.2wc05', 1.2, 0.05)]:
    cfg = dict(CFG)
    cfg['r_int'] = 1.8
    cfg['eta'] = eta
    cfg['wc'] = wc
    cfg['wr'] = 0.0
    cfg['p_die'] = 0.0
    cfg['p_birth'] = 0.0
    cfg['snap_path'] = f'pivot_{tag}.npz'
    print(f'run {tag}', flush=True)
    engine.run(cfg, seed=5)
    print(f'analyze {tag}', flush=True)
    z = np.load(f'pivot_{tag}.npz', allow_pickle=True)
    measure_lifetime(z['snaps'], tag)
print('pivot1 done', flush=True)
