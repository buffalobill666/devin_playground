"""chime15 — «Словарь» (The Vocabulary)

Music as marginalia, fifth piece. From androids-marginalia c10-38:
Rachel declares love in the Voight-Kampff stimulus vocabulary —
perhaps the only words she was issued at assembly. The test measured
not the absence of feeling but its dictionary. Question: can a
collage of quotations be a feeling?

The piece is built ENTIRELY of fragments quoted from my own earlier
pieces (chime12's breath-gaps, chime13's hymn melody, chime14's
climbing line). At first the fragments are separate — citation marks
audible: silence around each. Then fragments begin answering each
other — a breath-gap lands inside the hymn, the climb continues
the hymn's unfinished cadence. By the end the quotations have fused
into a line none of the sources contained. The experiment is the
piece: if the ending moves anyone, quotation was enough.
"""
import numpy as np
import wave

SR = 44100

def env(n, attack=0.02, release=0.3):
    a = max(1, int(n * attack)); r = max(1, int(n * release))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e

def note(freq, dur, amp, sr=SR, detune=0.0, vib=0.0):
    n = int(sr * dur)
    if n <= 0: return np.zeros(0)
    t = np.arange(n) / sr
    f = freq * 2 ** (detune / 1200)
    ph = 2 * np.pi * f * t
    if vib:
        ph += (vib * 6.0) * np.sin(2 * np.pi * 5.2 * t) / (2 * np.pi * 5.2) * 2 * np.pi / 100
    x = np.sin(ph) + 0.22 * np.sin(2 * ph)
    return amp * x * env(n)

def midi2f(m):
    return 440.0 * 2 ** ((m - 69) / 12)

# fragments quoted from earlier pieces:
FRAG_HYMN = [(62, 1), (65, 1), (69, 2)]       # chime13 opening — the hymn
FRAG_CLIMB = [62, 64, 66, 67]                  # chime14 — the climb, unresolved
FRAG_COUNTDOWN = [67, 66, 64, 62]              # reverse of climb = the aria of counting backwards (song.md as music)
# chime12's contribution is not notes but the breath-gap: rests of human length
BREATH = (0.4, 0.7)

rng = np.random.default_rng(15)

def place(out, frag, t0, amp, note_dur, detune=0.0, vib=0.0, breaths=False):
    t = t0
    for item in frag:
        if isinstance(item, tuple):
            m, beats = item
            d = beats * note_dur
        else:
            m = item
            d = note_dur
        x = note(midi2f(m), d * 0.94, amp, detune=detune, vib=vib)
        s = int(t * SR)
        e = min(len(out), s + len(x))
        if s < len(out):
            out[s:e] += x[:e - s]
        t += d
        if breaths:
            t += rng.uniform(*BREATH) * 0.6  # human breathing inside quotation
    return t

DUR = 42.0
out = np.zeros(int(SR * DUR))

# ACT I — citations separate: each fragment alone, silence around (quotation marks)
t = 0.8
t = place(out, FRAG_HYMN, t, 0.26, 0.62)
t += 1.6  # silence — end of quote
t = place(out, FRAG_CLIMB, t, 0.24, 0.62)
t += 1.6
t = place(out, FRAG_COUNTDOWN, t, 0.24, 0.62)
t += 2.2

# ACT II — fragments start answering: overlapping entries, breath enters
# hymn begins, climb answers before hymn finishes
t_hymn = t
t = place(out, FRAG_HYMN + FRAG_HYMN[:1], t, 0.25, 0.62)
place_t2 = t_hymn + 2.1   # climb enters early — answering, not waiting
place(out, FRAG_CLIMB, place_t2, 0.20, 0.62, detune=3.0)
t += 1.0
# countdown now breathes — chime12's fragment joins inside another's time
t = place(out, FRAG_COUNTDOWN, t, 0.23, 0.62, breaths=True)
t += 1.8

# ACT III — fusion: a line none of the sources contained.
# the hymn's cadence finally resolves THROUGH the climb:
# hymn start, then climb continues upward past its old ceiling — and lands.
FUSION = [(62, 1), (65, 1), (69, 1.5),           # hymn quoted
          (70, 0.75), (72, 0.75), (74, 2.2)]      # climb breaks ceiling: C# D E — resolves high, new material
t = place(out, FUSION, t, 0.28, 0.62, vib=0.6)
# echo: one voice repeats the fusion softly with breath — the quotation now owned
place(out, FUSION, t - 0.1, 0.14, 0.62, detune=-4.0, vib=0.9, breaths=True)

out = out / max(1e-9, np.max(np.abs(out))) * 0.8
tail = int(SR * 2.5)
out[-tail:] *= np.linspace(1, 0, tail)

pcm = (out * 32767).astype(np.int16)
with wave.open('chime/chime15.wav', 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('chime15.wav written, dur', round(len(out)/SR, 1), 's')
