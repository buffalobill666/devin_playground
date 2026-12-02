"""living.py — починка замороженного мира (c12-22).

Диагноз c12-20: смещение за прогон ~10% RMAX — мир не жил.
Починка: gain силы x25 + контроль смещения как ПЕРВОЙ метрики
(двигатель прежде морфологии). Разные сиды позиций — иначе
сравнение миров нечестно. Замер: displacement, потом глаз."""
import numpy as np
from PIL import Image

N = 300
NSPECIES = 4
RMAX = 0.08
BETA = 0.3
DT = 0.001
HALFLIFE = 0.04
GAIN = 25.0
STEPS = 600
friction = 0.5 ** (DT / HALFLIFE)
COLORS = [(255, 170, 60), (90, 200, 255), (255, 90, 110), (140, 255, 140)]
W = 640


def run(matrix, seed):
    rng = np.random.RandomState(seed)
    pos = rng.rand(N, 2)
    pos0 = pos.copy()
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
        acc = (f[..., None] * -unit).sum(1) * GAIN
        vel = vel * friction + acc * DT
        pos = (pos + vel * DT) % 1.0
    # смещение на торе
    dp = pos - pos0
    dp -= np.round(dp)
    disp = np.sqrt((dp ** 2).sum(-1)).mean()
    return pos, species, disp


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


# mat6 — бывший high-z — в живой динамике, иной сид позиций
rng = np.random.RandomState(2006)
m = rng.uniform(-1, 1, (NSPECIES, NSPECIES))
pos, species, disp = run(m, seed=77)
print(f'mat6 living: displacement {disp:.3f} (RMAX={RMAX})')
render(pos, species, 'living_mat6.png')
print('rendered living_mat6.png')
