"""isolate.py — один орбиум в пустом мире (c12-33).
Колония колечек жива при mu=0.15 sig=0.03; вырезать одну
тварь и проверить персистентность + мотильность соло."""
import numpy as np
from engine import KF, W, R, DT, render, com

MU, SIG = 0.15, 0.03


def step(a):
    u = np.real(np.fft.ifft2(np.fft.fft2(a) * KF))
    g = 2 * np.exp(-((u - MU) ** 2) / (2 * SIG ** 2)) - 1
    return np.clip(a + DT * g, 0, 1)


# колония из renderscan, та же сидовая история
rng = np.random.RandomState(7)
a = np.zeros((W, W))
yy, xx = np.mgrid[0:W, 0:W]
disc = ((xx - W / 2) ** 2 + (yy - W / 2) ** 2) < R ** 2
a[disc] = rng.uniform(0, 1, disc.sum())
for t in range(300):
    a = step(a)

# вырезать патч 32x32 вокруг самой яркой точки, в центр нового мира
iy, ix = np.unravel_index(np.argmax(a), a.shape)
patch = np.roll(np.roll(a, W // 2 - iy, 0), W // 2 - ix, 1)
solo = np.zeros((W, W))
h = 16
solo[W // 2 - h:W // 2 + h, W // 2 - h:W // 2 + h] = \
    patch[W // 2 - h:W // 2 + h, W // 2 - h:W // 2 + h]
render(solo, 'solo_seed.png')

traj = []
for t in range(1, 301):
    solo = step(solo)
    if t % 30 == 0:
        c = com(solo)
        traj.append(c)
        render(solo, f'solo_{t:04d}.png')
        print(f't {t}: mass {solo.sum():.1f} COM {c[0]:.0f},{c[1]:.0f}',
              flush=True)
traj = np.array(traj)
dp = traj - traj[0]
dp -= np.round(dp / W) * W
print('COM drift cells:', np.round(np.sqrt((dp ** 2).sum(1)), 1))
