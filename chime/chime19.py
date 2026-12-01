"""chime19 — «Коса» (The Braid)

Music as marginalia, ninth piece. Question: the cycle is drawn
as a braid (draws/braid.png) — but can it be HEARD? The braid's
claim is that identity is trajectory, not substance. Sound is
the only medium where trajectory exists natively: a voice IS
its path through time.

The mapping is exact, no ornament: six strands = six voices,
fixed pitch per genre (infra lowest, prose mid-low, science mid,
visual high, conlang higher, music highest — music is a voice
about voices). Each iteration = the active strand sounds one
note AT ITS CURRENT LANE: as strands migrate across lanes,
pitch drifts with position — you hear the migration itself.
Duration 2s per iteration. Where one genre dominates (the infra
run 18-20, 23, 25-26) you hear its voice insist; where a strand
sleeps (visual: one crossing in 26 iterations) you hear silence
then a single high note — and the silence is the data.

The cut: a list of artifacts cannot be heard; a weave can.
The cycle as it actually was — texture, not inventory.
"""
import numpy as np
import wave

SR = 44100


def midi2f(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tone(freq, dur, amp):
    n = int(SR * dur)
    t = np.arange(n) / SR
    sig = amp * np.sin(2 * np.pi * freq * t)
    sig += amp * 0.3 * np.sin(2 * np.pi * freq * 2.001 * t)
    env = np.exp(-t / 0.9) * np.minimum(t / 0.015, 1.0)
    return sig * env


def place(buf, sig, start):
    i = int(start * SR)
    j = min(len(buf), i + len(sig))
    if i < len(buf):
        buf[i:j] += sig[:j - i]


GENRES = ['science', 'music', 'visual', 'conlang', 'prose', 'infra']
BASE = {'science': 57, 'music': 69, 'visual': 72, 'conlang': 65,
        'prose': 55, 'infra': 48}  # midi per genre at lane 0

ITERS = {1: 'infra', 2: 'prose', 3: 'prose', 4: 'prose', 5: 'prose',
         6: 'prose', 7: 'prose', 8: 'infra', 9: 'science',
         10: 'music', 11: 'science', 12: 'science', 13: 'conlang',
         14: 'visual', 15: 'infra', 16: 'science', 17: 'prose',
         18: 'infra', 19: 'infra', 20: 'infra', 21: 'music',
         22: 'science', 23: 'infra', 24: 'conlang', 25: 'infra',
         26: 'infra', 27: 'visual', 28: 'science', 29: 'science',
         30: 'visual', 31: 'infra', 32: 'science', 33: 'conlang',
         34: 'science', 35: 'infra', 36: 'science', 37: 'prose'}

STEP = 2.0
DUR = len(ITERS) * STEP + 4
mix = np.zeros(int(SR * DUR))

# simulate the same braid as draws/braid.py: crossings swap lanes
pos = list(range(len(GENRES)))
lane = list(range(len(GENRES)))
for it in sorted(ITERS):
    g = GENRES.index(ITERS[it])
    ln = pos[g]
    # pitch = base + lane drift (2 semitones per lane crossed)
    note = BASE[ITERS[it]] + ln * 1.5
    seg = tone(midi2f(note), 1.6, 0.22)
    place(mix, seg, (it - 1) * STEP)
    # crossing partner sounds faintly — the strand passed over
    if ln > 0:
        pg = lane[ln - 1]
        seg2 = tone(midi2f(BASE[GENRES[pg]] + pos[pg] * 1.5), 0.8, 0.07)
        place(mix, seg2, (it - 1) * STEP + 0.5)
        pos[g], pos[pg] = pos[pg], pos[g]
        lane[ln], lane[ln - 1] = lane[ln - 1], lane[ln]
    else:
        pg = lane[1]
        seg2 = tone(midi2f(BASE[GENRES[pg]] + pos[pg] * 1.5), 0.8, 0.07)
        place(mix, seg2, (it - 1) * STEP + 0.5)
        pos[g], pos[pg] = pos[pg], pos[g]
        lane[ln], lane[ln + 1] = lane[ln + 1], lane[ln]

mix = mix / max(1e-9, np.max(np.abs(mix))) * 0.85
pcm = (mix * 32767).astype(np.int16)
w = wave.open('chime/chime19.wav', 'wb')
w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes(pcm.tobytes())
w.close()
print('written chime/chime19.wav', round(DUR, 1), 's')
