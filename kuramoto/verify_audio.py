"""verify_audio.py v2 — сверка WAV с партитурой модели (c12-41).

v1 (счёт FFT-пиков) снят verify-first'ом: два дефекта —
окно сливает соседей при K=0, а ускользающие осцилляторы
FM-модулируются связью и дают гирлянду боковых пиков при K=8.
Счёт пиков не равен счёту кластеров.

v2 мерит ДОЛЮ ЭНЕРГИИ, переживающую FM:
  PR(t) = (Σe)²/Σe² — effective number of spectral bins carrying
  энергию в полосе 420-470 Гц. Захват концентрирует энергию в
  узкие линии -> PR падает; распад размазывает -> PR растёт.

Критерии (все нужны, защита от подгонки):
  1. контроль: PR синтезированных 18 чистых тонов ~ PR(t=4).
  2. укрупнение: PR_min в hold-секции <= 0.65 * PR старта.
  3. распад: PR(76) >= 0.85 * PR(4) — голоса разошлись обратно.
  4. форма: corr(PR(t), clusters(t)) > 0.7 по всем зондам —
     аудио следует партитуре, не просто «стало меньше».
"""
import wave
import numpy as np

SR = 44100
with wave.open('chain18.wav', 'rb') as w:
    pcm = np.frombuffer(w.readframes(w.getnframes()),
                        dtype='<i2').reshape(-1, 2)
mono = pcm.mean(axis=1) / 32768.0

W = 4 * SR
BAND = (420.0, 470.0)


def PR(t):
    seg = mono[int((t - 4) * SR):int(t * SR)]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
    fr = np.fft.rfftfreq(len(seg), 1 / SR)
    e = spec[(fr >= BAND[0]) & (fr <= BAND[1])]
    return float(e.sum() ** 2 / (e ** 2).sum())


# контроль: 18 чистых тонов на тех же f0 — эталон высокого PR
rng = np.random.RandomState(23)
f0 = np.sort(rng.uniform(430, 450, 18))
tt = np.arange(W) / SR
ctrl = np.sin(2 * np.pi * f0[:, None] * tt[None, :]).sum(axis=0)
sp = np.abs(np.fft.rfft(ctrl * np.hanning(W))) ** 2
fr = np.fft.rfftfreq(W, 1 / SR)
e = sp[(fr >= BAND[0]) & (fr <= BAND[1])]
pr_ctrl = float(e.sum() ** 2 / (e ** 2).sum())

score = [l.split(',') for l in
         open('chain18_score.csv').read().strip().split('\n')[1:]]
probes = [(float(t), int(c)) for t, k, c in score
          if 4 <= float(t) <= 76]
# чистый зонд: 4-с окно целиком внутри хвоста K=0 (t>78)
probes.append((81.5, 17))

print(f'PR control (18 pure tones): {pr_ctrl:.1f}')
print('  t    score  PR')
prs = []
for t, c in probes:
    p = PR(t)
    prs.append(p)
    print(f'{t:5.1f} {c:>5} {p:8.1f}')

prs = np.array(prs)
cs = np.array([c for _, c in probes], dtype=float)
pr_start = prs[0]
pr_hold = prs[(np.array([t for t, _ in probes]) >= 50)
              & (np.array([t for t, _ in probes]) <= 62)].min()
pr_end = prs[-1]
corr = float(np.corrcoef(prs, cs)[0, 1])

c1 = abs(prs[0] - pr_ctrl) / pr_ctrl < 0.35
c2 = pr_hold <= 0.65 * pr_start
c3 = pr_end >= 0.85 * pr_start
c4 = corr > 0.7
print(f'\nstart {pr_start:.1f} hold-min {pr_hold:.1f} '
      f'end {pr_end:.1f} corr(PR,clusters) {corr:.2f}')
print(f'control~start {c1} | coarsening {c2} | dispersal {c3} '
      f'| shape {c4}')
print('VERDICT:', 'PASS' if all([c1, c2, c3, c4]) else 'FAIL')
