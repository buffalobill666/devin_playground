"""verify_render.py — глаз против метрики (c12-20).
High-z против low-z: рендер финалов двух миров. Если high-z
не отличим глазом — метрика есть эксплойт #3."""
import numpy as np
from PIL import Image
import sys

N = 300
NSPECIES = 4
RMAX = 0.08
BETA = 0.3
DT = 0.001
HALFLIFE = 0.04
STEPS = 250
friction = 0.5 ** (DT / HALFLIFE)
COLORS = [(255, 170, 60), (90, 200, 255), (255, 90, 110), (140, 255, 140)]
W = 640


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


for matidx, tag in ((6, 'highz'), (29, 'lowz')):
    rng = np.random.RandomState(2000 + matidx)
    m = rng.uniform(-1, 1, (NSPECIES, NSPECIES))
    pos, species = run(m)
    render(pos, species, f'verify_{tag}.png')
    print(f'{tag} (mat{matidx}) rendered')
