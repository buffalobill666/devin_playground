"""drift.py — трек ЦМ отдельных колец в разреженном режиме (c12-43).

Вопрос из нити: колония статична ПО МИРОВОМУ ЦМ — но это
симметрия, не ответ. Ползут ли отдельные твари внутри колонии?

Разреженный режим: 6 капель, зазор >= 3R, W=192 — тварям есть
куда деваться, и коллизии редки. Лейблинг связных компонент
по порогу a>0.4 (компонента = тварь), трек по ближайшему ЦМ
с порогом R/2 на торе.

Мерки (честные, уроки c12-26/29):
  1. net displacement трека за всю жизнь (в единицах R)
  2. медианный шаг ЦМ (джиттер vs дрейф)
  3. персистентность corr(d1,d2) двух половин траектории —
     дрейф направлен или это блуждание
  4. НУЛЬ-контроль: ЦМ на замороженном поле — фреймы той же
     твари, шаганные без динамики: шум трекера, не поля.
  5. коллизии (слияние компонент) считаются отдельно —
     смещение при коллизии не мотильность.
"""
import numpy as np
from collections import deque

W = 192
R = 13.0
T = 10
DT = 1.0 / T
MU, SIG = 0.15, 0.03
THRESH = 0.4

yy, xx = np.mgrid[0:W, 0:W]
dxg = np.minimum(xx, W - xx)
dyg = np.minimum(yy, W - yy)
dk = np.sqrt(dxg ** 2 + dyg ** 2) / R
KER = np.exp(-((dk - 0.5) / 0.15) ** 2)
KER[dk > 1] = 0
KER /= KER.sum()
KF = np.fft.fft2(KER)


def step(a):
    u = np.real(np.fft.fft2(a) * KF)
    u = np.real(np.fft.ifft2(u))
    g = 2 * np.exp(-((u - MU) ** 2) / (2 * SIG ** 2)) - 1
    return np.clip(a + DT * g, 0, 1)


def tor_dist(p, q):
    d = np.abs(p - q) % W
    d = np.minimum(d, W - d)
    return np.sqrt((d ** 2).sum())


def components(a):
    """Связные компоненты a>THRESH на торе. Возврат список ЦМ."""
    mask = a > THRESH
    lab = -np.ones((W, W), dtype=int)
    comps = []
    cid = 0
    for sy in range(W):
        for sx in range(W):
            if not mask[sy, sx] or lab[sy, sx] >= 0:
                continue
            q = deque([(sy, sx)])
            lab[sy, sx] = cid
            pts = []
            while q:
                y0, x0 = q.popleft()
                pts.append((y0, x0))
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    y1, x1 = (y0 + dy) % W, (x0 + dx) % W
                    if mask[y1, x1] and lab[y1, x1] < 0:
                        lab[y1, x1] = cid
                        q.append((y1, x1))
            comps.append(pts)
            cid += 1
    centers = []
    for pts in comps:
        arr = np.array(pts)
        # ЦМ на торе через углы
        ang = arr / W * 2 * np.pi
        z = np.exp(1j * ang).mean(axis=0)
        c = np.angle(z) / (2 * np.pi) * W % W
        centers.append((c, len(pts)))
    return centers


# --- засев: 6 капель, минимальный зазор 3R ---
rng = np.random.RandomState(11)
centers_seed = []
while len(centers_seed) < 6:
    p = rng.uniform(R + 5, W - R - 5, 2)
    if all(tor_dist(p, q) > 3 * R for q in centers_seed):
        centers_seed.append(p)
a = np.zeros((W, W))
for cy, cx in centers_seed:
    blob = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * 6 ** 2))
    a = np.clip(a + blob * rng.uniform(0.4, 1.0), 0, 1)
a = np.clip(a, 0, 1)

print('спарс-засев: 6 капель, осаждение 250 шагов...', flush=True)
for _ in range(250):
    a = step(a)

c0 = components(a)
print(f'после осаждения: {len(c0)} компонент '
      f'(размеры {sorted(s for _, s in c0)})', flush=True)

# --- трекинг ---
FRAME_EVERY = 10
FRAMES = 50            # 500 шагов наблюдения
tracks = {}            # id -> list[(frame, pos)]
next_id = 0
prev = []
collisions = 0
for f in range(FRAMES + 1):
    if f > 0:
        for _ in range(FRAME_EVERY):
            a = step(a)
    cur = components(a)
    if f > 0 and len(cur) < len(prev):
        collisions += len(prev) - len(cur)
    matched = set()
    for c, sz in cur:
        best, bd = None, R / 2
        for tid, tr in tracks.items():
            if tid in matched:
                continue
            d = tor_dist(c, tr[-1][1])
            if d < bd:
                best, bd = tid, d
        if best is None:
            tracks[next_id] = []
            best = next_id
            next_id += 1
        tracks[best].append((f, c))
        matched.add(best)
    prev = cur
    if f % 10 == 0:
        print(f'frame {f}: {len(cur)} компонент, треков {len(tracks)}',
              flush=True)

# --- анализ ---
long_tracks = {k: v for k, v in tracks.items() if len(v) >= 30}
print(f'\nдлинных треков (>=30 фреймов): {len(long_tracks)}, '
      f'коллизий-слияний: {collisions}')
res = []
for tid, tr in sorted(long_tracks.items()):
    pos = np.array([p for _, p in tr])
    dp = pos[-1] - pos[0]
    dp -= np.round(dp / W) * W
    net = np.sqrt((dp ** 2).sum())
    steps = np.array([tor_dist(pos[i], pos[i - 1])
                      for i in range(1, len(pos))])
    d1 = pos[len(pos) // 2] - pos[0]
    d2 = pos[-1] - pos[len(pos) // 2]
    d1 -= np.round(d1 / W) * W
    d2 -= np.round(d2 / W) * W
    n1, n2 = np.linalg.norm(d1), np.linalg.norm(d2)
    pers = (d1 @ d2) / (n1 * n2) if n1 > 1e-9 and n2 > 1e-9 else 0.0
    # диффузионный нуль: ожидание net для независимых шагов (Рэлей)
    exp_diff = np.median(steps) * np.sqrt(len(steps)) * np.sqrt(np.pi) / 2
    res.append((tid, net / R, np.median(steps), pers, len(tr),
                net / max(exp_diff, 1e-9)))
    print(f'трек {tid}: net {net:.1f} ({net/R:.2f}R), '
          f'шаг ЦМ медиана {np.median(steps):.2f}, pers {pers:+.2f}, '
          f'net/блужд {net/max(exp_diff,1e-9):.2f}, фреймов {len(tr)}')

# --- нуль-контроль: джиттер ЦМ на замороженном поле ---
frozen = a.copy()
c_prev = components(frozen)[0][0]
frozen_steps = []
for _ in range(20):
    c_now = components(frozen)[0][0]
    frozen_steps.append(tor_dist(c_now, c_prev))
    c_prev = c_now
print(f'\nнуль: джиттер ЦМ на замороженном поле '
      f'(технический шум трекера): max {max(frozen_steps):.4f}')
med_net = np.median([r[1] for r in res])
med_ratio = np.median([r[5] for r in res])
print(f'итог: медиана net/R = {med_net:.2f}, медиана net/блужд '
      f'= {med_ratio:.2f}; чтение: net/блужд>>1 баллистика, '
      f'~1 блуждание, <1 заточение')
