"""sweep.py — переход Курамото как эксперимент с теорией (c12-27).

Verify-first встроен: у перехода есть теоретическое K_c —
значит измерение ПРОВЕРЯЕТСЯ, не просто наблюдается.
omega uniform [-1,1] -> g(0)=0.5 -> K_c = 2/(pi*0.5) = 1.273.
Mean-field, N=400, dt=0.05, T=300 (последние 100 — замер r).
"""
import numpy as np

N = 400
DT = 0.05
T = 300
STEPS = int(T / DT)
MEASURE_FROM = int(200 / DT)

rng = np.random.RandomState(7)
omega = rng.uniform(-1, 1, N)

print('theory K_c = 1.273; measuring r(K):')
results = []
for K in [0.4, 0.7, 1.0, 1.15, 1.3, 1.5, 2.0, 3.0]:
    theta = rng.uniform(0, 2 * np.pi, N)
    rs = []
    for step in range(STEPS):
        z = np.exp(1j * theta).mean()
        r, psi = np.abs(z), np.angle(z)
        theta += DT * (omega + K * r * np.sin(psi - theta))
        if step >= MEASURE_FROM and step % 20 == 0:
            rs.append(r)
    r_mean = float(np.mean(rs))
    results.append((K, round(r_mean, 3)))
    print(f'K {K}: r {r_mean:.3f}', flush=True)
maxjump = max((results[i+1][1]-results[i][1], results[i][0], results[i+1][0])
              for i in range(len(results)-1))
print(f'steepest jump: {maxjump[0]:.3f} between K {maxjump[1]} and {maxjump[2]}')
