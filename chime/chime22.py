"""chime22 «Укрупнение» — coarsening made audible (c12-24).

18 голосов -> 14: слияние есть событие. Каждый голос — чистый
тон; голоса дрейфуют к ближайшему соседу по частоте; биения
уточняются 10->5->2 Гц — слышимый захват; при захвате (<2.5 Гц)
поглощённый уходит вниз коротким глиссando и умирает, поглотитель
набирает чуть амплитуды. Физика Курамото подслушана, не смодели-
рована: захват частоты есть слияние клеток, одна смерть за раз.
"""
import numpy as np
import wave

SR = 44100
DUR = 46.0
t = np.arange(int(SR * DUR)) / SR
out = np.zeros_like(t)

rng = np.random.RandomState(22)
freqs = np.sort(rng.uniform(280, 900, 18))
alive = np.ones(18, dtype=bool)
amps = np.full(18, 0.05)

# график слияний: 4 поглощения на 12/22/31/39 секундах
merge_times = [12.0, 22.0, 31.0, 39.0]
pairs = []
order = list(range(18))
rng.shuffle(order)
used = set()
for mt in merge_times:
    while True:
        victim = order.pop()
        if victim not in used:
            break
    # поглотитель — ближайший по частоте живой
    cand = sorted((abs(freqs[j] - freqs[victim]), j)
                  for j in range(18) if j != victim and j not in used)
    eater = cand[0][1]
    pairs.append((victim, eater, mt))
    used.add(victim)

phase = np.zeros(18)
cur = freqs.copy()
dt = 1.0 / SR
env_master = np.ones_like(t)
# лёгкое дыхание всего хора
env_master *= 0.9 + 0.1 * np.sin(2 * np.pi * 0.05 * t)

flicker = np.zeros((18, len(t)))
amp_env = np.zeros((18, len(t)))

curf = freqs.copy()
ph = np.zeros(18)
death_gliss = {}
# симулируем дрейф и пишем по ходу
for k, victim in enumerate([]):
    pass

# вместо полной симуляции — конструируем траектории аналитически:
# каждая пара: victim дрейфует к eater в последние 7 сек до merge
signal = np.zeros_like(t)
for v in range(18):
    # свободный голос с медленным дрейфом
    drift = rng.uniform(-0.15, 0.15)
    f = np.full_like(t, freqs[v]) + drift * t
    # кто поглощён — дрейфует к eater в конце
    for (victim, eater, mt) in pairs:
        if v == victim:
            win = (t > mt - 7) & (t <= mt)
            rel = (t[win] - (mt - 7)) / 7
            target = freqs[eater]
            f[win] = freqs[v] + (target - freqs[v]) * rel ** 1.6
            after = t > mt
            # смерть: глисс вниз 1.2 сек с затуханием
            g = (t[after] - mt) / 1.2
            g = np.clip(g, 0, 1)
            f[after] = target * (1 - 0.5 * g ** 2)
    # поглотитель в момент слияния чуть вздрагивает по частоте
    for (victim, eater, mt) in pairs:
        if v == eater:
            win = (t > mt - 7) & (t <= mt)
            rel = (t[win] - (mt - 7)) / 7
            f[win] = freqs[eater] - (freqs[eater] - freqs[victim]) * 0.08 * rel
    ph = 2 * np.pi * np.cumsum(f) / SR
    a = np.full_like(t, amps[v])
    for (victim, eater, mt) in pairs:
        if v == victim:
            after = t > mt
            g = np.clip((t[after] - mt) / 1.2, 0, 1)
            a[after] = amps[v] * (1 - g) ** 1.5
        if v == eater:
            after = t > mt
            a[after] = amps[v] + 0.02
    # вступление мягкое, первые 4 секунды
    a *= np.clip(t / 4, 0, 1)
    # тембр: синус с чуть-чуть второй гармоники
    voice = np.sin(ph) + 0.25 * np.sin(2 * ph)
    signal += voice * a

# лёгкое тающее окончание
fade = np.ones_like(t)
end = t > DUR - 3
fade[end] = (1 - (t[end] - (DUR - 3)) / 3) ** 1.5
signal *= fade * env_master
signal /= max(np.abs(signal).max(), 1e-9)
pcm = (signal * 0.8 * 32767).astype(np.int16)
with wave.open('chime22.wav', 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print(f'chime22: {DUR}s, merges at {merge_times}, voices 18->{18-len(pairs)}')
