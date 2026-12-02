"""mobile2.py — ползти через ВНЕШНЮЮ границу (c12-30).

Вывод c12-26: силовой диполь между СВЯЗАННЫМИ видами сдвинуть
клетку не может — внутренние силы сокращаются. Асимметрия
обязана пересекать внешнюю границу клетки. Постановка:
несимметричная связь оболочка(0)<->свободный вид(3).

Плечи:
  flee   — зелёный тянется к оболочке (m[3,0]+=e), оболочка
           отталкивается от зелёного (m[0,3]-=e): зелёный рой
           облепляет клетку и толкает её -> клетка убегает
           от собственного эскорта.
  chase  — оболочка тянется к зелёному (m[0,3]+=e), зелёный
           от оболочки бежит (m[3,0]-=e): клетка гоняется
           за зелёными облаками.
  ctrl   — матрица mat6 как есть.

Предсказания до прогона:
  P1. медиана смещения ЦМ >= 2x контроля И corr(d1,d2)
      смещений клетки в двух окнах заметно выше пола
      сопоставления (+0.42) -> баллистика, не шум.
  P2. Bauplan жив: число клеток в пределах +-30% контроля.
  P3. направленность: смещение ЦМ клетки сонаправлено с
      вектором "от ближайшей зелёной массы" в flee и
      "к зелёной массе" в chase — полярность решает куда.
"""
import sys
sys.path.insert(0, '.')
import numpy as np
from mobile import (mat6, simulate, components, com_on_torus,
                    tordisp, render, N, NSPECIES, RMAX)


def green_centroid(pos, species, center, rad=3 * RMAX):
    """ЦМ зелёных частиц рядом с клеткой (на торе, локально)."""
    g = pos[species == 3]
    if len(g) == 0:
        return None
    d = g - center
    d -= np.round(d)
    near = np.sqrt((d ** 2).sum(1)) < rad
    if not near.any():
        return None
    return com_on_torus(g[near])


def arm_run(m, label):
    pos, species, snaps = simulate(m, seed=77, steps=900,
                                   snapshots=(300, 600))
    p1, p2, p3 = snaps[300], snaps[600], pos
    coms = [[com_on_torus(p[c]) for c in components(p)]
            for p in (p1, p2, p3)]
    d1, d2, dots = [], [], []
    for a in coms[0]:
        j = min(range(len(coms[1])), key=lambda j: tordisp(a, coms[1][j]))
        k = min(range(len(coms[2])),
                key=lambda k: tordisp(coms[1][j], coms[2][k]))
        v = coms[1][j] - a
        v -= np.round(v)
        g = green_centroid(p1, species, a)
        if g is not None and np.linalg.norm(v) > 1e-6:
            w = a - g          # от зелёной массы к клетке
            w -= np.round(w)
            dots.append(np.dot(v, w) /
                        (np.linalg.norm(v) * np.linalg.norm(w) + 1e-9))
        d1.append(tordisp(a, coms[1][j]))
        d2.append(tordisp(coms[1][j], coms[2][k]))
    d1, d2 = np.array(d1), np.array(d2)
    r = np.corrcoef(d1, d2)[0, 1] if len(d1) > 3 else float('nan')
    mdot = np.mean(dots) if dots else float('nan')
    print(f'{label}: cells {len(coms[0])}->{len(coms[1])}->{len(coms[2])} | '
          f'd1 {np.median(d1):.4f} d2 {np.median(d2):.4f} | '
          f'corr {r:+.2f} | dir-vs-green {mdot:+.2f}', flush=True)
    tag = label.replace(' ', '_')
    render(pos, species, f'frames/mobile2_{tag}.png')


def main():
    base = mat6()
    print('--- ctrl ---', flush=True)
    arm_run(base.copy(), 'ctrl')
    for eps in (0.5, 0.9):
        m = base.copy()
        m[3, 0] += eps   # зелёный -> оболочке
        m[0, 3] -= eps   # оболочка <- от зелёного
        arm_run(m, f'flee{eps}')
    for eps in (0.5, 0.9):
        m = base.copy()
        m[0, 3] += eps   # оболочка -> зелёному
        m[3, 0] -= eps   # зелёный <- от оболочки
        arm_run(m, f'chase{eps}')


if __name__ == '__main__':
    main()
