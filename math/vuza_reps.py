"""vuza_reps.py — вытащить реп-классы для атласа (c12-49).

partners(B0) -> апериодичные A -> диэдральные классы -> репы.
Из c12-44: любая из трёх B-сторон видит один и тот же
класс-набор {A0,A1,A2} — одной стороны достаточно.
Плюс: точное покрытие Z_72 = A0 (+) B0 для картины-тайлинга.
"""
import json
from vuza2 import partners, min_period, tiles

N = 72
A0 = frozenset({0, 3, 6, 12, 23, 27, 36, 42, 47, 48, 51, 71})
B0 = frozenset({0, 16, 38, 54, 56, 70})
B1 = frozenset({0, 8, 16, 54, 62, 70})
B2 = frozenset({0, 8, 18, 26, 40, 58})


def orbit(S, n=N):
    out = set()
    for s in range(n):
        out.add(frozenset((x + s) % n for x in S))
        out.add(frozenset((s - x) % n for x in S))
    return out


def classes(sets, n=N):
    seen, reps = set(), []
    for S in sets:
        if S in seen:
            continue
        orb = orbit(S, n)
        seen |= orb
        reps.append(S)
    return reps


As = partners(B0, cap=500, budget=1500000)
ap = [a for a in As if min_period(a) is None]
a_reps = classes(ap)
print(f'partners(B0): {len(As)}, aper {len(ap)}, classes {len(a_reps)}')

# хочется видеть все три A-класса; если одной стороны мало — добрать B1
for extra in (B1, B2):
    if len(a_reps) >= 3:
        break
    As2 = partners(extra, cap=500, budget=1500000)
    ap += [a for a in As2 if min_period(a) is None]
    a_reps = classes(ap)
    print(f'+partners(B): classes {len(a_reps)}')

# точное покрытие A0 (+) B0: транслаты A0, покрывающие Z_72
ok, sums = tiles(A0, B0)
shifts = []
covered = set()
for b in range(N):
    tr = {(a + b) % N for a in A0}
    if not tr & covered:
        shifts.append(b)
        covered |= tr
print(f'tiles(A0,B0)={ok}, A0-транслатов в покрытии: {len(shifts)} '
      f'(покрыто {len(covered)}/72)')

import os
out = {'a_reps': [sorted(s) for s in a_reps],
       'b_reps': [sorted(B0), sorted(B1), sorted(B2)],
       'a0_shifts': shifts}
here = os.path.dirname(os.path.abspath(__file__))
json.dump(out, open(os.path.join(here, 'vuza_reps.json'), 'w'),
          indent=1)
for i, r in enumerate(a_reps):
    print(f'A{i}: {sorted(r)}')
print('shifts:', shifts)
