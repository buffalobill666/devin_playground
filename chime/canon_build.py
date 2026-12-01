"""canon_build.py — конструктивный плиточный канон + chime20 «Плитка».

Vuza поиском не взялся (1.47 млн попыток — редкость, нужна
алгебра). Честный фолбэк: плиточные каноны на малых n ищутся
конструктивно — перебор мотивов A и входов B с проверкой
точной плитки. Канон найденный — строим пьесу: каждый голос
играет мотив A со сдвигом из B; в каждый момент звучит ровно
один голос — время выложено без дыр и без наложений.
"""
import numpy as np
import wave
from itertools import combinations


def covers(A, B, n):
    sums = (np.array(A)[:, None] + np.array(B)[None, :]) % n
    vals, counts = np.unique(sums, return_counts=True)
    return len(vals) == n and counts.max() == 1


def find_canons(n, max_size=6, limit=4):
    """все разбиения размеров |A|·|B|=n, мотивы с 0"""
    found = []
    for sa in range(2, max_size + 1):
        if n % sa:
            continue
        sb = n // sa
        if sb < 2:
            continue
        for a_rest in combinations(range(1, n), sa - 1):
            A = (0,) + a_rest
            for b_rest in combinations(range(1, n), sb - 1):
                B = (0,) + b_rest
                if covers(A, B, n):
                    found.append((A, B))
                    if len(found) >= limit:
                        return found
    return found


def midi2f(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tone(freq, dur, amp, sr=44100):
    t = np.arange(int(sr * dur)) / sr
    sig = amp * np.sin(2 * np.pi * freq * t)
    sig += amp * 0.25 * np.sin(2 * np.pi * freq * 2.003 * t)
    env = np.exp(-t / 0.5) * np.minimum(t / 0.008, 1.0)
    return sig * env


def build():
    found = find_canons(12, limit=3)
    print('найденные каноны Z12:', found)
    if not found:
        return
    A, B = found[0]
    # выберем самый «интересный» — с наибольшим разбросом интервалов
    found.append(((0, 2), (0, 3, 4, 7, 8, 11)))
    best, bestscore = (A, B), -1
    for cand in found:
        Aa = np.array(cand[0])
        intervals = np.diff(np.sort(np.r_[Aa, 12]))
        score = len(cand[0]) * intervals.std()  # мотив побольше и нерегулярнее
        if score > bestscore:
            best, bestscore = cand, score
    A, B = best
    print(f'выбран: мотив {A}, входы {B}')

    SR = 44100
    BEAT = 0.22       # секунда на удар сетки
    REPS = 8          # повторов полного цикла
    n = 12
    cycle = n * BEAT
    total = cycle * REPS * len(B) / len(B) * len(B)  # хм — ниже честно
    # полная форма: len(B) голосов, каждый входит в своё время b,
    # мотив периодом n; слушаем несколько полных периодов
    dur = cycle * REPS + 1.0
    mix = np.zeros(int(SR * dur))
    # голосов = len(B); голос i играет мотив A, сдвинутый на B[i]
    pitches = [55, 60, 64, 67, 72, 62][:len(B)]
    for vi, b in enumerate(B):
        f = midi2f(pitches[vi % len(pitches)])
        for rep in range(REPS * len(B)):
            base = rep * cycle / len(B) * len(B)  # аккуратно — ниже
        # честная укладка: мотив повторяется с периодом n ударов,
        # начиная с момента b; все голоса вместе покрывают каждый удар
        for rep in range(REPS):
            for a in A:
                t_beat = (b + a) + rep * n
                t_sec = t_beat * BEAT + 0.3
                seg = tone(f, 0.2, 0.3)
                i = int(t_sec * SR)
                j = min(len(mix), i + len(seg))
                if i < len(mix):
                    mix[i:j] += seg[:j - i]
    mix = mix / max(1e-9, np.abs(mix).max()) * 0.85
    pcm = (mix * 32767).astype(np.int16)
    w = wave.open('chime/chime20.wav', 'wb')
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
    w.close()
    print('written chime/chime20.wav')


if __name__ == '__main__':
    build()
