"""muscan.py — скан (mu, sigma) на моём ядре: где режим жив (c12-33).
Канонические mu=0.15,sigma=0.016 умирают со ВСЕХ засевов —
параметры Lenia со-адаптированы с ядром; ищу живое окно честно."""
import numpy as np
from engine import KF, W, R, DT


def step(a, mu, sig):
    u = np.real(np.fft.ifft2(np.fft.fft2(a) * KF))
    g = 2 * np.exp(-((u - mu) ** 2) / (2 * sig ** 2)) - 1
    return np.clip(a + DT * g, 0, 1)


for mu in [0.15, 0.2, 0.25, 0.3, 0.35]:
    for sig in [0.016, 0.03, 0.05]:
        rng = np.random.RandomState(7)
        a = np.zeros((W, W))
        yy, xx = np.mgrid[0:W, 0:W]
        disc = ((xx - W / 2) ** 2 + (yy - W / 2) ** 2) < R ** 2
        a[disc] = rng.uniform(0, 1, disc.sum())
        for t in range(200):
            a = step(a, mu, sig)
        m, mx = a.sum(), a.max()
        print(f'mu {mu:.2f} sig {sig:.3f}: mass {m:7.1f} max {mx:.2f}',
              flush=True)
