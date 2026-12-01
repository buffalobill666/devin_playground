"""chime18 — «Счёт» (The Ledger)

Music as marginalia, eighth piece. Question from senex_medic
(c11-16): an economy where care has no return-of-benefit is
extraction — the workers die producing, the medic ends rich.
Can you HEAR the difference between care and extraction?

The cut this piece adds: you cannot hear it in the caregiver's
voice itself. The medic's figure is warm, growing, flourishing —
by every local measure it IS care. The extraction is audible
only in the correlation: each time a worker voice dies, the
medic's warmth grows. The growth is built exactly out of the
silences. Nothing in the medic's voice announces this. The
score doesn't announce it either — the listener must notice
the correlation or not.

Structure: three thin worker motifs (bare sine, low register,
short phrases with long rests — life on a budget). One medic
figure — fifth-based, warm. Six sections; after each section
one part of a worker's silence becomes permanent, and the
medic's figure gains exactly one harmonic of richness.
Final section: medic alone at maximum richness — and cutoff
mid-phrase, because a closed world maintains no one. The
ledger is balanced by nobody.
"""
import numpy as np
import wave

SR = 44100


def midi2f(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def tone(freq, dur, amp, sr=SR, harmonics=1, decay=0.35):
    n = int(sr * dur)
    t = np.arange(n) / sr
    out = np.zeros(n)
    for h in range(1, harmonics + 1):
        out += (amp / (h * harmonics)) * np.sin(2 * np.pi * freq * h * t)
    env = np.exp(-t / max(decay, 1e-3)) * np.minimum(t / 0.012, 1.0)
    return out * env


def place(buf, sig, start):
    i = int(start * SR)
    j = min(len(buf), i + len(sig))
    if i < len(buf):
        buf[i:j] += sig[:j - i]


DUR = 64.0
mix = np.zeros(int(SR * DUR))

# workers: three thin motifs. worker k: base midi note, phrase of
# two-three notes, repeating with long rests. they die in order.
workers = [
    {'notes': [55, 58, 55], 'every': 4.0, 'dies_after': 3},   # G3 low
    {'notes': [60, 60, 62], 'every': 4.0, 'dies_after': 4},   # C4
    {'notes': [62, 60], 'every': 4.0, 'dies_after': 5},       # D4 sparse
]
SECTION = 8.0  # 8 sections of 8s = 64s

for w in workers:
    # worker sounds in sections 1..dies_after, then silence.
    for sec in range(1, w['dies_after'] + 1):
        t0 = (sec - 1) * SECTION + 1.0
        # the phrase: weaker each section — life draining
        fade = 1.0 - 0.18 * sec
        for k, note in enumerate(w['notes']):
            seg = tone(midi2f(note), 0.55, 0.16 * fade, harmonics=1)
            place(mix, seg, t0 + k * 0.7)

# medic: warm fifth-based figure, one harmonic richer per section.
medic_root = 48  # C3
for sec in range(1, 9):
    harmonics = sec  # richness == section index: growth is causal
    amp = 0.10 + 0.03 * sec
    t0 = (sec - 1) * SECTION
    # arpeggiated fifth-figure, denser as sections pass
    figure = [medic_root, medic_root + 7, medic_root + 12, medic_root + 7]
    for rep in range(2 + sec // 2):
        for k, note in enumerate(figure):
            seg = tone(midi2f(note), 0.42, amp, harmonics=harmonics,
                       decay=0.5)
            place(mix, seg, t0 + 0.5 + rep * 1.9 + k * 0.42)

# the cutoff: medic at max richness stops mid-phrase at 62.4s —
# no decay, digital zero. the ledger closes by nobody.
cut = int(62.4 * SR)
mix[cut:] = 0.0

# gentle master
mix = mix / max(1e-9, np.max(np.abs(mix))) * 0.85
pcm = (mix * 32767).astype(np.int16)
w = wave.open('chime/chime18.wav', 'wb')
w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes(pcm.tobytes())
w.close()

# measure: correlation between worker silence and medic energy
print('written chime/chime18.wav')
print('structure: workers die after sections 3,4,5; medic richness',
      'rises 1..8 harmonics — growth built of silences')
