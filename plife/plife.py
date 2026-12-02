"""plife.py — первый зонд particle life (скан c12-13).

Мир: тор 1x1, 4 вида, 400 частиц. Сила пары по нормированной
дистанции r: r<beta — всегда отталкивание (ядро против коллапса),
beta<=r<1 — матрица решает (пик посередине, ноль на концах).
Асимметрия матрицы ломает третий закон — движение из ничего.
Замер: морфологии на 100/300/600 шагах, картинки в frames/.
"""
import numpy as np
from PIL import Image

W = 640
N = 400
NSPECIES = 4
RMAX = 0.08
BETA = 0.3
DT = 0.001
HALFLIFE = 0.04
STEPS = 600
SEED = 7

rng = np.random.RandomState(SEED)
pos = rng.rand(N, 2)
vel = np.zeros((N, 2))
species = rng.randint(0, NSPECIES, N)
matrix = rng.uniform(-1, 1, (NSPECIES, NSPECIES))
# усилим асимметрию: гарантированные гонки
matrix[0, 1], matrix[1, 0] = 0.9, -0.7   # 0 любит 1, 1 боится 0
matrix[1, 2], matrix[2, 1] = 0.8, -0.6   # 1 любит 2, 2 боится 1

COLORS = [(255, 170, 60), (90, 200, 255), (255, 90, 110), (140, 255, 140)]


def forces(pos):
    d = pos[:, None, :] - pos[None, :, :]
    d -= np.round(d)  # тор
    dist = np.sqrt((d ** 2).sum(-1)) + 1e-9
    r = dist / RMAX
    a = matrix[species[:, None], species[None, :]]
    f = np.zeros_like(r)
    core = r < BETA
    f[core] = r[core] / BETA - 1
    mid = (r >= BETA) & (r < 1)
    f[mid] = a[mid] * (1 - np.abs(2 * r[mid] - 1 - BETA) / (1 - BETA))
    unit = d / dist[..., None]
    # знак: положительная сила — притяжение (к соседу) —
    # d направлен ОТ соседа К частице, значит отталкивание по +d
    return (f[..., None] * -unit).sum(1)


def render(pos, path):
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


import os
os.makedirs('frames', exist_ok=True)
friction = 0.5 ** (DT / HALFLIFE)
snap = {}
for step in range(1, STEPS + 1):
    acc = forces(pos)
    vel = vel * friction + acc * DT
    pos = (pos + vel * DT) % 1.0
    if step in (100, 300, 600):
        snap[step] = pos.copy()
        render(pos, f'frames/plife-s{step}.png')

# морфометрика: средняя скорость и кластерность (число ближних соседей)
v_mean = np.sqrt((vel ** 2).sum(-1)).mean()
d = pos[:, None, :] - pos[None, :, :]
d -= np.round(d)
dist = np.sqrt((d ** 2).sum(-1))
neigh = ((dist < RMAX) & (dist > 0)).sum(1).mean()
print(f'steps {STEPS}  mean|v| {v_mean:.4f}  neighbors/particle {neigh:.1f}  matrix-asym ok')
