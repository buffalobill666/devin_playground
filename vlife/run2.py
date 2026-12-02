"""run2 — below percolation: does alignment+cohesion give bounded
MOVING droplets vs bounded STILL clusters (null) vs gas (align-only)?"""
import json
import numpy as np
from engine import CFG, run
from run1 import msd_exponent, cm_speed

RUNS = [
    ("n300_align", dict(N=300, wa=1.0, wc=0.3, wr=0.8, eta=0.3)),
    ("n300_null", dict(N=300, wa=0.0, wc=0.3, wr=0.8, eta=0.3)),
    ("n300_nocoh", dict(N=300, wa=1.0, wc=0.0, wr=0.8, eta=0.3)),
    ("n150_align", dict(N=150, wa=1.0, wc=0.3, wr=0.8, eta=0.3)),
    ("n150_null", dict(N=150, wa=0.0, wc=0.3, wr=0.8, eta=0.3)),
]

if __name__ == '__main__':
    results = []
    for name, over in RUNS:
        cfg = dict(CFG, **over)
        frames, path = run(cfg, warmup=300, measure=500, sample=5, seed=7)
        sizes = [f['s1'] for f in frames]
        ncl = [f['ncl'] for f in frames]
        a, _, _ = msd_exponent(path) if len(path) > 20 else (np.nan, [], [])
        spd = cm_speed(path, 5) if len(path) > 2 else np.nan
        out = dict(
            name=name,
            largest_median=float(np.median(sizes)),
            largest_frac=round(float(np.median(sizes)) / cfg['N'], 3),
            ncl_median=float(np.median(ncl)),
            msd_alpha=round(float(a), 3),
            cm_speed_frac=round(float(spd / cfg['v0']), 4),
        )
        print(json.dumps(out), flush=True)
        results.append(out)
    with open('run2_results.json', 'w') as f:
        json.dump(results, f, indent=1)
