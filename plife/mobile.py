"""mobile.py — подвижной организм: гоночный цикл внутри клетки (c12-26).

Нить: c12-22/23 — живой мир mat6 даёт клетки с консервативным
Bauplan (синее ядро, оранжевая оболочка, красные вкрапления,
зелёный фон), но клетки СТАТИЧНЫ. Гипотеза ветки
конструирования: гоночная асимметрия внутри клеточной матрицы
= организм, который движется КАК ЦЕЛОЕ (классические gliders
particle life). На уровне супа гоночный цикл проиграл случаю
(c12-18/19) — но внутри связной клетки он иное: крутящий
момент на целом, не на разрозненных парах.

Постановка: матрица mat6 (seed 2006), живой режим GAIN=25.
Инъекция: к паре (ядро=1, оболочка=0) добавлен chase-терм
eps: m[1,0]+=eps, m[0,1]-=eps — ядро тянется к оболочке,
оболочка бежит от ядра -> клетка должна ползти.
Трекинг: связные компоненты (граф 0.5*RMAX), центры масс,
сопоставление кадров по ближайшему центру.

Предсказания зарегистрированы до прогона:
  P1. eps=0.5: медианное смещение ЦМ клеток за 300 шагов
      >= 2x контроля (eps=0), и направленное (дрейф ЦМ
      относительно фоновых частиц, не общий сдвиг мира).
  P2. Bauplan выживает eps=0.5 (число клеток и анатомия
      сохранны); eps=0.9 рискует растворить клетки —
      верхняя граница инъекции.
  P3. Контроль-пара (гоня наоборот 0->1): клетки либо
      ползут к центру, либо разваливаются — направление
      chase решает направление ползти.
"""

import numpy as np
from PIL import Image

N = 300
NSPECIES = 4
RMAX = 0.08
BETA = 0.3
DT = 0.001
HALFLIFE = 0.04
GAIN = 25.0
friction = 0.5 ** (DT / HALFLIFE)
COLORS = [(255, 170, 60), (90, 200, 255), (255, 90, 110), (140, 255, 140)]
W = 640


def simulate(matrix, seed, steps, snapshots=()):
    rng = np.random.RandomState(seed)
    pos = rng.rand(N, 2)
    vel = np.zeros((N, 2))
    species = rng.randint(0, NSPECIES, N)
    snaps = {}
    for step in range(steps):
        d = pos[:, None, :] - pos[None, :, :]
        d -= np.round(d)
        dist = np.sqrt((d ** 2).sum(-1)) + 1e-9
        r = dist / RMAX
        a = matrix[species[:, None], species[None, :]]
        f = np.zeros_like(r)
        core = r < BETA
        f[core] = r[core] / BETA - 1
        mid = (r >= BETA) & (r < 1)
        f[mid] = a[mid] * (1 - np.abs(2 * r[mid] - 1 - BETA) / (1 - BETA))
        unit = d / dist[..., None]
        acc = (f[..., None] * -unit).sum(1) * GAIN
        vel = vel * friction + acc * DT
        pos = (pos + vel * DT) % 1.0
        if step in snapshots:
            snaps[step] = pos.copy()
    return pos, species, snaps


def components(pos, link=0.5 * RMAX):
    """связные компоненты графа близости — клетки"""
    d = pos[:, None, :] - pos[None, :, :]
    d -= np.round(d)
    dist = np.sqrt((d ** 2).sum(-1))
    adj = dist < link
    np.fill_diagonal(adj, False)
    seen = np.zeros(len(pos), bool)
    comps = []
    for i in range(len(pos)):
        if seen[i] or not adj[i].any():
            continue
        stack, comp = [i], []
        while stack:
            u = stack.pop()
            if seen[u]:
                continue
            seen[u] = True
            comp.append(u)
            stack.extend(np.where(adj[u] & ~seen)[0])
        if len(comp) >= 4:
            comps.append(comp)
    return comps


def com_on_torus(pts):
    """центр масс на торе — круговое среднее"""
    ang = pts * 2 * np.pi
    z = np.exp(1j * ang).mean(0)
    return np.angle(z) / (2 * np.pi) % 1.0


def tordisp(a, b):
    d = a - b
    d -= np.round(d)
    return np.sqrt((d ** 2).sum())


def track_cells(posA, posB):
    """ЦМ клеток в кадрах A,B; сопоставление ближайший->ближайший.
    Возврат (nA, nB, список дистанций смещения ЦМ)."""
    cA = [com_on_torus(posA[c]) for c in components(posA)]
    cB = [com_on_torus(posB[c]) for c in components(posB)]
    disps = []
    used = set()
    for a in cA:
        best, bi = 1e9, -1
        for j, b in enumerate(cB):
            if j in used:
                continue
            t = tordisp(a, b)
            if t < best:
                best, bi = t, j
        if bi >= 0:
            used.add(bi)
            disps.append(best)
    return len(cA), len(cB), disps


def render(pos, species, path):
    img = Image.new('RGB', (W, W), (12, 14, 20))
    px = img.load()
    xy = (pos * W).astype(int) % W
    for i in range(N):
        x, y = xy[i]
        c = COLORS[species[i]]
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                px[(x + dx) % W, (y + dy) % W] = c
    img.save(path)


def mat6(seed=2006):
    return np.random.RandomState(seed).uniform(-1, 1, (NSPECIES, NSPECIES))


def main():
    base = mat6()
    STEPS = 900
    SNAP = (300, 600)

    arms = {
        'ctrl eps0.0': 0.0,
        'fwd  eps0.5': 0.5,
        'fwd  eps0.9': 0.9,
        'back eps0.5': -0.5,
    }
    for label, eps in arms.items():
        m = base.copy()
        m[1, 0] += eps          # вид 1 (ядро) любит 0 (оболочку)
        m[0, 1] -= eps          # оболочка боится ядра
        pos, species, snaps = simulate(m, seed=77, steps=STEPS,
                                       snapshots=SNAP)
        n0, n1, d1 = track_cells(snaps[300], snaps[600])
        _, n2, d2 = track_cells(snaps[600], pos)
        d = np.array(d1 + d2)
        print(f'{label}: клеток {n0}->{n1}->{n2} | '
              f'смещение ЦМ med={np.median(d):.4f} '
              f'max={d.max() if len(d) else 0:.4f}', flush=True)
        tag = label.split()[0]
        render(pos, species, f'frames/mobile_{tag}.png')


if __name__ == '__main__':
    main()
