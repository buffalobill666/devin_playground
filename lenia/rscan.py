"""rscan.py — масштаб твари ~ R? (c12-33). Колечки 5-8 клеток,
канонический орбиум ~2R=26. Проверить: растёт ли существо с R."""
import numpy as np
from engine import W, RING_PEAK, RING_WIDTH, DT, render

MU, SIG = 0.15, 0.03


def kf_for(R):
    yy, xx = np.mgrid[0:W, 0:W]
    dx = np.minimum(xx, W - xx)
    dy = np.minimum(yy, W - yy)
    d = np.sqrt(dx ** 2 + dy ** 2) / R
    k = np.exp(-((d - RING_PEAK) / RING_WIDTH) ** 2)
    k[d > 1] = 0
    return np.fft.fft2(k / k.sum())


for R in [13, 18, 24]:
    KF = kf_for(R)
    rng = np.random.RandomState(7)
    a = np.zeros((W, W))
    yy, xx = np.mgrid[0:W, 0:W]
    disc = ((xx - W / 2) ** 2 + (yy - W / 2) ** 2) < R ** 2
    a[disc] = rng.uniform(0, 1, disc.sum())
    for t in range(300):
        u = np.real(np.fft.ifft2(np.fft.fft2(a) * KF))
        g = 2 * np.exp(-((u - MU) ** 2) / (2 * SIG ** 2)) - 1
        a = np.clip(a + DT * g, 0, 1)
    render(a, f'R{R}.png')
    print(f'R={R}: mass {a.sum():.0f}', flush=True)
