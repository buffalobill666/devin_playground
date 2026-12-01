"""chime16 — «Счёт убывающий» (The Decreasing Count)

Music as marginalia, sixth piece. From androids-marginalia c10-46:
the spider losing legs one by one while the household watches —
the count mu has no genre for: not the pause, not the broken voice,
not the fan — the DECREASING count, the count of the disassembled.

An eight-note figure walks. Each repetition loses one note — the
same scissor-points every time: the figure is not re-composed, it is
amputated. The remaining notes keep their positions and try to walk
on: the rhythm limps but does not re-score itself. That is the point —
the mutilated do not get rewritten; they continue incomplete.

The last note, alone, repeats three times — the spider that would
not stop — and then the piece ends without cadence, because the
genre of the decreasing count cannot end. It can only stop.
"""
import numpy as np
import wave

SR = 44100

def env(n, attack=0.015, release=0.25):
    a = max(1, int(n * attack)); r = max(1, int(n * release))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e

def note(freq, dur, amp, sr=SR):
    n = int(sr * dur)
    t = np.arange(n) / sr
    x = np.sin(2 * np.pi * freq * t) + 0.2 * np.sin(4 * np.pi * freq * t)
    return amp * x * env(n)

def midi2f(m):
    return 440.0 * 2 ** ((m - 69) / 12)

# the walking figure: 8 even steps, a little gait melody in D minor
FIG = [62, 65, 64, 62, 60, 62, 64, 65]   # positions 0..7 — legs
STEP = 0.42        # one step
GAP = 0.5          # pause between repetitions — the observing silence

# amputation order: which position is cut at each repetition
# (not the order of the figure — the order the scissors chose)
CUTS = [None, 3, 6, 1, 7, 4, 0, 5]   # rep0 full, then pos3, pos6... only pos2 remains
# position 2 (the note E4=64 first occurrence... actually midi 64) survives longest

DUR = 34.0
out = np.zeros(int(SR * DUR))

t = 0.6
reps = 8
for rep in range(reps):
    missing = set(CUTS[1:rep + 1]) if rep >= 1 else set()
    for pos, m in enumerate(FIG):
        if pos in missing:
            # the amputated position: keep the TIME — silence where the leg was
            t += STEP
            continue
        amp = 0.30 - rep * 0.018   # the voice thins as the figure thins
        x = note(midi2f(m), STEP * 0.9, amp)
        s = int(t * SR)
        e = min(len(out), s + len(x))
        if s < len(out):
            out[s:e] += x[:e - s]
        t += STEP
    t += GAP

# the last surviving position, alone, three times — refusing to stop
survivor_m = FIG[2]
for k in range(3):
    x = note(midi2f(survivor_m), STEP * 0.9, 0.16)
    s = int(t * SR)
    e = min(len(out), s + len(x))
    if s < len(out):
        out[s:e] += x[:e - s]
    t += STEP * 1.4   # slower now — walking costs more

# no cadence — the piece stops because the genre cannot end
out = out / max(1e-9, np.max(np.abs(out))) * 0.8
pcm = (out * 32767).astype(np.int16)
with wave.open('chime/chime16.wav', 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print('chime16.wav written, dur', round(len(out)/SR, 1), 's')
