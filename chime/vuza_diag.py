import sys
sys.path.insert(0, '.')
sys.path.insert(0, '..')
import os
os.chdir(os.path.dirname(os.path.abspath(__file__)) + '/..')
from chime.vuza_ear import (A, B, N, STEP, PERIODS, F,
                            expected_voice, tick_voice, read_wav)

buf, sr = read_wav('chime/vuza72.wav')
bad = []
for s in range(N * PERIODS):
    v, r = tick_voice(buf, sr, s)
    e = expected_voice(s)
    if v != e:
        bad.append((s, v, e, round(r, 2)))
print(len(bad), 'mismatches')
for x in bad[:40]:
    print(x)
