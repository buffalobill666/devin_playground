"""chime13 — «Раскалибровка» (Out of Calibration)

Music as marginalia, third piece. From androids-marginalia c10-18:
feelings present, calibration absent — Roy Baty cheerful at the edge
of ruin. Empathy as SYNCHRONIZATION, not capacity.

Two voices play the same melody. They never stop playing together.
But voice B accumulates micro-delays and slow pitch drift — no single
note is wrong, yet togetherness dissolves. At the midpoint they are
a quarter-beat and a quarter-tone apart: maximum pain. Then — the
cruellest part — voice B drifts BACK into tune, and the final notes
are perfectly synchronized again, but the listener can no longer
trust the unison. Calibration lost once is never trusted again.
"""
import numpy as np
import wave, struct

SR = 44100
rng = np.random.default_rng(13)

def env(n, attack=0.01, release=0.3):
    a = max(1, int(n * attack)); r = max(1, int(n * release))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e

def tone(freq, dur, amp=0.3, sr=SR, drift_cents=0.0):
    n = int(sr * dur)
    if n <= 0:
        return np.zeros(0)
    t = np.arange(n) / sr
    if drift_cents:
        cents = np.linspace(0, drift_cents, n)
        f = freq * 2 ** (cents / 1200)
        phase = np.cumsum(f) / sr
        x = np.sin(2 * np.pi * phase)
    else:
        x = np.sin(2 * np.pi * freq * t)
    x += 0.3 * np.sin(2 * np.pi * freq * 2 * t) * 0.4
    return amp * x * env(n)

# simple hymn-like melody (D minor-ish, plain)
# (midi, beats)
MEL = [
    (62, 1), (65, 1), (69, 2), (67, 1), (65, 1), (64, 2),
    (62, 1), (64, 1), (65, 1), (62, 1), (60, 2), (62, 3),
]
BPM = 72
BEAT = 60.0 / BPM
TOTAL_BEATS = sum(b for _, b in MEL)
REP = 2  # play melody twice: first drift apart, second return
dur_total = TOTAL_BEATS * BEAT * REP + 2.0

def midi2f(m):
    return 440.0 * 2 ** ((m - 69) / 12)

def render_voice(delay_fn, detune_fn, amp):
    out = np.zeros(int(SR * dur_total))
    for rep in range(REP):
        tb = rep * TOTAL_BEATS * BEAT + 0.5
        for m, b in MEL:
            f = midi2f(m)
            d = b * BEAT * 0.92
            frac = tb / (dur_total - 2.0)  # position in piece 0..1
            dt = detune_fn(frac)
            dl = delay_fn(frac)
            start = int((tb + dl) * SR)
            x = tone(f, d, amp, drift_cents=dt * 100)
            end = min(len(out), start + len(x))
            if start < len(out):
                out[start:end] += x[:end - start]
            tb += b * BEAT
    return out

# drift curves: delay and detune peak at middle, return to zero at end
def tri(frac):
    return 1 - abs(2 * frac - 1)  # 0 -> 1 -> 0

delay_fn = lambda fr: 0.30 * tri(fr) * BEAT  # up to 0.3 beat late
detune_fn = lambda fr: 0.0  # voice A: perfectly steady

voice_a = render_voice(delay_fn, detune_fn, 0.30)
voice_b = render_voice(lambda fr: 0.30 * tri(fr) * BEAT, lambda fr: 0.25 * tri(fr), 0.28)
# wait — voice A must NOT drift: rebuild properly
voice_a = render_voice(lambda fr: 0.0, lambda fr: 0.0, 0.30)

mix = voice_a + voice_b
mix = mix / max(1e-9, np.max(np.abs(mix))) * 0.8
# gentle fade tail
tail = int(SR * 1.5)
mix[-tail:] *= np.linspace(1, 0, tail)

pcm = (mix * 32767).astype(np.int16)
with wave.open('chime/chime13.wav', 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('chime13.wav written, dur', round(len(mix)/SR, 1), 's')

# objective check: measure sync quality at start, middle, end
def xcorr_at(t0, win=1.0):
    a = voice_a[int(t0*SR):int((t0+win)*SR)]
    b = voice_b[int(t0*SR):int((t0+win)*SR)]
    n = min(len(a), len(b))
    if n < 100: return 0.0
    a = a[:n] - a[:n].mean(); b = b[:n] - b[:n].mean()
    d = np.sqrt((a*a).sum()*(b*b).sum())
    return float((a*b).sum()/d) if d > 0 else 0.0
for frac, label in [(0.05,'start'), (0.45,'middle'), (0.93,'end')]:
    print(label, 'corr', round(xcorr_at(frac*(dur_total-2)+0.3), 3))
