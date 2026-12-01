"""orbium_probe.py — зонд жизнеспособности Лени.

Первый орбиум умер дважды: полоса роста mu±sigma узка, шумовой
и дисковый засев дают U вне её. Вопрос зонда: при каких
(амплитуда засева, sigma) мир живёт 300 шагов? Маленькая сетка
сканирования — это и есть честная цена поиска первой твари.
"""
import numpy as np

N = 128
R = 13
yy, xx = np.mgrid[0:N, 0:N]
d = np.sqrt((yy - N // 2) ** 2 + (xx - N // 2) ** 2)
K = np.exp(-((d - R * 0.5) / (R * 0.15)) ** 2 / 2)
K[d > R] = 0.0
K /= K.sum()
Kf = np.fft.fft2(np.fft.fftshift(K))
MU = 0.15


def trial(amp, sigma, T=10, steps=300, seed=11):
    rng = np.random.RandomState(seed)
    A = np.zeros((N, N))
    x0 = y0 = N // 2
    for dy in range(-12, 13):
        for dx in range(-12, 13):
            dd = (dx * dx + dy * dy) ** 0.5
            if dd < 11:
                A[y0 + dy, x0 + dx] = amp * max(0, 1 - dd / 12) * \
                    (0.8 + 0.2 * rng.rand())
    for s in range(steps):
        U = np.real(np.fft.ifft2(np.fft.fft2(A) * Kf))
        G = 2 * np.exp(-((U - MU) ** 2) / (2 * sigma ** 2)) - 1
        A = np.clip(A + G / T, 0, 1)
    return float(A.sum()), float((A > 0.2).mean())


print('amp | sigma | масса | живая доля')
for amp in (0.3, 0.5, 0.8, 1.0):
    for sigma in (0.015, 0.03, 0.05):
        m, frac = trial(amp, sigma)
        print(f'{amp} | {sigma} | {m:.0f} | {frac:.4f}')
