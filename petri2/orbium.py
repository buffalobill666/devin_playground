"""orbium.py — Леня: первая непрерывная тварь плейграунда.

Нить #4 завершена: после реакции-диффузии — Lenia. Параметры
Орбиума из скана c11-36 (CAX/Chakazul): R=13, T=10, рост
гауссов mu=0.15 sigma=0.015, кольцевое ядро beta=[1.0].

Минимальная честная реализация: numpy + FFT-свёртка (scipy не
нужен). Непрерывные пространство-время-состояние: существо не
состоит из клеток — оно есть градиентная устойчивость, mu бы
сказал: оно не занимает адресов, оно есть их непрерывное
перераспределение. Вопрос зонда: вырастет ли устойчивая тварь
из шумового засева на малом мире (128²) — и будет ли она
двигаться (locomotion — отличие Лени от статичных паттернов).
"""
import numpy as np
from PIL import Image

N = 128
R, T = 13, 10
MU, SIGMA = 0.15, 0.03  # зонд: 0.015 смертельна без точного засева

# кольцевое ядро: радиус R, колокол на дистанции R/2..R — beta=1
yy, xx = np.mgrid[0:N, 0:N]
cy = cx = N // 2
d = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
# непрерывное кольцо: пик на r = R*2/3 примерно, гауссово по радиусу
K = np.exp(-((d - R * 0.5) / (R * 0.15)) ** 2 / 2)
K[d > R] = 0.0
K /= K.sum()
Kf = np.fft.fft2(np.fft.fftshift(K))


def growth(U):
    return 2 * np.exp(-((U - MU) ** 2) / (2 * SIGMA ** 2)) - 1


def seed_world(rng):
    # классический засев: плотный диск размером с ядро — орбиум
    # самособирается из симметричного зародыша с разрывом симметрии
    A = np.zeros((N, N))
    x0, y0 = N // 2, N // 2
    for dy in range(-12, 13):
        for dx in range(-12, 13):
            dd = (dx * dx + dy * dy) ** 0.5
            if dd < 11:
                A[y0 + dy, x0 + dx] = max(0, 1 - dd / 12) *                     (0.8 + 0.2 * rng.rand())
    return A


rng = np.random.RandomState(11)
A = seed_world(rng)
frames = {}
STEPS = 600
marks = {50: 'o50', 200: 'o200', 600: 'o600'}
centers = []
for s in range(1, STEPS + 1):
    Af = np.fft.fft2(A)
    U = np.real(np.fft.ifft2(Af * Kf))
    A = np.clip(A + growth(U) / T, 0, 1)
    if s in marks:
        frames[marks[s]] = A.copy()
    if s % 100 == 0:
        # центр масс — для проверки locomotion
        mass = A.sum()
        if mass > 1e-9:
            cmy = (A * yy).sum() / mass
            cmx = (A * xx).sum() / mass
            centers.append((s, round(float(cmx), 1), round(float(cmy), 1)))


def render(Am, path):
    v = np.clip(Am, 0, 1)
    img = np.zeros((N, N, 3), dtype=np.uint8)
    img[..., 0] = (v ** 0.7 * 200).astype(np.uint8)
    img[..., 1] = (v ** 1.1 * 170 + v * 40).astype(np.uint8)
    img[..., 2] = (v ** 1.8 * 120 + 14).astype(np.uint8)
    Image.fromarray(img).resize((512, 512), Image.NEAREST).save(path)


for tag, Af in frames.items():
    render(Af, f'petri2/orbium-{tag}.png')
print('rendered:', sorted(frames))
print('масса финала:', round(float(A.sum()), 1),
      'живая доля:', round(float((A > 0.2).mean()), 4))
print('центры масс по времени:', centers)
