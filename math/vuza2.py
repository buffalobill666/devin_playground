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
PRIME_POWERS = []
for d in D:
    for p in (2, 3, 5, 7, 11, 13):
        x = d
        while x % p == 0:
            x //= p
        if x == 1:
            PRIME_POWERS.append(d)
            break
PRIME_POWERS = sorted(set(PRIME_POWERS))  # {2,3,4,8,9}


def ra_of(S, n=N):
    """{d|n, d>1 : Ф_d | S(x)}"""
    p = [0] * n
    for x in S:
        p[x] = 1
    trim(p)
    out = []
    for d in divisors(n):
        if d == 1:
            continue
        try:
            pdiv(p[:], PHI[d][:])
            out.append(d)
        except ValueError:
            pass
    return out


def is_prime_power(d):
    for p in (2, 3, 5, 7, 11, 13):
        x = d
        while x % p == 0:
            x //= p
        if x == 1:
            return True
    return False


def max_pp_factors(d):
    """максимальные простые степени: d = П p_i^{a_i} -> [p_i^{a_i}]"""
    out = []
    for p in (2, 3, 5, 7, 11, 13):
        e = 1
        while d % (p * e) == 0:
            e *= p
        if e > 1:
            out.append(e)
            d //= e
    return out if d == 1 else None


def cm_tiles(S, n=N):
    """Coven–Meyerowitz (достаточные условия плитки):
      T1: |A| = П_{d in S_A} Ф_d(1),  S_A = простые степени в R_A
      T2: каждый делитель n, раскладывающийся на различные
          простые степени ИЗ S_A, сам лежит в R_A.
    Безсолверный тест плитки — замена точного покрытия."""
    if n % len(S):
        return False
    ra = set(ra_of(S))
    sa = {d for d in ra if is_prime_power(d)}
    t1 = 1
    for d in sa:
        t1 *= sum(PHI[d])          # Ф_d(1)
    if t1 != len(S):
        return False
    for d in divisors(n):
        if d == 1 or d in ra:
            continue
        factors = max_pp_factors(d)
        if factors and all(f in sa for f in factors):
            return False
    return True


def prodmod(a, b, n=N):
    r = [0] * n
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            r[(i + j) % n] += x * y
    return r


def partners(A, n=N, cap=216, budget=400000):
    """точное покрытие: до cap штук B с A⊕B=Z_n. budget —
    потолок узлов: для нетайлящих A рекурсия иначе вечна."""
    k = n // len(A)
    found, stack, covered, nodes = [], [], set(), [0]

    def rec():
        nodes[0] += 1
        if nodes[0] > budget or len(found) >= cap:
            return
        if len(stack) == k:
            if len(covered) == n:
                found.append(frozenset(stack))
            return
        r = min(x for x in range(n) if x not in covered)
        for a in A:
            b = (r - a) % n
            new = {(x + b) % n for x in A}
            if new & covered:
                continue
            stack.append(b)
            covered.update(new)
            rec()
            covered.difference_update(new)
            stack.pop()
    rec()
    return found


def main():
    print('Ф_d для d|72 — вычислены.')
    # --- чистые произведения Ф: 0 Vuza (ожидаемо — нужен C(x)) ---
    good = 0
    for mask in range(1, 1 << len(D) - 1):
        a, b = [1], [1]
        for i, d in enumerate(D):
            if mask >> i & 1:
                a = pmul(a, PHI[d])
            else:
                b = pmul(b, PHI[d])
        if len(a) <= N and len(b) <= N and is_01(a) and is_01(b):
            good += 1
    print('0/1 чистых разбиений:', good, '(все периодичны — '
          'чистое произведение не даёт Vuza: нужен C(x))')
    # --- библиотека 0/1 Ф-подпроизведений ---
    import itertools
    lib = []
    for r in range(1, 5):
        for comb in itertools.combinations(D, r):
            p = [1]
            for d in comb:
                p = pmul(p, PHI[d])
            if len(p) <= N and is_01(p):
                lib.append((comb, p))
    print('0/1 Ф-подпроизведений (r<=4):', len(lib))
    # --- кандидаты: пары подпроизведений + удвоение (1+x^t) ---
    cands = {}
    for i in range(len(lib)):
        for j in range(i + 1, len(lib)):
            p1, p2 = lib[i][1], lib[j][1]
            if len(p1) + len(p2) - 2 > N - 1:
                continue
            q = prodmod(p1, p2)
            if is_01(q):
                cands[tuple(q)] = (lib[i][0], lib[j][0])
    for c, p in lib:
        for t in range(1, N - len(p) + 2):
            q = prodmod(p, [1] + [0] * (t - 1) + [1])
            if is_01(q):
                cands.setdefault(tuple(q), (c, ('x^%d+1' % t,)))
    print('0/1 кандидатов A:', len(cands))
    # --- фильтры: |A||72 -> апериодичное -> точное покрытие ---
    # (T1+T2 гарантируют плитку НЕКОТОРОГО Z_M, не Z_72 —
    #  ловушка найдена на {0,44}: CM-пасс, но не тайлит 72)
    div72 = set(divisors(N))
    vuza, tilers, aper_noB, cm_pass, aper_tot = [], 0, 0, 0, 0
    # крупные A решаются быстрее (|B|=72/|A| мало) — сначала они
    items = sorted(cands.items(),
                   key=lambda kv: -sum(kv[0]))
    for idx, (q, recipe) in enumerate(items):
        A = to_set(list(q))
        if len(A) not in div72:
            continue
        if min_period(A) is not None:
            continue
        aper_tot += 1
        if aper_tot % 25 == 0:
            print(f'  ...aper {aper_tot}, vuza {len(vuza)}', flush=True)
        if cm_tiles(A):
            cm_pass += 1
        ps = partners(A, cap=216, budget=80000)
        if not ps:
            continue
        tilers += 1
        ap = [b for b in ps if min_period(b) is None]
        if ap:
            vuza.append((A, ap, recipe))
        else:
            aper_noB += 1
    print(f'апериодичных кандидатов с T1+T2: {cm_pass}')
    print(f'реально тайлящих Z_72: {tilers}')
    print(f'апериодичных A без апер. партнёра: {aper_noB}')
    print(f'VUZA-канонов построено из алгебры: {len(vuza)}')
    for A, ap, recipe in vuza[:10]:
        print(f'  A={sorted(A)} из {recipe} | апер. B: {len(ap)}')


if __name__ == '__main__':
    main()
