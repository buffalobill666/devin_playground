"""masshunt.py — массовая охота: 30 матриц, z-скор ассортативности
как ранг (c12-18). Инструмент из c12-15, теперь ранжирует добычу.
Плюс ветка конструирования: 6 матриц с гоночным циклом 0>1>2>3>0
против 24 случайных — проверка гипотезы, что асимметрия-цикл
есть мясо структуры. Чекпоинты в masshunt.csv."""
import numpy as np
import csv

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


def zscore(pos, species):
    d = pos[:, None, :] - pos[None, :, :]
    d -= np.round(d)
    dist = np.sqrt((d ** 2).sum(-1))
    linked = (dist < RMAX * 0.5) & (dist > 0)

    def adj(sp):
        m = np.zeros((NSPECIES, NSPECIES))
        ii, jj = np.where(linked)
        for a, b in zip(ii, jj):
            m[sp[a], sp[b]] += 1
        return m / max(m.sum(), 1)

    def dev(m):
        return np.abs(m - 1.0 / 16).sum()

    obs = dev(adj(species))
    rng = np.random.RandomState(0)
    nulls = []
    for _ in range(200):
        nulls.append(dev(adj(rng.permutation(species))))
    nulls = np.array(nulls)
    return (obs - nulls.mean()) / (nulls.std() + 1e-12)


def chase_matrix(rng, strength=0.8):
    m = rng.uniform(-0.4, 0.4, (NSPECIES, NSPECIES))
    for i in range(NSPECIES):
        j = (i + 1) % NSPECIES
        m[i, j] = strength       # i любит следующего
        m[j, i] = -strength * 0.8  # следующий боится i
    return m


rows = []
for k in range(30):
    rng = np.random.RandomState(2000 + k)
    if k < 6:
        m = chase_matrix(rng)
        kind = 'chase'
    else:
        m = rng.uniform(-1, 1, (NSPECIES, NSPECIES))
        kind = 'random'
    pos, species = run(m)
    z = zscore(pos, species)
    rows.append((k, kind, round(float(z), 2)))
    print(f'{kind}{k}: z {z:+.2f}', flush=True)
    with open('masshunt.csv', 'w', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['mat', 'kind', 'z'])
        w.writerows(rows)

zs_r = [r[2] for r in rows if r[1] == 'random']
zs_c = [r[2] for r in rows if r[1] == 'chase']
print(f'RESULT: random mean z {sum(zs_r)/len(zs_r):+.2f}  '
      f'chase mean z {sum(zs_c)/len(zs_c):+.2f}  '
      f'max z {max(zs_r):+.2f}')
