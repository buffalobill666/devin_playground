"""vuza.py — настоящий канон Вузы: время, выложенное без повтора.

Нить: c11-45 зарегистрировал находку; c11-46 — перебор 1.47 млн
случайных попыток не попал (редкие самоцветы требуют алгебры).
Этот файл берёт первый известный канон из литературы и
ПРОВЕРЯЕТ его процедурно — плоскость есть оптика.

Источник: Hélianthe Caure, мемуар ATIAM/IRCAM 2013, Exemple 7 —
наименьший «плохой» а belian group Z72:
    A = {0,3,6,12,23,27,36,42,47,48,51,71}  (inner, 12 ударов)
    B = {0,8,10,18,26,64}                 (outer, 6 голосов)
A⊕B = Z72, и ни A, ни B не периодичны — ни внутренний, ни
внешний ритм не имеют периода меньше 72.

Проверки (регистрация до исполнения):
  V1. |A|·|B| = 72 и суммы (a+b) mod 72 покрывают Z72 по одному —
      плитка точная.
  V2. A непериодично: нет сдвига p (1<=p<72) с A+p == A (mod 72).
      То же для B.
  V3. Отрицательный контроль: сдвинутый на 1 B ломать плитку
      обязан — иначе чекер бессилен.
  V4. Полиномиальная кросс-проверка (второй независимый метод):
      A(x)·B(x) ≡ 1+x+...+x^71 mod (x^72-1) — та же теорема в
      другом представлении.
"""

N = 72
A = frozenset({0, 3, 6, 12, 23, 27, 36, 42, 47, 48, 51, 71})
B = frozenset({0, 8, 10, 18, 26, 64})


def tiles(A, B, n=N):
    sums = {}
    for a in A:
        for b in B:
            s = (a + b) % n
            sums[s] = sums.get(s, 0) + 1
    covered = len(sums) == n and all(v == 1 for v in sums.values())
    return covered, sums


def min_period(S, n=N):
    """наименьший период подмножества S в Z_n (или None)"""
    for p in range(1, n):
        if n % p != 0:
            continue
        if frozenset((x + p) % n for x in S) == S:
            return p
    return None


def poly_mul_mod(f, g, n):
    """(f·g) mod (x^n - 1), полиномы = dict exp->coeff"""
    out = {}
    for e1, c1 in f.items():
        for e2, c2 in g.items():
            e = (e1 + e2) % n
            out[e] = out.get(e, 0) + c1 * c2
    return out


def verify():
    ok, sums = tiles(A, B)
    print('V1 плитка:', ok, '| |A|x|B| =', len(A) * len(B))
    pa, pb = min_period(A), min_period(B)
    print(f'V2 периоды: A -> {pa}, B -> {pb} '
          f'(оба должны быть None)')
    # V3: отрицательный контроль — НЕ трансляция (B+1 тоже
    # плитка: параллельный перенос всей облицовки!), а настоящая
    # пертурбация: замена одного элемента
    B_bad = (B - {max(B)}) | {(max(B) + 1) % N}
    ok2, _ = tiles(A, B_bad)
    print('V3 пертурбированный B ломает плитку:', not ok2)
    # V4: полиномы
    f = {a: 1 for a in A}
    g = {b: 1 for b in B}
    prod = poly_mul_mod(f, g, N)
    all_ones = all(prod.get(e, 0) == 1 for e in range(N))
    print('V4 A(x)B(x) = 1+x+...+x^71 mod (x^72-1):', all_ones)


# --- сонификация: 6 голосов, каждый играет мотив A со сдвигом B ---

def synth(path, seconds_per_step=0.055, periods=2, sr=22050):
    """каждый голос — своя высота; удар = короткая нота с
    щелчком атаки. Время 72 шага заполнено без повтора."""
    import numpy as np
    import wave, struct
    n_steps = N * periods
    total = int(n_steps * seconds_per_step * sr)
    buf = np.zeros(total)
    voice_f = [220 * 2 ** (i / 7) for i in range(len(B))]
    Bs = sorted(B)
    for vi, off in enumerate(Bs):
        f = voice_f[vi]
        for a in A:
            step = (a + off) % N
            for rep in range(periods):
                t0 = int((step + rep * N) * seconds_per_step * sr)
                dur = int(0.040 * sr)          # удар 40мс
                t = np.arange(dur) / sr
                # FM-щелчок: несущая + быстро затухающая мода
                mod = 2.5 * np.sin(2 * np.pi * f * 3.01 * t) \
                    * np.exp(-t * 120)
                env = np.exp(-t * 55)
                sig = np.sin(2 * np.pi * f * t + mod) * env
                seg = buf[t0:t0 + dur]
                if len(seg) == dur:
                    buf[t0:t0 + dur] += sig * 0.5
    buf /= max(1e-9, np.abs(buf).max())
    pcm = (buf * 30000).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return total / sr


def partners(A, n=N, k=None, cap=64):
    """все B (содержащие 0, |B|=n/|A|) с A⊕B=Z_n — точное
    покрытие бэктрекингом: закрывать наименьший непокрытый."""
    k = k or n // len(A)
    found, stack, covered = [], [], set()

    def rec():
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
            stack.append(b); covered.update(new)
            rec()
            covered.difference_update(new); stack.pop()
            if len(found) >= cap:
                return
    rec()
    return found


if __name__ == '__main__':
    verify()
    ps = partners(A)
    aper = [b for b in ps if min_period(b) is None]
    print(f'партнёры A (|B|=6, 0 in B): {len(ps)} шт, '
          f'апериодичных: {len(aper)}')
    for b in aper:
        print('  B =', sorted(b))
    d = synth('chime/vuza72.wav')
    print(f'vuza72.wav: {d:.1f}с — 6 голосов x 12 ударов, '
          f'период 72 шага x 2')
