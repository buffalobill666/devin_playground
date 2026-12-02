"""snap.py — снимок разреженного мира для глазомера (c12-43)."""
import numpy as np
from PIL import Image

W = 192
R = 13.0
DT = 0.1
MU, SIG = 0.15, 0.03

yy, xx = np.mgrid[0:W, 0:W]
dk = np.sqrt(np.minimum(xx, W - xx) ** 2 +
             np.minimum(yy, W - yy) ** 2) / R
KER = np.exp(-((dk - 0.5) / 0.15) ** 2)
KER[dk > 1] = 0
KER /= KER.sum()
KF = np.fft.fft2(KER)


def step(a):
    u = np.real(np.fft.ifft2(np.fft.fft2(a) * KF))
    g = 2 * np.exp(-((u - MU) ** 2) / (2 * SIG ** 2)) - 1
    return np.clip(a + DT * g, 0, 1)


def tor_dist(p, q):
    d = np.abs(p - q) % W
    d = np.minimum(d, W - d)
    return np.sqrt((d ** 2).sum())


rng = np.random.RandomState(11)
centers_seed = []
while len(centers_seed) < 6:
    p = rng.uniform(R + 5, W - R - 5, 2)
    if all(tor_dist(p, q) > 3 * R for q in centers_seed):
        centers_seed.append(p)
a = np.zeros((W, W))
for cy, cx in centers_seed:
    blob = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 6 ** 2))
    a = np.clip(a + blob * rng.uniform(0.4, 1.0), 0, 1)

for t in range(751):
    a = step(a)
    if t in (250, 750):
        img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
        img = img.resize((576, 576), Image.NEAREST)
        img.save(f'sparse_{t:04d}.png')
        print(f't={t} mass {a.sum():.0f} cells>thr {(a > 0.4).sum()}',
              flush=True)
