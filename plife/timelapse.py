"""timelapse.py — персистентность клеток (c12-23).
Один прогон 900 шагов, кадры 300/600/900 — клетки должны
переживать перестройки, не только возникать. Счёт клеток
на каждом кадре: плотные компактные скопления."""
import numpy as np
from PIL import Image

N = 300
NSPECIES = 4
RMAX = 0.08
BETA = 0.3
DT = 0.001
HALFLIFE = 0.04
GAIN = 25.0
STEPS = 900
friction = 0.5 ** (DT / HALFLIFE)
COLORS = [(255, 170, 60), (90, 200, 255), (255, 90, 110), (140, 255, 140)]
W = 640


def render(pos, species, path):
    img = Image.new('RGB', (W, W), (12, 14, 20))
    px = img.load()
    xy = (pos * W).astype(int) % W
    for i in range(N):
        x, y = xy[i]
        c = COLORS[species[i]]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                px[(x + dx) % W, (y + dy) % W] = c
    img.save(path)


def count_cells(pos):
    """число плотных скоплений: union-find по 0.5*RMAX, размер 6+"""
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
    sizes = {}
    for i in range(N):
        sizes.setdefault(find(i), 0)
        sizes[find(i)] += 1
    return sum(1 for s in sizes.values() if s >= 6)


rng = np.random.RandomState(2006)
m = rng.uniform(-1, 1, (NSPECIES, NSPECIES))
rng2 = np.random.RandomState(77)
pos = rng2.rand(N, 2)
vel = np.zeros((N, 2))
species = rng2.randint(0, NSPECIES, N)
counts = []
for step in range(1, STEPS + 1):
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
    if step in (300, 600, 900):
        render(pos, species, f'cells_t{step}.png')
        counts.append((step, count_cells(pos)))
        print(f'step {step}: cells {counts[-1][1]}', flush=True)
print('timelapse done:', counts)
