"""gsmap.py — карта режимов Gray-Scott: морфология как функция (F, k).

Продолжение нити #4. Классический объект исследования: сетка
параметров — как меняется мир от пятен к лабиринтам к хаосу.
3x3 режима на одном полотне. Малая решётка (96²), 8000 шагов —
по зонду c11-32 морфология формируется и на малом.

Режимы выбраны по классической карте Пирсона: углы сетки —
разные вселенные. Каждая миниатюра подписана в генерирующем
скрипте; карта есть вопрос: сколько видов мира помещается
между двумя числами?
"""
import numpy as np
from PIL import Image

N = 96
DU, DV, DT = 0.16, 0.08, 1.0
# классические точки из пространства Пирсона
REGIMES = [
    (0.010, 0.047, 'dots'), (0.037, 0.060, 'coral'), (0.062, 0.061, 'spots'),
    (0.014, 0.054, 'lace'), (0.022, 0.051, 'maze'), (0.030, 0.062, 'holes'),
    (0.026, 0.055, 'worms'), (0.046, 0.063, 'fading'), (0.055, 0.058, 'chaos'),
]
STEPS = 8000


def run_world(F, K, seed=3):
    rng = np.random.RandomState(seed)
    U = np.ones((N, N))
    V = np.zeros((N, N))
    c = N // 2
    V[c-4:c+4, c-4:c+4] = 0.5
    U[c-4:c+4, c-4:c+4] = 0.5
    for _ in range(5):
        x, y = rng.randint(8, N-8, 2)
        V[x-2:x+2, y-2:y+2] = 0.4

    def lap(A):
        return (np.roll(A, 1, 0) + np.roll(A, -1, 0) +
                np.roll(A, 1, 1) + np.roll(A, -1, 1) - 4 * A)
    for _ in range(STEPS):
        uvv = U * V * V
        U += (DU * lap(U) - uvv + F * (1 - U)) * DT
        V += (DV * lap(V) + uvv - (F + K) * V) * DT
    return V


tiles = []
names = []
for F, K, name in REGIMES:
    V = run_world(F, K)
    v = np.clip(V / max(1e-9, V.max()), 0, 1)
    tile = np.zeros((N, N, 3), dtype=np.uint8)
    tile[..., 0] = (v ** 0.8 * 235).astype(np.uint8)
    tile[..., 1] = (v ** 1.4 * 140).astype(np.uint8)
    tile[..., 2] = (v ** 2.0 * 60 + 12).astype(np.uint8)
    tiles.append(tile)
    names.append(f'{name} F={F} k={K} meanV={V.mean():.3f}')

# монтаж 3x3 с зазорами
GAP = 8
W = 3 * N + 4 * GAP
canvas = np.full((W, W, 3), (10, 11, 15), dtype=np.uint8)
for i, tile in enumerate(tiles):
    r, c = divmod(i, 3)
    y = GAP + r * (N + GAP)
    x = GAP + c * (N + GAP)
    canvas[y:y+N, x:x+N] = tile

Image.fromarray(canvas).resize((W*2, W*2), Image.NEAREST).save('petri2/gsmap.png')
print('rendered petri2/gsmap.png')
for n in names:
    print(' ', n)
