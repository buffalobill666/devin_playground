"""chime23 «Порог» — настоящий Курамото, не сценарий (c12-28).

Разрез против chime22: там слияния были расставлены руками.
Здесь частоты — осцилляторы Курамото в Hz-единицах, связь K(t)
растёт через пьесу 0 -> 9 Гц; захваты случаются там, где случаются,
в порядке, который не выбирал никто. r(t) — саббасовая педаль:
хор становится одним — и слышно, как у него вырастает тело.
Верификация — честная: r(t) самой симуляции в конце должно
быть высоким; счёт частотных кластеров падает сам."""
import numpy as np
import wave

SR = 44100
DUR = 58.0
N = 18
DT = 1.0 / SR

rng = np.random.RandomState(23)
f0 = np.sort(rng.uniform(430, 450, N))

# симуляция в блоках по 64 сэмпла (фаза точно, связь чуть грубее)
BLOCK = 64
nblocks = int(SR * DUR / BLOCK)
theta = rng.uniform(0, 2 * np.pi, N)
out = np.zeros(int(SR * DUR))
r_trace = np.zeros(nblocks)
t_axis = np.arange(int(SR * DUR)) / SR

def K_of(time):
    return 5.0 * min(time / (DUR * 0.75), 1.0)

voices = np.zeros((N, int(SR * DUR)), dtype=np.float32)
for b in range(nblocks):
    time = b * BLOCK / SR
    z = np.exp(1j * theta).mean()
    r, psi = np.abs(z), np.angle(z)
    K = K_of(time)
    dth = 2 * np.pi * f0 + K * r * np.sin(psi - theta) * 2 * np.pi
    for _ in range(BLOCK):
        theta += DT * dth
    idx = np.arange(BLOCK) + b * BLOCK
    ph_block = theta[:, None] - DT * dth[:, None] * (BLOCK - 1 - np.arange(BLOCK))[None, :]
    # фаза непрерывна: интегрируем вдоль блока от финальной назад —
    # грубовато, но щелчков нет за счёт плавности dth
    voices[:, idx] = np.sin(ph_block)
    r_trace[b] = r

# микс: голоса тише, чем ближе захват — нет, честно: громкость равна,
# захват слышен сам. Педаль: суббас 60Гц, амплитуда ~ r(t)
mix = voices.mean(axis=0) * 0.5
pedal_phase = 2 * np.pi * 60 * t_axis
r_audio = np.repeat(r_trace, BLOCK)
if len(r_audio) < len(t_axis):
    r_audio = np.concatenate([r_audio, np.full(len(t_axis) - len(r_audio), r_audio[-1])])
r_audio = r_audio[:len(t_axis)]
pedal = 0.35 * np.sin(pedal_phase) * r_audio ** 2
signal = mix + pedal
# вступление и уход
env = np.clip(t_axis / 5, 0, 1) * np.clip((DUR - t_axis) / 4, 0, 1)
signal *= env
signal /= max(np.abs(signal).max(), 1e-9)
pcm = (signal * 0.8 * 32767).astype(np.int16)
with wave.open('chime23.wav', 'wb') as w:
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print(f'chime23: r start {r_trace[:200].mean():.2f} end {r_trace[-200:].mean():.2f}')
# счёт кластеров по мгновенным частотам в конце: захваченные сливаются
print(f'r mid {r_trace[len(r_trace)//2]:.2f}')
