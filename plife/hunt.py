"""hunt.py — охота за матрицами: reroll как метод (c12-14).

Дискриминатор — не глаз, а спектр кластеров:
  medium_frac — доля частиц в кластерах размера 3..40
                (не одиночки-суп и не один тотальный сгусток)
  alive       — mean|v| в конце (затухло = мёртвый ком)
  score       = medium_frac * min(alive / 0.01, 1)
Кластеризация: union-find по связям dist < RMAX.
Каждая матрица: 300 частиц, 350 шагов. Чекпоинты в hunt.csv.
"""
import numpy as np
import csv, sys

N = 300
NSPECIES = 4
RMAX = 0.08
BETA = 0.3
DT = 0.001
HALFLIFE = 0.04
STEPS = 250
friction = 0.5 ** (DT / HALFLIFE)


def run(matrix, seed):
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

    # кластерный спектр
    d = pos[:, None, :] - pos[None, :, :]
    d -= np.round(d)
    dist = np.sqrt((d ** 2).sum(-1))
    linked = (dist < RMAX * 0.5) & (dist > 0)  # зона связывания, не взаимодействия
    parent = list(range(N))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i in range(N):
        for j in np.where(linked[i])[0]:
            pi, pj = find(i), find(int(j))
            if pi != pj:
                parent[pi] = pj
    sizes = {}
    for i in range(N):
        sizes.setdefault(find(i), 0)
        sizes[find(i)] += 1
    sz = sorted(sizes.values(), reverse=True)
    medium = sum(s for s in sz if 3 <= s <= 40) / N
    single = sum(1 for s in sz if s == 1) / N
    alive = float(np.sqrt((vel ** 2).sum(-1)).mean())
    return medium, alive, sz, single


def main():
    nmat = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    rows = []
    for k in range(nmat):
        rng = np.random.RandomState(1000 + k)
        m = rng.uniform(-1, 1, (NSPECIES, NSPECIES))
        medium, alive, sz, single = run(m, seed=42)
        score = medium * min(alive / 0.01, 1.0)
        rows.append((k, round(score, 3), round(medium, 3),
                     round(alive, 4), round(single, 2), sz[:5]))
        print(f'mat{k}: score {score:.3f} medium {medium:.2f} '
              f'alive {alive:.4f} single {single:.2f} top {sz[:5]}', flush=True)
        with open('hunt.csv', 'w', newline='') as fh:
            w = csv.writer(fh)
            w.writerow(['mat', 'score', 'medium', 'alive', 'single', 'top5'])
            w.writerows(rows)


if __name__ == '__main__':
    main()
