"""assort.py — метрика со встроенным null (c12-15).

Гипотеза: в живой структуре видовое соседство неслучайно
(ядро/оболочка, гоночные пары); в супе — случайно.
Метрика: матрица смежности видов среди тесных соседей (<0.5 RMAX).
Null: перестановка меток видов на ТЕХ ЖЕ позициях (x500).
z-score отклонения от равномерного — не требует внешнего контроля:
null встроен в конструкцию. Плюс внешний null — чистый суп.
"""
import numpy as np

N = 300
NSPECIES = 4
RMAX = 0.08
BETA = 0.3
DT = 0.001
HALFLIFE = 0.04
STEPS = 250
friction = 0.5 ** (DT / HALFLIFE)


def run(matrix, seed=42):
    rng = np.random.RandomState(seed)
    pos = rng.rand(N, 2)
    vel = np.zeros((N, 2))
    species = rng.randint(0, NSPECIES, N)
    for step in range(STEPS):
        d = pos[:, None, :] - pos[None, :, :]
        d -= np.round(d)
        dist = np.sqrt((d ** 2).sum(-1)) + 1e-9
        r = dist / RMAX
        a = matrix[species[:, None], species[None, :]]
        f = np.zeros_like(r)
        core = r < BETA
        f[core] = r[core] / BETA - 1
        mid = (r >= BETA) & (r < 1)
        f[mid] = a[mid] * (1 - np.abs(2 * r[mid] - 1 - BETA) / (1 - BETA))
        unit = d / dist[..., None]
        acc = (f[..., None] * -unit).sum(1)
        vel = vel * friction + acc * DT
        pos = (pos + vel * DT) % 1.0
    return pos, species


def adjacency(pos, species):
    """матрица смежности видов среди тесных соседей"""
    d = pos[:, None, :] - pos[None, :, :]
    d -= np.round(d)
    dist = np.sqrt((d ** 2).sum(-1))
    linked = (dist < RMAX * 0.5) & (dist > 0)
    adj = np.zeros((NSPECIES, NSPECIES))
    for i in range(N):
        for j in np.where(linked[i])[0]:
            adj[species[i], species[int(j)]] += 1
    return adj / max(adj.sum(), 1)


def deviance(adj):
    """L1-отклонение от равномерной смежности"""
    return np.abs(adj - 1.0 / (NSPECIES * NSPECIES)).sum()


def assay(pos, species, label):
    adj = adjacency(pos, species)
    obs = deviance(adj)
    rng = np.random.RandomState(0)
    nulls = []
    for _ in range(500):
        perm = rng.permutation(species)
        nulls.append(deviance(adjacency(pos, perm)))
    nulls = np.array(nulls)
    z = (obs - nulls.mean()) / (nulls.std() + 1e-12)
    print(f'{label}: obs {obs:.3f}  null {nulls.mean():.3f}±{nulls.std():.3f}  z {z:+.1f}')
    return z


if __name__ == '__main__':
    rng = np.random.RandomState(1003)  # mat3 — лучший скор прошлого прогона
    m = rng.uniform(-1, 1, (NSPECIES, NSPECIES))
    pos, species = run(m)
    assay(pos, species, 'sim-mat3')
    # внешний null: чистый суп, те же метки видов
    rng2 = np.random.RandomState(42)
    soup = rng2.rand(N, 2)
    assay(soup, species, 'null-soup ')
