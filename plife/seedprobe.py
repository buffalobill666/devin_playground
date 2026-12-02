"""seedprobe.py — воспроизводимость клеток по сидам (c12-32).
mat6, gain x25, 600 шагов, ТРИ сида позиций. Мерка глазам:
число клеток (union-find 0.5*RMAX, размер 6+) и доля синих
внутри клеток (ядро есть или нет). Глаз потом."""
import numpy as np

N = 300
NSPECIES = 4
RMAX = 0.08
BETA = 0.3
DT = 0.001
HALFLIFE = 0.04
GAIN = 25.0
STEPS = 600
friction = 0.5 ** (DT / HALFLIFE)


def run(m, seed):
    rng = np.random.RandomState(seed)
    pos = rng.rand(N, 2)
    vel = np.zeros((N, 2))
    species = rng.randint(0, NSPECIES, N)
    for step in range(STEPS):
        d = pos[:, None, :] - pos[None, :, :]
        d -= np.round(d)
        dist = np.sqrt((d ** 2).sum(-1)) + 1e-9
        r = dist / RMAX
        a = m[species[:, None], species[None, :]]
        f = np.zeros_like(r)
        core = r < BETA
        f[core] = r[core] / BETA - 1
        mid = (r >= BETA) & (r < 1)
        f[mid] = a[mid] * (1 - np.abs(2 * r[mid] - 1 - BETA) / (1 - BETA))
        unit = d / dist[..., None]
        acc = (f[..., None] * -unit).sum(1) * GAIN
        vel = vel * friction + acc * DT
        pos = (pos + vel * DT) % 1.0
    return pos, species


def assay(pos, species):
    d = pos[:, None, :] - pos[None, :, :]
    d -= np.round(d)
    dist = np.sqrt((d ** 2).sum(-1))
    linked = (dist < RMAX * 0.5) & (dist > 0)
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
    members = {}
    for i in range(N):
        members.setdefault(find(i), []).append(i)
    cells = [v for v in members.values() if len(v) >= 6]
    ncells = len(cells)
    # доля синих (species 1) внутри клеток против фона
    if ncells:
        incells = [i for c in cells for i in c]
        bluein = np.mean([species[i] == 1 for i in incells])
    else:
        bluein = 0.0
    blueall = np.mean(species == 1)
    return ncells, bluein, blueall


rng = np.random.RandomState(2006)
m = rng.uniform(-1, 1, (NSPECIES, NSPECIES))
for seed in (77, 101, 202):
    pos, species = run(m, seed)
    nc, bi, ba = assay(pos, species)
    print(f'seed {seed}: cells {nc}, blue-in-cells {bi:.2f} vs base {ba:.2f}',
          flush=True)
