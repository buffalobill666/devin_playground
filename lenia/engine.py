"""engine.py — Lenia: непрерывный клеточный автомат, орбиум (c12-33).

Нить открыта с цикла 11, ни разу не стартовала. Lenia —
дискретный предел плавного CA: поле A в [0,1], свёртка с
кольцевым ядром, рост = гауссиан по локальной сумме.
Орбиум (Orbium unica, Chan 2019) — каноническая тварь:
кольцо с ядром, устойчиво и, в отличие от клеток plife,
ДВИЖЕТСЯ — полярность здесь в самой физике роста, не в
внешней асимметрии. Прямая проверка вывода c12-30 в другом
субстрате: там диполь сокращался равновесием, тут нет
равновесия — есть реактивное поле.

Параметры канонического орбиума (Chan 2019 / публичные
реплики): R=13, T=10, mu=0.15, sigma=0.016, ядро — одно
кольцо с пиком на 0.5R, ширина 0.15R. dt=1/T.

Предсказания до прогона:
  P1. Засев-капля сходится к устойчивой морфологии: масса
      стабилизируется (не 0 и не насыщение) после транзиента.
  P2. Анатомия орбиума: кольцо с внутренним ядром — глазом.
  P3. Орбиум ползёт: ЦМ смещается на расстояние >= R за
      200+ шагов — мотильность, отказанная plife, даётся
      самой физикой.
"""
import numpy as np
from PIL import Image

W = 128
R = 13.0
T = 10
DT = 1.0 / T
MU = 0.15
SIGMA = 0.016
RING_PEAK = 0.5
RING_WIDTH = 0.15
STEPS = 400
SNAP_EVERY = 50


def make_kernel():
    """кольцевое ядро прямо на сетке WxW, центр в индексе (0,0)
    с оборачиванием — fft2 даёт правильную свёртку без сдвигов"""
    yy, xx = np.mgrid[0:W, 0:W]
    dx = np.minimum(xx, W - xx)
    dy = np.minimum(yy, W - yy)
    d = np.sqrt(dx ** 2 + dy ** 2) / R           # в единицах R
    k = np.exp(-((d - RING_PEAK) / RING_WIDTH) ** 2)
    k[d > 1] = 0
    return k / k.sum()


KERNEL = make_kernel()
KF = np.fft.fft2(KERNEL)


def growth(u):
    return 2 * np.exp(-((u - MU) ** 2) / (2 * SIGMA ** 2)) - 1


def step(a):
    u = np.real(np.fft.ifft2(np.fft.fft2(a) * KF))
    return np.clip(a + DT * growth(u), 0, 1)


def seed_blob(rng, cx=W // 2, cy=W // 2, rad=6):
    a = np.zeros((W, W))
    yy, xx = np.mgrid[0:W, 0:W]
    r2 = (xx - cx) ** 2 + (yy - cy) ** 2
    a = np.exp(-r2 / (2 * rad ** 2)) * rng.uniform(0.5, 1.0, (W, W))
    return np.clip(a, 0, 1)


def com(a):
    tot = a.sum()
    if tot < 1e-9:
        return np.array([np.nan, np.nan])
    yy, xx = np.mgrid[0:W, 0:W]
    ang = np.array([(xx * a).sum() / tot, (yy * a).sum() / tot]) / W * 2 * np.pi
    z = np.exp(1j * ang)
    return np.angle(z) / (2 * np.pi) * W % W


def render(a, path):
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    img = img.resize((512, 512), Image.NEAREST)
    img.save(path)


def main():
    rng = np.random.RandomState(7)
    a = seed_blob(rng)
    c0 = com(a)
    traj = [c0]
    for s in range(1, STEPS + 1):
        a = step(a)
        if s % SNAP_EVERY == 0:
            render(a, f'orbium_{s:04d}.png')
            traj.append(com(a))
            print(f'step {s}: mass {a.sum():.1f} max {a.max():.2f} '
                  f'COM {traj[-1][0]:.0f},{traj[-1][1]:.0f}', flush=True)
    traj = np.array(traj)
    dp = traj - traj[0]
    dp -= np.round(dp / W) * W
    dist = np.sqrt((dp ** 2).sum(1))
    print(f'mass final {a.sum():.1f} | COM drift max {dist.max():.1f} '
          f'cells (R={R})')


if __name__ == '__main__':
    main()
