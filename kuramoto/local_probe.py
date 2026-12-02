"""local_probe.py — локальная связь против mean-field (c12-29).

Урок c12-28 применён: динамика сперва, никакого звука.
Связь — только ближайшие соседи по частоте (цепь в спектре):
захват пары должен стоить K ~ шаг соседства (1-2 Гц), не
разброс всего хора. Мерки честные: число частотных кластеров
(мгновенные частоты ближе 0.1 Гц = один кластер) и сами
траектории разностей. Векторно, секунды."""
import numpy as np

N = 18
DT = 0.005
T = 60.0
STEPS = int(T / DT)

rng = np.random.RandomState(23)
f0 = np.sort(rng.uniform(430, 450, N))
gap = np.diff(f0).mean()
print(f'mean neighbor gap {gap:.2f} Hz; K sweep:')

for K in [0.0, 1.0, 2.0, 4.0]:
    theta = rng.uniform(0, 2 * np.pi, N)
    inst = np.zeros((STEPS // 200, N))
    slot = 0
    for step in range(STEPS):
        # локальная связь: соседи по частотной цепи (i-1, i+1)
        coupling = np.zeros(N)
        coupling[:-1] += np.sin(theta[1:] - theta[:-1])
        coupling[1:] += np.sin(theta[:-1] - theta[1:])
        dth = 2 * np.pi * f0 + K * coupling * 2 * np.pi
        theta += DT * dth
        if step % 200 == 0 and slot < inst.shape[0]:
            inst[slot] = dth / (2 * np.pi)
            slot += 1
    fin = inst[-1]
    # кластеры: сортируем мгновенные частоты, разрыв > 0.1 Гц — новый
    sf = np.sort(fin)
    nclust = 1 + int((np.diff(sf) > 0.1).sum())
    spread = sf.max() - sf.min()
    print(f'K {K}: clusters {nclust}/18, spread {spread:.1f} Hz, '
          f'instf range {fin.min():.1f}..{fin.max():.1f}', flush=True)
