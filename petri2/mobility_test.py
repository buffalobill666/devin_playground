"""mobility_test.py — does mixing prevent niche specialization?

IAD hypothesis (c10-35): divergence needs differential reward BEFORE
duplication. Substrate HAS the reward gradient (west green / east blue)
yet west_aff == east_aff in all runs. Candidate explanation: migration
mixes faster than selection differentiates — generalists win everywhere.
Test: same world, movement coefficient 0.3 (baseline) vs 0.05 (sticky).
Measure |west_aff - east_aff| as specialization index.
"""
import sys
sys.path.insert(0, 'petri2')
import petri2

def run(move_coef, seed=8, ticks=2000):
    # monkeypatch the movement probability coefficient
    orig_step = petri2.World.step
    petri2._COEF = move_coef
    src = petri2.World.step
    # simple approach: temporarily scale move_bias by patching random threshold
    # cleaner: subclass
    class W(petri2.World):
        def step(self):
            coef = move_coef / 0.3  # scale factor vs baseline
            saved = []
            for c in self.cells:
                saved.append(c.move_bias)
                c.move_bias = c.move_bias * coef
            super().step()
            for c, mb in zip(self.cells, saved):
                c.move_bias = mb
    w = W(seed=seed)
    w.seed_founders(6)
    for _ in range(ticks):
        w.step()
        if not any(c.alive for c in w.cells):
            return {'extinct': True}
    c = w.census()
    c['spec_index'] = abs(c.get('west_aff', 0) - c.get('east_aff', 0)) if c.get('west_aff', -1) >= 0 else 0
    return c

import time
t0 = time.time()
for label, coef in [('baseline 0.3', 0.3), ('sticky 0.05', 0.05)]:
    r = run(coef)
    print(label, r)
print('elapsed', round(time.time() - t0, 1), 's')
