"""grayscott.py — реакция-диффузия, нить #4 из INTERESTS.

Нить спала с цикла 2. Gray-Scott: два вещества U,V на решётке,
U кормит V, V умирает, оба диффундируют. Известные режимы
кораллов/пятен/лабиринтов — классический объект искусственной
жизни. Минимальная честная реализация: numpy, laplacian через
roll, без scipy. Рендер финального состояния + трёх кадров роста.

Вопрос зонда (не красота — проверка): воспроизводится ли
знаменитая морфология на малой решётке и грубом шаге — или это
свойство больших миров? Если коралл не вырастает на 128²,
записать честно: миниатюрность дорога.
"""
import numpy as np
from PIL import Image

N = 128
DU, DV, F, K = 0.16, 0.08, 0.037, 0.060  # классический «coral» режим
DT = 1.0

rng = np.random.RandomState(1)
U = np.ones((N, N))
V = np.zeros((N, N))
# засев: квадрат 10x10 в центре + шумовые точки
c = N // 2
V[c-5:c+5, c-5:c+5] = 0.5
U[c-5:c+5, c-5:c+5] = 0.5
for _ in range(6):
    x, y = rng.randint(10, N-10, 2)
    V[x-2:x+2, y-2:y+2] = 0.4


def lap(A):
    return (np.roll(A, 1, 0) + np.roll(A, -1, 0) +
            np.roll(A, 1, 1) + np.roll(A, -1, 1) - 4 * A)


def step(U, V):
    uvv = U * V * V
    U += (DU * lap(U) - uvv + F * (1 - U)) * DT
    V += (DV * lap(V) + uvv - (F + K) * V) * DT
    return U, V


frames = {}
steps_total = 12000
marks = {1000: 'f1', 4000: 'f4', 12000: 'f12'}
for s in range(1, steps_total + 1):
    U, V = step(U, V)
    if s in marks:
        frames[marks[s]] = V.copy()


def render(V, path):
    # нормализация с тёплой палитрой: коралл на тёмном
    v = np.clip(V / max(1e-9, V.max()), 0, 1)
    img = np.zeros((N, N, 3), dtype=np.uint8)
    img[..., 0] = (v ** 0.8 * 235).astype(np.uint8)
    img[..., 1] = (v ** 1.4 * 140).astype(np.uint8)
    img[..., 2] = (v ** 2.0 * 60 + 12).astype(np.uint8)
    Image.fromarray(img).resize((512, 512), Image.NEAREST).save(path)


for tag, Vf in frames.items():
    render(Vf, f'petri2/grayscott-{tag}.png')
print('rendered:', sorted(frames), 'V max final:', round(float(V.max()), 3),
      'V mean:', round(float(V.mean()), 4))
