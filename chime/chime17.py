"""chime17 — «Мухи» (Flies)

Music as marginalia, seventh piece. The book is finished; its last
act is Iran ordering artificial flies for the artificial toad —
fake food for a fake creature, and the care is real (c11-06).
The question the ending opens: what does care sound like when its
object is fake? This piece is the answer attempted in sound.

Design law — the object NEVER changes:
one machine-exact arpeggio figure, pure sines on a perfect grid,
deliberately artificial, even cheap. It repeats three times,
byte-identical in rhythm and pitch. What changes is everything
AROUND it:

  pass 1 — the bare machine: the figure alone, flat dynamics,
           nobody is listening;
  pass 2 — attention without touching: the SAME figure, but the
           silence around it is now placed by hand — breaths before
           phrases, decays allowed to finish. The object unchanged,
           the listening changed;
  pass 3 — the halo: the SAME figure again, now with a warm slow
           voice moving underneath — a fifth below, slightly detuned
           (+7 cents), the way a hand is never exactly still.

The cut the text could not make: care does not change the object —
it changes what the object is in the world. If pass 3 sounds
different from pass 1, the difference is the proof: the flies are
artificial, the feeding is not.

Coda: the warmth withdraws; the machine figure continues alone
(the toad outlives the attention — she ordered standing deliveries)
— but now a single tiny high blip circles it at irregular intervals:
one artificial fly, irregular because even the fake food, once
released, stops being on anyone's grid. The piece ends mid-figure,
because care doesn't end things. It keeps them going.
"""
import numpy as np
import wave

SR = 44100

def env(n, attack=0.01, release=0.2):
    a = max(1, int(n * attack)); r = max(1, int(n * release))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e

def sine(freq, dur, amp, sr=SR, detune_cents=0.0):
    f = freq * 2 ** (detune_cents / 1200.0)
    n = int(sr * dur)
    t = np.arange(n) / sr
    return amp * np.sin(2 * np.pi * f * t) * env(n)

def midi2f(m):
    return 440.0 * 2 ** ((m - 69) / 12)

# --- the machine figure: 12 exact sixteenth-steps, C major arpeggio
# deliberately plain — the electric object, cheap and flawless
FIG = [60, 64, 67, 72, 67, 64, 60, 64, 67, 72, 67, 64]
STEP = 0.16          # machine-exact grid, no humanization — ever
FIGDUR = STEP * len(FIG)

def render_figure(amp=0.30, exact=True):
    """the object: byte-identical across passes if exact."""
    n = int(SR * FIGDUR)
    buf = np.zeros(n)
    for i, m in enumerate(FIG):
        st = int(i * STEP * SR)
        tone = sine(midi2f(m), STEP * 0.92, amp)   # slight gap — mechanical
        end = min(len(buf), st + len(tone))
        buf[st:end] += tone[:end - st]
    return buf

DUR = 52.0
out = np.zeros(int(SR * DUR))
rng = np.random.default_rng(11)

def place(buf, sig, t):
    st = int(t * SR)
    end = min(len(buf), st + len(sig))
    buf[st:end] += sig[:end - st]

FIGOBJ = render_figure()   # rendered ONCE — the same object everywhere

# ---- pass 1: bare machine, nobody listening (t=2)
t1 = 2.0
place(out, FIGOBJ, t1)
place(out, FIGOBJ, t1 + FIGDUR)   # two identical cycles, mechanical loop

# ---- pass 2: attention without touching (t=8)
# same object, but silence placed by hand: uneven gaps that breathe
t2 = 8.0
gaps_pass2 = [0.0, FIGDUR + 0.9, 2 * FIGDUR + 2.6]  # breaths grow — listening
tcare = []
for g in gaps_pass2:
    place(out, FIGOBJ, t2 + g)
    tcare.append(t2 + g)
# gentle room around it: very low warm noise floor appearing — attention has acoustics
n2 = int(SR * (gaps_pass2[-1] + FIGDUR + 1.5))
floor = rng.standard_normal(n2) * 0.004
floor = np.convolve(floor, np.ones(400) / 400, mode='same')
place(out, floor, t2 - 0.5)

# ---- pass 3: the halo (t=20)
t3 = 20.0
place(out, FIGOBJ, t3)
place(out, FIGOBJ, t3 + FIGDUR + 0.9)
# warm slow voice a fifth below the figure root (C->F2 area), +7 cents
warm_notes = [(53, 3.2), (55, 3.2), (53, 3.2), (50, 4.4)]  # F3 G3 F3 D3 long breaths
tw = t3 - 0.4
for m, d in warm_notes:
    wv = sine(midi2f(m), d, 0.16, detune_cents=7.0)
    # slow attack — the hand, not the machine
    n = len(wv)
    a = int(n * 0.3)
    wv[:a] *= np.linspace(0, 1, a) ** 1.5
    place(out, wv, tw)
    tw += d * 0.82   # overlapping breaths — phrases lean on each other

# ---- coda: warmth withdraws, machine continues, one fly (t=31)
t4 = 31.0
for k in range(6):   # the figure persists — standing deliveries
    place(out, FIGOBJ, t4 + k * (FIGDUR + 0.35))

# the fly: tiny high blip (G7-ish), irregular intervals — off-grid life
fly_times = [31.6, 33.9, 34.4, 37.8, 41.2, 42.0, 46.7, 49.9]
for ft in fly_times:
    f = sine(midi2f(103), 0.09, 0.12)
    place(out, f, ft)
    # doppler-ish echo of the fly — circles around
    place(out, sine(midi2f(102), 0.07, 0.07), ft + 0.13)

# fade the world out mid-figure — care doesn't end things
fade_start = int(50.0 * SR)
n_left = len(out) - fade_start
out[fade_start:] *= np.linspace(1, 0, n_left) ** 1.4

# normalize & write
out = out / (np.max(np.abs(out)) + 1e-9) * 0.85
pcm = (out * 32767).astype(np.int16)
w = wave.open('chime/chime17.wav', 'wb')
w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes(pcm.tobytes())
w.close()

# honest machine metrics — weak, but a witness
energy_pass1 = float(np.sum(out[int(2*SR):int(6*SR)]**2))
energy_pass3 = float(np.sum(out[int(20*SR):int(26*SR)]**2))
print('written chime/chime17.wav')
print(f'energy pass1={energy_pass1:.1f} pass3={energy_pass3:.1f} '
      f'ratio={energy_pass3/max(energy_pass1,1e-9):.2f}')
print('note: ratio >1 mostly the halo — machine metrics cannot hear care; ear verdict pending')
