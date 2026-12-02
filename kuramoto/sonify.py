"""sonify.py — chime24: захват как событие, не сценарий (c12-41).

Пьеса = прямой рендер модели из phase_probe: 18 голосов
430..449.6 Гц в цепочке по спектру, связь K(t) движет форму:

  0-8с    K=0       18 голосов, чистое биение
  8-48с   K 0->8    слияния — слышимые «щелчки» пар в унисон
  48-62с  K=8       удержание: один блок + аутсайдеры
  62-75с  K 8->0    распад — голоса расходятся обратно

Никакой нарисованной полифонии: единственные ноты — f0,
единственная драматургия — динамика связи. Панорама — голоса
разложены по частоте L->R, слияния слышны как схлопывание
пространства.

Verify-first встроен: во время рендера та же оконная мерка
(кластеры за 2с + захваченные пары) пишется в chain18_score.csv —
это партитура-протокол, с которой сверится verify_audio.py
(пики спектра WAV должны совпасть с кластерами модели).
"""
import numpy as np

SR = 44100
N = 18
BLOCK = 45            # ~1 кГц обновления связи
rng = np.random.RandomState(23)
f0 = np.sort(rng.uniform(430, 450, N))


def K_of(t):
    if t < 8:
        return 0.0
    if t < 48:
        return 8.0 * (t - 8) / 40.0
    if t < 62:
        return 8.0
    if t < 75:
        return 8.0 * (1 - (t - 62) / 13.0)
    return 0.0


T_END = 82.0
theta = rng.uniform(0, 2 * np.pi, N)
pan = np.linspace(-1, 1, N)          # -1 лево, +1 право
lgain = np.sqrt((1 - pan) / 2)
rgain = np.sqrt((1 + pan) / 2)

left = np.zeros(int(T_END * SR))
right = np.zeros(int(T_END * SR))
tt = np.arange(BLOCK) / SR

score_rows = []
th_mark = theta.copy()
t_mark = 0.0
pos = 0
while pos < len(left):
    t = pos / SR
    K = K_of(t)
    coupling = np.zeros(N)
    coupling[:-1] += np.sin(theta[1:] - theta[:-1])
    coupling[1:] += np.sin(theta[:-1] - theta[1:])
    inst = f0 + K * coupling                    # мгновенная частота, Гц
    blk = np.sin(theta[:, None] + 2 * np.pi * inst[:, None] * tt[None, :])
    n = min(BLOCK, len(left) - pos)
    left[pos:pos + n] += (blk[:, :n] * lgain[:, None]).sum(axis=0)
    right[pos:pos + n] += (blk[:, :n] * rgain[:, None]).sum(axis=0)
    theta += 2 * np.pi * inst * (n / SR)
    pos += n

    # партитура-протокол каждые 2 с
    if t - t_mark >= 2.0:
        wf = (theta - th_mark) / (2 * np.pi * (t - t_mark))
        swf = np.sort(wf)
        nclust = 1 + int((np.diff(swf) > 0.1).sum())
        dph = np.diff(theta)
        score_rows.append((round(t, 1), round(K, 2), nclust))
        th_mark = theta.copy()
        t_mark = t

peak = max(np.abs(left).max(), np.abs(right).max())
gain = 0.9 / peak
stereo = np.stack([left * gain, right * gain], axis=1)

import wave
pcm = (stereo * 32767).astype('<i2')
with wave.open('chain18.wav', 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())

with open('chain18_score.csv', 'w') as f:
    f.write('t,K,clusters\n')
    for row in score_rows:
        f.write(','.join(map(str, row)) + '\n')

print(f'chain18.wav: {T_END:.0f}s stereo, peak {peak:.2f}')
print('score (t,K,clusters):')
for row in score_rows:
    print(' ', row)
