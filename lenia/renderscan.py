"""renderscan.py — живые режимы на глаз: существо или разлив (c12-33)."""
import numpy as np
from engine import KF, W, R, DT, render, com


def step(a, mu, sig):
    u = np.real(np.fft.ifft2(np.fft.fft2(a) * KF))
    g = 2 * np.exp(-((u - mu) ** 2) / (2 * sig ** 2)) - 1
    return np.clip(a + DT * g, 0, 1)


for mu, sig in [(0.15, 0.03), (0.2, 0.03), (0.15, 0.05)]:
    rng = np.random.RandomState(7)
    a = np.zeros((W, W))
    yy, xx = np.mgrid[0:W, 0:W]
    disc = ((xx - W / 2) ** 2 + (yy - W / 2) ** 2) < R ** 2
    a[disc] = rng.uniform(0, 1, disc.sum())
    c = com(a)
    for t in range(300):
        a = step(a, mu, sig)
        if t == 150:
            c = com(a)
    cend = com(a)
    render(a, f'scan_mu{mu}_s{sig}.png')
    print(f'mu {mu} sig {sig}: mass {a.sum():.0f} '
          f'COM {cend[0]:.0f},{cend[1]:.0f} '
          f'(was {c[0]:.0f},{c[1]:.0f})', flush=True)
