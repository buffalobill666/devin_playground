"""idlife.py — время жизни идентичности плотных ядер (c12-87).

ПРЕДРЕГИСТРАЦИЯ. Мера: когорта C0 = члены крупнейшего
плотного кластера в t0. Удержание R(k) = доля членов C0,
всё ещё в одном кластере через k снапшотов (1 снапшот = 5 шагов).
Полураспад T50 — первый k с R < 0.5.
Вердиктивная шкала: мир пересекается за ~11 снапшотов (56/v0).
  T50 << 11 — пена: индивидов нет, вопрос движения ill-posed
  T50 >= 11 — индивиды живут достаточно, чтобы быть объектами
Контроль: пермутированный состав — случайные N/5 частиц мира
меряются тем же удержанием; если когорта распадается не быстрее
случайной — метрика слепа, а мир тем более.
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
    idx = []
    for i in range(len(px)):
        dx = min_image(px - px[i], L)
        dy = min_image(py - py[i], L)
        if int(((dx*dx + dy*dy) <= r*r).sum()) - 1 >= gate:
            idx.append(i)
    return np.array(idx, dtype=int)

def largest_dense(px, py):
    dense = dense_gate(px, py, L, LINK, GATE)
    if len(dense) < MIN:
        return None, dense
    cl = label_clusters(px[dense], py[dense], L, LINK)
    cl = [c for c in cl if len(c[1]) >= MIN]
    if not cl:
        return None, dense
    best = max(cl, key=lambda c: len(c[1]))
    # члены best — индексы внутри dense-подмассива; переводим в мировые
    world_ids = set(dense[list(best[1])].tolist())
    return world_ids, dense

# когорта из t0=10 (мир устаканен), трек 40 снапшотов
t0 = 10
px0 = np.asarray(snaps[t0][0], dtype=float)
py0 = np.asarray(snaps[t0][1], dtype=float)
C0, _ = largest_dense(px0, py0)
if C0 is None:
    print('нет плотного кластера в t0 — вердикт: пены нет вовсе')
    raise SystemExit
n0 = len(C0)
print(json.dumps(dict(cohort=n0)), flush=True)

ret = []
for k in range(1, 41):
    px = np.asarray(snaps[t0+k][0], dtype=float)
    py = np.asarray(snaps[t0+k][1], dtype=float)
    dense = dense_gate(px, py, L, LINK, GATE)
    cl = label_clusters(px[dense], py[dense], L, LINK) if len(dense) >= MIN else []
    # наибольшее пересечение с C0 среди кластеров
    bestov = 0
    for c in cl:
        ids = set(dense[list(c[1])].tolist())
        bestov = max(bestov, len(C0 & ids))
    # вне кластеров члены не считаются удержанными
    ret.append(bestov / n0)

t50 = next((k for k, r in enumerate(ret, 1) if r < 0.5), None)
print(json.dumps(dict(retention=[round(r, 2) for r in ret[:20]],
                      t50_snaps=t50,
                      crossing=11)), flush=True)

# контроль: случайная когорта того же размера
rng = np.random.default_rng(0)
Crand = set(rng.choice(len(px0), n0, replace=False).tolist())
retr = []
for k in range(1, 21):
    px = np.asarray(snaps[t0+k][0], dtype=float)
    py = np.asarray(snaps[t0+k][1], dtype=float)
    dense = dense_gate(px, py, L, LINK, GATE)
    cl = label_clusters(px[dense], py[dense], L, LINK) if len(dense) >= MIN else []
    bestov = 0
    for c in cl:
        ids = set(dense[list(c[1])].tolist())
        bestov = max(bestov, len(Crand & ids))
    retr.append(bestov / n0)
print(json.dumps(dict(control_retention=[round(r, 2) for r in retr[:12]])), flush=True)
print('idlife done', flush=True)
