"""vuza2.py — Vuza-канон из голой алгебры: строим, не берём.

Продолжение c12-8: там канон взят из литературы и проверен.
Здесь он ВЫВОДИТСЯ условиями Coven–Meyerowitz:

  A⊕B = Z_n  <=>  A(x)·B(x) = (x^n-1)/(x-1) mod (x^n-1),
  x^n-1 = П_{d|n} Ф_d(x)  =>  каждый Ф_d (d|n, d>1) должен
  делить ровно один из A,B.

Алгоритм: перебираем все 2^11 разбиений делителей 72 на
RA|RB, строим A(x)=П_{d in RA} Ф_d(x) как полином, проверяем
(а) коэффициенты 0/1 -> это множество, (б) deg<72. Если оба
фактора 0/1 — плитка автоматична; проверяем апериодичность.

Регистрация до исполнения:
  P1. Разбиение {2,8,9,18,72}|{3,4,6,12,24,36} (из таблицы
      Амио) должно дать 0/1-полиномы — и это будет ПОСТРОЕННЫЙ
      канон, сравнимый с литературным.
  P2. Все разбиения, дающие пару апериодичных 0/1-факторов,
      — полный каталог Vuza-канонов порядка 72 до сдвига;
      ожидаем 6 A-форм x 3 B-форм (Амио).
  P3. Разбиений с 0/1-факторами, но ПЕРИОДИЧНЫХ — много
      (обычные ритмические каноны, не Vuza).
"""

N = 72


def tiles(A, B, n=N):
    sums = {}
    for a in A:
        for b in B:
            s = (a + b) % n
            sums[s] = sums.get(s, 0) + 1
    return len(sums) == n and all(v == 1 for v in sums.values()), sums


def min_period(S, n=N):
    for p in range(1, n):
        if n % p == 0 and frozenset((x + p) % n for x in S) == S:
            return p
    return None


# --- точные целые полиномы: coeff[i] = коэфф при x^i ---

def trim(p):
    while len(p) > 1 and p[-1] == 0:
        p.pop()
    return p


def pmul(a, b):
    r = [0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            r[i + j] += x * y
    return trim(r)


def pdiv(num, den):
    """точное деление; бросает, если не нацело"""
    num, den = num[:], den[:]
    q = [0] * (len(num) - len(den) + 1)
    while len(num) >= len(den) and not (len(num) == 1 and num[0] == 0):
        d = len(num) - len(den)
        c = num[-1] // den[-1]
        if c * den[-1] != num[-1]:
            raise ValueError('non-exact division')
        for i in range(len(den)):
            num[d + i] -= c * den[i]
        q[d] = c
        trim(num)
    if any(num):
        raise ValueError('remainder')
    return trim(q)


def divisors(n):
    return [d for d in range(1, n + 1) if n % d == 0]


def cyclotomic(n):
    """Ф_n рекурсивно: x^n - 1 = П_{d|n} Ф_d"""
    p = [0] * n + [1]           # x^n - 1
    p[0] = -1
    for d in divisors(n):
        if d < n:
            p = pdiv(p, cyclotomic(d))
    return p


def is_01(p):
    return all(c in (0, 1) for c in p)


def to_set(p):
    return frozenset(i for i, c in enumerate(p) if c)


def periodic_set(S):
    return min_period(S) is not None


PHI = {d: cyclotomic(d) for d in divisors(N)}
D = [d for d in divisors(N) if d > 1]


def main():
    print('Ф_d для d|72:')
    for d in divisors(N):
        print(f'  F{d}:', PHI[d])
    print()
    good, vuza, per = [], [], []
    for mask in range(1, 1 << len(D) - 1):   # обе части непусты
        ra = [D[i] for i in range(len(D)) if mask >> i & 1]
        a = [1]
        for d in ra:
            a = pmul(a, PHI[d])
        b = [1]
        for i, d in enumerate(D):
            if not (mask >> i & 1):
                b = pmul(b, PHI[d])
        if len(a) > N or len(b) > N:
            continue
        if not (is_01(a) and is_01(b)):
            continue
        A, B = to_set(a), to_set(b)
        ok, _ = tiles(A, B)
        entry = (ra, A, B)
        if not ok:
            print('  !! 0/1 факторы не выложили:', ra)
            continue
        if periodic_set(A) or periodic_set(B):
            per.append(entry)
        else:
            vuza.append(entry)
        good.append(entry)
    print(f'0/1-факторизации: {len(good)} | периодичных канонов: '
          f'{len(per)} | VUZA: {len(vuza)}')
    for ra, A, B in vuza:
        print(f'  RA={ra}\n    A={sorted(A)}\n    B={sorted(B)}')


if __name__ == '__main__':
    main()
