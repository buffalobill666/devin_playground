"""vuza3.py — полный Vuza-би-кластер Z_72 (c12-44).

Хвост нити: c12-8 нашёл 216 партнёров канонического A ->
3 класса B (вращение+отражение). c12-9b строил A из
циклотомики — выловил лишь один B-класс.

Зеркальный ход, ДЕШЁВЫЙ и точный: partners() симметричен —
перечислим партнёры каждого B-класса и получим ВСЮ A-сторону
без всяких полиномиальных рецептов. Итог — полная таблица
совместимости: какие A-формы тайлятся с какими B-классами.

Шаги:
  1. partners(канонический A) -> 216 B -> 3 класса (репсы).
  2. partners(каждый реп B) -> A-семейства -> классы.
  3. матрица совместимости A-класс x B-класс.
Регистрация: каталог Амио ждёт 6 A-форм; проверим.
"""
from vuza2 import (N, partners, min_period, tiles)

A0 = frozenset({0, 3, 6, 12, 23, 27, 36, 42, 47, 48, 51, 71})


def orbit(S, n=N):
    """вращения + отражения: полная диэдральная орбита."""
    out = set()
    for s in range(n):
        out.add(frozenset((x + s) % n for x in S))
        out.add(frozenset((s - x) % n for x in S))
    return out


def classes(sets, n=N):
    """Схлопнуть семейство множеств в диэдральные классы."""
    seen, reps = set(), []
    for S in sets:
        if S in seen:
            continue
        orb = orbit(S, n)
        seen |= orb
        reps.append(S)
    return reps


def canon(S, n=N):
    """канонический представитель класса (мин. по сорт. кортежу)."""
    return min(sorted(s) for s in orbit(S, n))


print('шаг 1: партнёры канонического A (|A|=12, k=6)...',
      flush=True)
Bs = partners(A0, cap=400, budget=600000)
print(f'  найдено B: {len(Bs)}')
b_reps = classes(Bs)
print(f'  B-классов: {len(b_reps)}')
for i, b in enumerate(b_reps):
    print(f'    B{i}: {sorted(b)}  aper={min_period(b) is None}')

print('\nшаг 2: партнёры каждого B-класса (|B|=6, k=12)...',
      flush=True)
a_sides = []
for i, b in enumerate(b_reps):
    As = partners(b, cap=500, budget=1500000)
    ap = [a for a in As if min_period(a) is None]
    reps = classes(ap)          # классы ТОЛЬКО по апериодичным
    print(f'  B{i}: партнёров {len(As)} (cap!), апер. {len(ap)}, '
          f'апер. классов {len(reps)}', flush=True)
    a_sides.append((b, As, ap))

print('\nшаг 3: A-формы и матрица совместимости')
all_a = set()
for _, _, ap in a_sides:
    all_a |= set(ap)
a_reps = classes(all_a)
print(f'  всего апер. партнёрских A: {len(all_a)}, '
      f'классов: {len(a_reps)}')

# матрица: A-класс x B-класс -> совместимы ли (проверка tiles)
print('\n  совместимость (A стр / B стлбц), X = A+B=Z72:')
hdr = '        ' + ''.join(f'B{j:<6}' for j in range(len(b_reps)))
print(hdr)
for i, ar in enumerate(a_reps):
    row = f'  A{i:<5} '
    for b in b_reps:
        ok, _ = tiles(ar, b)
        row += f'{"X" if ok else ".":<7}'
    per = min_period(ar)
    row += f'  aper={per is None} rep={sorted(ar)[:6]}...'
    print(row)

print('\nРЕЕСТР A-ФОРМ:')
for i, ar in enumerate(a_reps):
    print(f'  A{i}: {sorted(ar)}')
