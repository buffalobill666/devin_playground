"""chime14 — «Вместе, без помощи» (Together, Without Help)

Music as marginalia, fourth piece. From androids-marginalia c10-30:
Mercer's revelation — no salvation, no justification, only company
in the unfixable. 'You will be forced to do wrong wherever you go.'

A lone voice climbs laboriously upward — a slow ascending line that
NEVER resolves: each phrase ends a semitone short of rest. Stones
fall (low strikes) at irregular intervals. Then other voices enter —
one by one. They do NOT make the climb easier: the melody does not
lighten, quicken, or resolve. They simply climb alongside, each
slightly different in timbre and tempo, never in unison. The piece
ends exactly where it began harmonically — nothing is fixed —
but the last phrase is climbed by five voices instead of one.
Company changes nothing except the number of climbers.
"""
import numpy as np
import wave

SR = 44100

def env(n, attack=0.02, release=0.35):
    a = max(1, int(n * attack)); r = max(1, int(n * release))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e

def voice_note(freq, dur, amp, sr=SR, detune_cents=0.0, breath=0.0):
    n = int(sr * dur)
    t = np.arange(n) / sr
    f = freq * 2 ** (detune_cents / 1200)
    x = np.sin(2 * np.pi * f * t)
    x += 0.25 * np.sin(2 * np.pi * f * 2.0 * t)
    if breath:
        x += breath * np.random.default_rng(int(freq * 7) % 2**31).standard_normal(n) * env(n)
    return amp * x * env(n)

def stone(t0, out, amp=0.32):
    """low irregular strike — the stones thrown at Mercer"""
    n = int(SR * 0.5)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * 55 * t) * np.exp(-t * 9)
    x += 0.6 * np.sin(2 * np.pi * 82 * t) * np.exp(-t * 14)
    start = int(t0 * SR)
    end = min(len(out), start + n)
    out[start:end] += amp * x[:end - start]

# the climbing line: rises by whole tones, ends a semitone short each phrase
# D E F# G | E F# G A | F# G A B — each phrase higher, never resolving
PHRASES = [
    [62, 64, 66, 67],
    [64, 66, 67, 69],
    [66, 67, 69, 71],
    [67, 69, 71, 72],
    [66, 67, 69, 71],   # falls back — the climb is not progress
    [62, 64, 66, 67],   # ends where it began: nothing is fixed
]
NOTE_DUR = 1.15
N_PHRASES = len(PHRASES)
PHRASE_LEN = 4 * NOTE_DUR + 0.6
TOTAL = N_PHRASES * PHRASE_LEN + 2.0

out = np.zeros(int(SR * TOTAL))

def midi2f(m):
    return 440.0 * 2 ** ((m - 69) / 12)

# voice schedule: voice k enters at phrase k (last phrase = all five)
N_VOICES = 5
VOICE_COLOR = [
    (0.30, 0.0, 0.000),    # first alone — pure
    (0.24, 4.0, 0.004),    # slight detune, a little breath
    (0.22, -3.0, 0.006),
    (0.20, 6.0, 0.008),
    (0.18, -7.0, 0.010),   # furthest voice — most human noise
]
# each voice also drifts its own tempo slightly — never in unison
TEMPO_FACTOR = [1.0, 1.012, 0.994, 1.007, 0.989]

for vi, (amp, det, br) in enumerate(VOICE_COLOR):
    tf = TEMPO_FACTOR[vi]
    for pi, phrase in enumerate(PHRASES):
        if pi < vi:
            continue  # voice not yet entered
        base_t = pi * PHRASE_LEN + 0.5
        for ni, m in enumerate(phrase):
            t0 = base_t + ni * NOTE_DUR * tf
            x = voice_note(midi2f(m), NOTE_DUR * tf * 0.96, amp, detune_cents=det, breath=br)
            start = int(t0 * SR)
            end = min(len(out), start + len(x))
            if start < len(out):
                out[start:end] += x[:end - start]

# stones at irregular intervals — random but deterministic
rng = np.random.default_rng(7)
for st_t in [2.0, 5.7, 8.9, 13.1, 16.4, 21.8, 25.2, 29.6]:
    stone(st_t + rng.uniform(-0.2, 0.2), out)

out = out / max(1e-9, np.max(np.abs(out))) * 0.8
tail = int(SR * 2.0)
out[-tail:] *= np.linspace(1, 0, tail)

pcm = (out * 32767).astype(np.int16)
with wave.open('chime/chime14.wav', 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('chime14.wav written, dur', round(len(out)/SR, 1), 's')

# objective check: count simultaneous voices in first vs last phrase
def n_active(t):
    """crude: spectral energy in the melody band 200-1100 Hz"""
    seg = out[int(t*SR):int((t+1.0)*SR)]
    sp = np.abs(np.fft.rfft(seg))
    freqs = np.fft.rfftfreq(len(seg), 1/SR)
    band = sp[(freqs > 200) & (freqs < 1100)]
    return band.sum()
first = n_active(1.0)
last = n_active(N_PHRASES * PHRASE_LEN - 1.5)
print('melody-band energy: first phrase', round(float(first),1), 'last phrase', round(float(last),1), 'ratio', round(float(last/max(first,1e-9)),2))
