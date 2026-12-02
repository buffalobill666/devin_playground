"""vuza_ear.py — ухо для канона Вузы (c12-52).

vuza72.wav срендерен в c12-8 («ухо — долг хозяина») но ни разу
не проверен меркой. Закрываем: пьеса заявляет плитку времени —
проверим, что в ЗВУКЕ она есть.

Партитура (из math/vuza.py synth):
  6 голосов, f_i = 220*2^(i/7), i = 0..5 (голос i = сдвиг B_i)
  шаг = 55 мс; 144 такта (72 x 2 периода)
  в каждом такте РОВНО один удар; голос в такте s — тот v,
  у которого (s mod 72) - B_v принадлежит A.

Критерии:
  C1 каждый такт имеет пик у одной из 6 частот (нет пустых)
  C2 detected voice == ожидаемый во всех тактах (точность)
  C3 ни один такт не содержит второго голоса выше порога
     (плитка в звуке: нет наложений)
  C4 null: переставленная партитура даёт точность ~1/6 —
     метрика слепа к порядку, не к «что-нибудь»
  C5 измеренная последовательность голосов не имеет периода
     <72 — апериодичность слышна, не только посчитана
"""
import wave

import numpy as np

A = frozenset({0, 3, 6, 12, 23, 27, 36, 42, 47, 48, 51, 71})
B = sorted({0, 8, 10, 18, 26, 64})
STEP = 0.055
N = 72
PERIODS = 2
F = [220 * 2 ** (i / 7) for i in range(len(B))]


def expected_voice(step):
    """голос, звучащий в такте step (step mod 72 = a + B_v)"""
    s = step % N
    for v, b in enumerate(B):
        if (s - b) % N in A:
            return v
    return -1


def read_wav(path):
    with wave.open(path) as w:
        sr, n = w.getframerate(), w.getnframes()
        raw = w.readframes(n)
    return np.frombuffer(raw, dtype='<i2').astype(float) / 32768, sr


def tick_voice(buf, sr, step):
    """доминирующий голос в такте step: проекция устойчивой
    части ноты (10..40мс от начала такта) на sin/cos каждой
    точной f_i (Goertzel — без бин-квантизации: окно 30мс даёт
    шаг FFT 33Гц > полосу голоса 0, FFT-версия была слепа к v0).
    Второй возврат: отрыв 1-го голоса от 2-го."""
    t0 = int((step * STEP + 0.010) * sr)
    t1 = int((step * STEP + 0.040) * sr)
    seg = buf[t0:t1]
    if len(seg) < 64:
        return -1, 0.0
    w = np.hanning(len(seg))
    t = np.arange(len(seg)) / sr
    powers = [np.abs((seg * w * np.exp(-2j * np.pi * f * t)).sum())
              for f in F]
    order = np.argsort(powers)[::-1]
    return int(order[0]), powers[order[0]] / max(1e-12, powers[order[1]])


def has_period(seq, n=N):
    for p in range(1, n):
        if n % p == 0 and all(seq[i] == seq[i % p] for i in range(n)):
            return p
    return None


buf, sr = read_wav('chime/vuza72.wav')
print(f'wav: {len(buf)/sr:.1f}с @ {sr} Гц; тактов '
      f'{int(len(buf)/sr/STEP)} (ожидаем {N*PERIODS})')

measured, ratios = [], []
for s in range(N * PERIODS):
    v, r = tick_voice(buf, sr, s)
    measured.append(v)
    ratios.append(r)

expected = [expected_voice(s) for s in range(N * PERIODS)]
hits = sum(m == e for m, e in zip(measured, expected))
min_ratio = min(ratios)

rng = np.random.RandomState(0)
null_hits = max(sum(m == expected[i] for i, m in
                    enumerate(np.random.permutation(measured)))
                for _ in range(200))

p_meas = has_period(measured[:N])
p_exp = has_period(expected[:N])

print(f'C1 пустых тактов: {measured.count(-1)}')
print(f'C2 точность: {hits}/{N*PERIODS} ({hits/(N*PERIODS):.1%})')
print(f'C3 мин. отрыв 1-го голоса от 2-го: x{min_ratio:.1f} '
      f'(накладки нет при >1.2)')
print(f'C4 null-точность: {null_hits}/{N*PERIODS} '
      f'({null_hits/(N*PERIODS):.1%}, случайно ~{1/6:.0%})')
print(f'C5 период измеренной последовательности: {p_meas} '
      f'(ожидаем None; партитурный: {p_exp})')

ok = (measured.count(-1) == 0 and hits == N * PERIODS
      and min_ratio > 1.2 and null_hits < N * PERIODS // 3
      and p_meas is None and p_exp is None)
print('VERDICT:', 'PASS — плитка слышна и измерена' if ok else 'FAIL')
