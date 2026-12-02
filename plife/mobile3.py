"""mobile3.py — последняя дверь: тяга клетка-клетка (c12-46).

Закрыты три пути к ползти: внутренний диполь (c12-26 — силы
сокращаются Bauplan'ом), суп-гоня (c12-18/19 — хуже случая),
граничная асимметрия клетка<->фон (c12-30 — склейка/стопор).
Оставшаяся: асимметрия ЧЕРЕЗ МЕЖКЛЕТОЧНЫЙ интерфейс — связка
клетка-клетка не коротит Bauplan'ом, потому что между клетками
Bauplan'а нет.

Инъекция: красные вкрапления (вид 2) клетки A тянут оболочку
(вид 0) клетки B — m[2,0]+=e; оболочка от красного бежит —
m[0,2]-=e. На паре в контакте это chase через границу:
A тянется к B, B от A уходит -> гантель ползёт по своей оси.
Почему это не сокращается как c12-26: красных частиц мало
и они уже связаны со СВОЕЙ оболочкой — внешний член мал, но
полностью направлен, а внутренний баланс клетки почти не
затронут (2-0 не главная связка Bauplan'а).

Предсказания до прогона:
  P1. Смещение ЦМ клеток, имеющих контакт (сосед в пределах
      2.2 RMAX по ЦМ), >= 2x изолированных клеток того же
      прогона — движется ПАРА, не одиночка.
  P2. Направленность: dot(смещение клетки, ось к ближнему
      соседу) положителен в среднем — ползут ВДОЛЬ оси пары,
      не как попало (знак зарегистрирован: ожидание A->B,
      т.е. клетка ползёт ТУДА, где сосед).
  P3. Контроль eps=0: corr направленности ~0, смещения
      контакт/соло не различимы. Bauplan жив (+-30%).
"""
import sys
sys.path.insert(0, '.')
import numpy as np
from mobile import (mat6, simulate, components, com_on_torus,
                    tordisp, render, N, NSPECIES, RMAX)


def cell_coms(pos):
    return [com_on_torus(pos[c]) for c in components(pos)]


def nearest_vec(a, others):
    """Единичный вектор от a к ближайшему из others на торе."""
    best, bu = 1e9, None
    for b in others:
        if np.allclose(a, b):
            continue
        d = b - a
        d -= np.round(d)
        n = np.linalg.norm(d)
        if n < best:
            best, bu = n, d / n
    return best, bu


def arm(m, label, seed=77):
    pos, species, snaps = simulate(m, seed=seed, steps=900,
                                   snapshots=(300, 600))
    frames = [snaps[300], snaps[600], pos]
    coms = [cell_coms(p) for p in frames]

    disps_contact, disps_solo, dots = [], [], []
    for f in range(2):
        cA, cB = coms[f], coms[f + 1]
        # сопоставление кадров по ближайшему ЦМ
        for a in cA:
            if not cB:
                break
            j = min(range(len(cB)), key=lambda j: tordisp(a, cB[j]))
            v = cB[j] - a
            v -= np.round(v)
            nv = np.linalg.norm(v)
            if nv < 1e-6:
                continue
            dn, u = nearest_vec(a, cA)
            if u is None:
                continue
            contact = dn < 2.2 * RMAX
            (disps_contact if contact else disps_solo).append(nv)
            dots.append(np.dot(v, u) / nv)   # проекция на ось к соседу

    dc, ds = np.array(disps_contact), np.array(disps_solo)
    dots = np.array(dots)
    print(f'{label}: cells {len(coms[0])}->{len(coms[1])}->{len(coms[2])} | '
          f'контакт med={np.median(dc) if len(dc) else 0:.4f} (n={len(dc)}) | '
          f'соло med={np.median(ds) if len(ds) else 0:.4f} (n={len(ds)}) | '
          f'axis-dot mean={dots.mean():+.3f}', flush=True)
    render(pos, species, f'frames/mobile3_{label.split()[0]}.png')
    return dc, ds, dots


def main():
    base = mat6()
    print('--- ctrl ---', flush=True)
    arm(base.copy(), 'ctrl')
    for eps in (0.5, 0.9):
        m = base.copy()
        m[2, 0] += eps    # красный тянет оболочку (чужую тоже!)
        m[0, 2] -= eps    # оболочка бежит от красного
        arm(m, f'xcell{eps}')
    # обратный знак: оболочка тянет красного, красный бежит
    for eps in (0.5,):
        m = base.copy()
        m[0, 2] += eps
        m[2, 0] -= eps
        arm(m, f'xback{eps}')


if __name__ == '__main__':
    main()
