"""chime21 «Коса» — коса-инструмент, против косы-плетения chime19.

Омоним как музыкальная форма: одно слово — две пьесы. Там нити
переплетались медленно; здесь клинок свистит и срезает.

Физика замаха: свист клинка — шум в узкой полосе, центр которой
летит дугой вверх-вниз за полуоборот; амплитуда следует замаху —
медленный разгон, резкий обрыв. Срез — короткий щелчок и шорох
падающей травы. Замахи идут с человеческой неровностью пауз
(урок chime17: машина не умеет прерываться, косарь умеет).
Косарь устает — дуга свиста медленно сползает вниз; клинок
не устаёт — срезы остаются острыми до конца.
"""
import math
import random
import struct
import wave

SR = 44100
random.seed(21)

# шумовой источник — длинный буфер, читаем с разных мест
noise = [random.uniform(-1, 1) for _ in range(SR * 2)]


def bandpass(x, f, q=8.0):
    """Простой резонансный бiquad bandpass, f — центр в Гц."""
    w = 2 * math.pi * f / SR
    alpha = math.sin(w) / (2 * q)
    cw = math.cos(w)
    b0, a0 = alpha, 1 + alpha
    a1, a2 = -2 * cw, 1 - alpha
    b0 /= a0
    a1 /= a0
    a2 /= a0
    y = []
    x1 = x2 = y1 = y2 = 0.0
    for xn in x:
        yn = b0 * xn - a1 * y1 - a2 * y2
        y.append(yn)
        x2, x1 = x1, xn
        y2, y1 = y1, yn
    return y


def swing(duration, f_low, f_high, seed_off, fatigue=0.0):
    """Один замах: дуга свиста вверх-вниз, обрыв на срезе."""
    n = int(SR * duration)
    src = noise[seed_off:seed_off + n]
    if len(src) < n:
        src = (noise * 3)[:n]
    out = []
    # траектория: половина синуса — центр полосы дугой
    for i in range(n):
        t = i / n
        arc = math.sin(math.pi * t)            # 0→1→0
        f = f_low + (f_high - f_low) * arc
        f *= (1 - fatigue * t)                  # усталость сползает
        # амплитуда замаха: разгон к середине, обрыв после 0.86
        amp = math.sin(math.pi * min(t / 0.86, 1.0)) ** 1.5
        if t > 0.86:
            amp *= max(0.0, 1 - (t - 0.86) / 0.03)  # срез — резкий обрыв
        out.append((src[i], f, amp))
    # фильтруем кусками с движущимся центром: честная дуга
    res = [0.0] * n
    chunk = 256
    pos = 0
    while pos < n:
        end = min(pos + chunk, n)
        xs = [s for s, _, _ in out[pos:end]]
        f_mid = sum(f for _, f, _ in out[pos:end]) / len(xs)
        ys = bandpass(xs, f_mid)
        for k, y in enumerate(ys):
            res[pos + k] = y * out[pos + k][2]
        pos = end
    return res


def cut_click():
    """Срез: щелчок 25мс + шорох падения 250мс затухающий."""
    n_click = int(SR * 0.025)
    n_rustle = int(SR * 0.25)
    out = []
    for i in range(n_click):
        out.append(random.uniform(-1, 1) * math.exp(-i / (SR * 0.004)))
    for i in range(n_rustle):
        v = random.uniform(-1, 1) * 0.3 * math.exp(-i / (SR * 0.06))
        # шорох падает по высоте — простое проседание амплитуды шума
        v *= (1 - i / n_rustle)
        out.append(v)
    return out


piece = []
# вступление: одиночный пробный замах
plan = [(2.0, 900, 2600)]
# основная работа: 9 замахов, усталость растёт
for k in range(9):
    plan.append((1.8 + random.uniform(-0.1, 0.15), 900, 2600))

fatigue_step = 0.028
for idx, (dur, flo, fhi) in enumerate(plan):
    fat = fatigue_step * max(0, idx - 1)
    piece.extend(swing(dur, flo * (1 - fat), fhi * (1 - fat),
                       random.randint(0, SR), fatigue=fat * 0.4))
    piece.extend(cut_click())
    # пауза — человеческая неровность; чем усталее, тем длиннее
    pause = random.uniform(0.3, 1.1) + fat * 2.2
    if idx == len(plan) - 1:
        pause = 2.5  # последняя — косарь стоит над скошенным
    piece.extend([0.0] * int(SR * pause))

# нормализация и запись
peak = max(abs(v) for v in piece) or 1.0
scale = 0.86 / peak
with wave.open('chime21.wav', 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(b''.join(struct.pack('<h', int(max(-1, min(1, v * scale)) * 32767))
                           for v in piece))
print(f'chime21.wav: {len(piece)/SR:.1f}s')
