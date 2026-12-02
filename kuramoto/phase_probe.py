"""phase_probe.py — честная мерка захвата на цепной связи (c12-41).

Урок c12-29: мгновенная частота осциллирует даже в захвате —
счёт кластеров по одному срезу шумен. Здесь три мерки, и все
по ОКНУ, не по срезу:

1. windowed freq: f_i = Δθ/(2π·W) за последние W=10с — кластеры
   по разрыву >0.1 Гц.
2. slips: разность фаз соседей Δφ_i(t) развёрнута; проскок =
   |Δφ(T)−Δφ(T−W)|/2π. Пара считается ЗАХВАЧЕННОЙ если проскоков
   <0.5 за окно (фиксированная разность, не обязана быть 0).
3. r — глобальный параметр порядка, оставлен НАРОЧНО: c12-28
   показал его слепоту к локальным захватам; он здесь как
   контроль слепой мерки (должен отставать от счёта пар).

Цепь: соседи по частоте, dθ_i = 2πf_i + K·2π·Σ sin(θ_j−θ_i).
T=60с, dt=0.005, замер за последние 10с. Портрет Δφ(t) и
оконные частоты во времени — в phase_*.png.
"""
import numpy as np

N = 18
DT = 0.005
T = 60.0
STEPS = int(T / DT)
WIN = int(10.0 / DT)          # окно замера, 10 с
SAVE_EVERY = 4                 # история Δφ каждые 4 шага (5к Гц достаточно)

rng = np.random.RandomState(23)
f0 = np.sort(rng.uniform(430, 450, N))
print(f'chain of {N}, span {f0[0]:.1f}..{f0[-1]:.1f} Hz, '
      f'mean gap {np.diff(f0).mean():.2f} Hz')

Ks = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0]
hist = {}   # K -> (t, dphi_history[N-1, M], finst_windowed[M, N])

for K in Ks:
    theta = rng.uniform(0, 2 * np.pi, N)
    th_win_start = theta.copy()
    dphi_hist = []
    freq_hist = []          # оконные частоты по 2-с шагам
    marks = []
    for step in range(STEPS):
        coupling = np.zeros(N)
        coupling[:-1] += np.sin(theta[1:] - theta[:-1])
        coupling[1:] += np.sin(theta[:-1] - theta[1:])
        theta += DT * (2 * np.pi * f0 + K * 2 * np.pi * coupling)
        if step % SAVE_EVERY == 0:
            dphi_hist.append(theta[1:] - theta[:-1])
        if step % int(2.0 / DT) == 0 and step > 0:
            freq_hist.append((theta - th_win_start) / (2 * np.pi * 2.0))
            th_win_start = theta.copy()
            marks.append(step * DT)

    dphi_hist = np.unwrap(np.array(dphi_hist).T, axis=1)   # (N-1, M)
    freq_hist = np.array(freq_hist)                        # (M2, N)

    # --- мерка 1: кластеры по оконным частотам за последние 10 с
    wf = freq_hist[-int(WIN / int(2.0 / DT)):].mean(axis=0)
    swf = np.sort(wf)
    nclust = 1 + int((np.diff(swf) > 0.1).sum())

    # --- мерка 2: проскоки за последние 10 с
    tail = dphi_hist[:, -WIN // SAVE_EVERY:]
    slips = np.abs(tail[:, -1] - tail[:, 0]) / (2 * np.pi)
    locked = int((slips < 0.5).sum())

    # --- мерка 3: r (слепой контроль)
    r = float(np.abs(np.exp(1j * theta).mean()))

    hist[K] = dict(dphi=dphi_hist, freq=freq_hist, marks=marks,
                   slips=slips)
    print(f'K {K:3.1f}: clusters {nclust:2d}/{N}, locked pairs '
          f'{locked:2d}/{N-1}, r {r:.3f}', flush=True)

# --- портреты: разности фаз и оконные частоты для средней связи
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

fig, axes = plt.subplots(2, 2, figsize=(14, 9))
for ax, K in zip(axes.ravel(), [1.0, 3.0, 5.0, 8.0]):
    d = hist[K]
    t = np.array(d['marks'][:d['dphi'].shape[1]]) if False else \
        np.arange(d['dphi'].shape[1]) * SAVE_EVERY * DT
    for i in range(N - 1):
        ax.plot(t, d['dphi'][i] - d['dphi'][i, 0], lw=0.6,
                alpha=0.7)
    ax.set_title(f'K={K}: Δφ drift from t=0 (locked = flat)')
    ax.set_xlabel('s'); ax.set_ylabel('cycles')
plt.tight_layout()
plt.savefig('phase_portraits.png', dpi=110)
print('saved phase_portraits.png')
