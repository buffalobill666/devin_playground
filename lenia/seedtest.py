"""seedtest.py — канонический засев: шумовой диск радиуса ~R (c12-33).
Сплошная капля насыщает u; Чан сеет шумом — тварь самособирается."""
import numpy as np
from engine import KF, growth, W, R, DT, com, render


def step(a):
    u = np.real(np.fft.ifft2(np.fft.fft2(a) * KF))
    return np.clip(a + DT * growth(u), 0, 1)


for amp in [0.3, 0.4, 0.5, 0.6]:
    for s in [7, 23]:
        rng = np.random.RandomState(s)
        a = np.zeros((W, W))
        yy, xx = np.mgrid[0:W, 0:W]
        disc = ((xx - W / 2) ** 2 + (yy - W / 2) ** 2) < R ** 2
        a[disc] = rng.uniform(0, amp, disc.sum())
        masses = []
        for t in range(200):
            a = step(a)
            if t % 40 == 0:
                masses.append(round(float(a.sum()), 1))
        print('amp', amp, 'seed', s, 'masses', masses, flush=True)
